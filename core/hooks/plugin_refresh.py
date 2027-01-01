#!/usr/bin/env python3
"""Plugin-Aktualisierung aller Sitzungen (Issue #746).

Eigenständiges Hilfsprogramm, nur Standardbibliothek, kein Import aus anderen Hooks.

Unterbefehle:
  update              jede Installation von agent-os-openspec auf diesem Rechner
                      aktualisieren, Altlasten in installed_plugins.json aufräumen
  reload              in jede ruhende Sitzung der Herdr-App (`hc`) mit leerer Eingabezeile genau einmal
                      `/reload-plugins --force` senden (lokal auf diesem Rechner)
  run [--local-only]  update + reload, danach (ohne --local-only) dasselbe auf jedem
                      verbundenen Rechner aus `hc machine ls` per ssh starten (ohne Plugin: übersprungen);
                      ist die Liste leer, auf den SSH-Zielen aus KNOWN_HOSTS (#1775)
  hook                Claude-Code-Hook (SessionStart, Stop, UserPromptSubmit), liest das
                      Ereignis als JSON von stdin

Leitplanken (bewusste Ausnahme von „herdr tippt nie“, #662/#663):
  - einziger gesendeter Text ist exakt `/reload-plugins --force`
  - nie in das eigene Terminal (HC_TERMINAL_ID)
  - nur bei Status idle/done UND positiv erkannter leerer Eingabezeile; beides wird
    direkt vor dem Senden erneut geprüft; im Zweifel wird nicht gesendet
  - Senden wie beim /clear-Weg aus #1178: `hc keys` (Zeichen, dann Prüfung der Zeile, dann
    enter), Lesen der Eingabezeile über `hc attach --observe`; nie `hc send` (#1358)
  - nie, solange der Helfer zum Kontext-Leeren dort arbeitet (gemeinsame Dateisperre, #1723)
  - Abschalten: `plugin_refresh.enabled: false` oder OPENSPEC_PLUGIN_REFRESH=0

Exit ist immer 0 (fail-open); Hooks schreiben nichts auf stdout/stderr außer dem
Einmal-Hinweis bei UserPromptSubmit.
"""

from __future__ import annotations

import sys as _sys
if _sys.version_info < (3, 10):  # wie py_version_guard (#785); hier inline, da nur Standardbibliothek (#746)
    _sys.stderr.write("agent-os-openspec: Mindestversion Python 3.10 erforderlich, gefunden Python "
                      "%d.%d (%s). Bitte ein neueres python3 in den PATH legen, z. B. Homebrew "
                      "(/opt/homebrew/bin).\n" % (_sys.version_info[0], _sys.version_info[1], _sys.executable))
    _sys.exit(1)

import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

PLUGIN_NAME = "agent-os-openspec"
RELOAD_TEXT = "/reload-plugins --force"
RELOAD_MATCH = "Reloaded"
SENDABLE_STATUS = ("idle", "done")
START_GRACE_S = 60          # Prozessstart nach Ankunft + 60 s gilt als „schon neu“
ROUND_S = 60                # logischer Abstand der Wiederholungsrunden
STOP_MIN_AGE_S = 120        # Stop-Hook startet reload erst, wenn der letzte Lauf älter ist
WAIT_OUTPUT_MS = int(os.environ.get("OPENSPEC_PLUGIN_REFRESH_WAIT_MS") or 20000)
CONFIG_NAMES = ("openspec.yaml", "config.yaml", ".openspec.yaml")
DEFAULTS = {"enabled": True, "prune_stale": True, "check_interval_minutes": 60,
            "retry_minutes": 30}
DEFAULT_BIN_DIRS = ("~/.local/bin", "/opt/homebrew/bin", "/usr/local/bin")
KNOWN_HOSTS = ("mbp", "mba", "imac", "henemm")  # SSH-Ziele, wenn `hc machine ls` leer ist
RETRY_WINDOW_S = 900        # so lange nach Beginn gibt es zweite Versuche (#1775)
MAX_NOTICES = 200
LOCK_EMPTY_GRACE_S = 10     # leere/unlesbare Sperre gilt erst nach so vielen Sekunden als verwaist
TRUE_WORDS = ("true", "yes", "on", "ja", "1")
FALSE_WORDS = ("false", "no", "off", "nein", "0")
SAFE_BOOL = {"enabled": False, "prune_stale": False}  # unbekannter Wert: sicherer Wert

_SGR_RE = re.compile(r"\x1b\[([0-9;:]*)m")
_ESC_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


# --------------------------------------------------------------------------- Grundlagen


def _home() -> Path:
    return Path(os.path.expanduser("~"))


def _installed_path() -> Path:
    return _home() / ".claude" / "plugins" / "installed_plugins.json"


def _state_path() -> Path:
    return _home() / ".claude" / "openspec" / "plugin_refresh.json"


def _lock_path() -> Path:
    return _home() / ".claude" / "openspec" / "plugin_refresh.lock"


def _rerun_path() -> Path:
    return _home() / ".claude" / "openspec" / "plugin_refresh.rerun"


def _log_path() -> Path:
    return _home() / ".claude" / "openspec" / "plugin_refresh.log"


LOG_MAX = 64 * 1024
LOG_KEEP = 32 * 1024


def _log(msg: str) -> None:
    """Eine Zeile mit Uhrzeit ins Protokoll; über LOG_MAX bleiben die letzten Zeilen."""
    try:
        path = _log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(f"{stamp} {msg}\n")
        if path.stat().st_size > LOG_MAX:
            data = path.read_bytes()[-LOG_KEEP:]
            cut = data.find(b"\n")
            path.write_bytes(data[cut + 1:] if cut >= 0 else b"")
    except Exception:
        pass


def leave_rerun(kind: str) -> None:
    """Auftrag für den laufenden Lauf; `spread` wird nicht durch `local` ersetzt."""
    path = _rerun_path()
    try:
        if kind == "local" and path.read_text(encoding="utf-8").strip() == "spread":
            return
    except Exception:
        pass
    try:
        path.write_text(kind, encoding="utf-8")
    except Exception:
        pass


_rerun_stuck = False  # Auftragsdatei lesbar, aber nicht löschbar (#1397)


def take_rerun() -> "str | None":
    global _rerun_stuck
    path = _rerun_path()
    try:
        kind = path.read_text(encoding="utf-8").strip()
    except Exception:
        return None
    try:
        path.unlink()
    except FileNotFoundError:
        return None
    except Exception:
        _rerun_stuck = True
        return None
    return kind or "local"


def _env_disabled() -> bool:
    value = os.environ.get("OPENSPEC_PLUGIN_REFRESH", "").strip().lower()
    return value in ("0", "false", "off")


class Clock:
    """Uhr mit logischer Wartezeit (`OPENSPEC_PLUGIN_REFRESH_NOW` für Tests)."""

    def __init__(self) -> None:
        self.elapsed = 0.0
        raw = os.environ.get("OPENSPEC_PLUGIN_REFRESH_NOW", "").strip()
        try:
            self.fixed = float(raw) if raw else None
        except ValueError:
            self.fixed = None
        raw = os.environ.get("OPENSPEC_PLUGIN_REFRESH_SLEEP", "").strip()
        try:
            self.sleep_s = max(0.0, float(raw)) if raw else float(ROUND_S)
        except ValueError:
            self.sleep_s = float(ROUND_S)

    def now(self) -> float:
        if self.fixed is not None:
            return self.fixed + self.elapsed
        return time.time()

    def wait_round(self) -> None:
        if self.sleep_s:
            time.sleep(self.sleep_s)
        self.elapsed += ROUND_S


def _parse_scalar(raw: str):
    value = raw.strip().strip('"').strip("'")
    low = value.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    try:
        return int(value)
    except ValueError:
        return value


def _apply_setting(out: dict, key: str, raw: str) -> None:
    if key not in DEFAULTS:
        return
    if isinstance(DEFAULTS[key], bool):
        word = raw.strip().strip('"').strip("'").strip().lower()
        if word in TRUE_WORDS:
            out[key] = True
        elif word in FALSE_WORDS:
            out[key] = False
        else:
            out[key] = SAFE_BOOL.get(key, False)
        return
    value = _parse_scalar(raw)
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        out[key] = value


def load_settings() -> dict:
    """Abschnitt `plugin_refresh:` der Projekt-Config, nur Standardbibliothek.

    Block mit eingerückten Zeilen `schluessel: wert` oder Inline `{k: v, ...}` in derselben
    Zeile. Wahrheitswerte: true/yes/on/ja/1 bzw. false/no/off/nein/0; ein unbekannter Wert
    bei `enabled`/`prune_stale` ergibt den sicheren Wert (aus)."""
    out = dict(DEFAULTS)
    try:
        base = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
        path = next((base / n for n in CONFIG_NAMES if (base / n).is_file()), None)
        if path is None:
            return out
        inside = False
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not inside:
                head = re.match(r"^plugin_refresh:(.*)$", line)
                if not head:
                    continue
                rest = re.sub(r"(^|\s+)#.*$", "", head.group(1)).strip()
                if not rest:
                    inside = True
                    continue
                if rest.startswith("{") and rest.endswith("}"):
                    for item in rest[1:-1].split(","):
                        match = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*?)\s*$", item)
                        if match:
                            _apply_setting(out, match.group(1), match.group(2))
                break
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if not line[:1].isspace():
                break
            text = re.sub(r"\s+#.*$", "", line).strip()
            match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:\s*(.*)$", text)
            if match:
                _apply_setting(out, match.group(1), match.group(2))
    except Exception:
        return dict(DEFAULTS)
    return out


def _enabled(settings: dict) -> bool:
    return not _env_disabled() and settings.get("enabled") is not False


def _version_tuple(value) -> tuple:
    return tuple(int(x) for x in re.findall(r"\d+", str(value or "")))


def _load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def load_state() -> dict:
    data = _load_json(_state_path())
    return data if isinstance(data, dict) else {}


def save_state(state: dict) -> None:
    try:
        path = _state_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.tmp-{os.getpid()}")
        tmp.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")
        os.replace(tmp, path)
    except Exception:
        pass


# --------------------------------------------------------------------------- Sperre


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except Exception:
        return False
    return True


def _lock_pid(path: Path) -> "int | None":
    """PID aus der Sperrdatei; None bei leerem oder unlesbarem Inhalt."""
    try:
        text = path.read_text(encoding="utf-8").strip()
        return int(text) if text.isdigit() else None
    except Exception:
        return None


def _place_lock(path: Path) -> "bool | None":
    """Sperrdatei mit fertiger PID exklusiv anlegen (temporäre Datei + os.link).
    True = angelegt, False = existiert schon, None = Fehler."""
    me = str(os.getpid())
    tmp = path.with_name(f"{path.name}.tmp-{me}")
    try:
        tmp.write_text(me, encoding="utf-8")
        try:
            os.link(str(tmp), str(path))
            placed = True
        except FileExistsError:
            placed = False
        except OSError:
            # Dateisystem ohne harte Links: exklusiv anlegen, PID sofort schreiben;
            # das kurze Leer-Fenster deckt LOCK_EMPTY_GRACE_S ab.
            try:
                fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            except FileExistsError:
                placed = False
            else:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    fh.write(me)
                placed = True
    except Exception:
        placed = None
    finally:
        try:
            tmp.unlink()
        except Exception:
            pass
    if placed:
        return _lock_pid(path) == os.getpid()
    return placed


def _remove_stale_lock(path: Path, inode: int) -> bool:
    """Verwaiste Sperre rennfrei beiseiteschieben: nur wenn noch dieselbe Datei (inode)
    an ihrem Platz liegt; eine inzwischen neu gesetzte Sperre wird zurückgelegt."""
    aside = path.with_name(f"{path.name}.stale-{os.getpid()}")
    try:
        os.rename(str(path), str(aside))
    except FileNotFoundError:
        return True  # schon von einem anderen Lauf entfernt
    except Exception:
        return False
    try:
        same = os.stat(str(aside)).st_ino == inode
        if not same:
            try:
                os.link(str(aside), str(path))
            except Exception:
                pass
        return same
    except Exception:
        return False
    finally:
        try:
            aside.unlink()
        except Exception:
            pass


def acquire_lock() -> bool:
    """Sperrdatei mit PID; lebt der Halter, False; verwaiste Sperre wird übernommen.

    Die PID entsteht atomar mit der Datei. Eine leere oder unlesbare Sperre gilt erst als
    verwaist, wenn sie älter als LOCK_EMPTY_GRACE_S Sekunden ist (echte Zeit)."""
    path = _lock_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except Exception:
        return False
    for _ in range(3):
        placed = _place_lock(path)
        if placed is None:
            return False
        if placed:
            return True
        try:
            info = os.stat(str(path))
        except FileNotFoundError:
            continue
        except Exception:
            return False
        pid = _lock_pid(path)
        if pid is None:
            if time.time() - info.st_mtime < LOCK_EMPTY_GRACE_S:
                return False
        elif _pid_alive(pid):
            return False
        if not _remove_stale_lock(path, info.st_ino):
            return False
    return False


def release_lock() -> None:
    path = _lock_path()
    try:
        if path.read_text(encoding="utf-8").strip() == str(os.getpid()):
            path.unlink()
    except Exception:
        pass


# --------------------------------------------------------------------------- Binaries


def _bin_dirs() -> list:
    dirs = [d for d in os.environ.get("PATH", "").split(os.pathsep) if d]
    extra = os.environ.get("OPENSPEC_PLUGIN_REFRESH_BIN_DIRS")
    if extra is None:
        dirs += [os.path.expanduser(d) for d in DEFAULT_BIN_DIRS]
    else:
        dirs += [d for d in extra.split(os.pathsep) if d]
    return dirs


def _is_exe(path: str) -> bool:
    return bool(path) and os.path.isfile(path) and os.access(path, os.X_OK)


def find_binary(name: str, extra_dirs: bool = True) -> "str | None":
    if name == "hc":
        env_bin = os.environ.get("OPENSPEC_PLUGIN_REFRESH_HC", "")
        if _is_exe(env_bin):
            return env_bin
    if extra_dirs:
        dirs = _bin_dirs()
    else:
        dirs = [d for d in os.environ.get("PATH", "").split(os.pathsep) if d]
    for d in dirs:
        candidate = os.path.join(d, name)
        if _is_exe(candidate):
            return candidate
    return None


def _call(args: list, timeout: float = 15, cwd=None, stdin_bytes=None, env=None):
    """Aufruf ohne Shell; None bei jedem Fehler."""
    try:
        return subprocess.run(
            args, cwd=cwd, input=stdin_bytes,
            stdin=None if stdin_bytes is not None else subprocess.DEVNULL,
            capture_output=True, timeout=timeout, env=env)
    except Exception:
        return None


def _text(proc) -> str:
    if proc is None:
        return ""
    try:
        return proc.stdout.decode("utf-8", errors="replace")
    except Exception:
        return ""


def _parse_json_output(text: str):
    text = text.strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except Exception:
        pass
    for line in reversed(text.splitlines()):
        line = line.strip()
        if line.startswith(("{", "[")):
            try:
                return json.loads(line)
            except Exception:
                continue
    return None


# --------------------------------------------------------------------------- update


def _plugin_keys(data: dict) -> list:
    plugins = data.get("plugins") if isinstance(data, dict) else None
    if not isinstance(plugins, dict):
        return []
    return [k for k, v in plugins.items()
            if isinstance(k, str) and k.startswith(PLUGIN_NAME + "@") and isinstance(v, list)]


def _project_root(project_path: str) -> str:
    marker = "/.claude/worktrees/"
    return project_path.split(marker, 1)[0] if marker in project_path else project_path


def _is_stale(entry) -> bool:
    if not isinstance(entry, dict):
        return False
    path = entry.get("projectPath")
    return isinstance(path, str) and bool(path) and not os.path.exists(path)


def prune_stale(original: bytes) -> None:
    """Einträge mit fehlendem projectPath entfernen: nur wenn die Datei seit dem ersten
    Lesen unverändert ist, mit Sicherungskopie, atomar ersetzt."""
    try:
        data = json.loads(original.decode("utf-8"))
    except Exception:
        return
    keys = _plugin_keys(data)
    if not any(_is_stale(e) for k in keys for e in data["plugins"][k]):
        return
    for k in keys:
        data["plugins"][k] = [e for e in data["plugins"][k] if not _is_stale(e)]
    _replace_installed(original, data)


def _replace_installed(original: bytes, data: dict) -> None:
    """installed_plugins.json atomar ersetzen, mit Sicherungskopie; nicht, wenn sie sich seit
    dem Lesen von `original` geändert hat. Verweis und Dateirechte bleiben erhalten."""
    try:
        path = _installed_path().resolve()
        if path.read_bytes() != original:
            return
        base = f"{path.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}-{os.getpid()}"
        backup, n = path.with_name(base), 1
        while backup.exists():  # zweite Änderung in derselben Sekunde
            backup, n = path.with_name(f"{base}-{n}"), n + 1
        backup.write_bytes(original)
        tmp = path.with_name(f"{path.name}.tmp-{os.getpid()}")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.chmod(path.stat().st_mode & 0o777)
        if path.read_bytes() != original:
            tmp.unlink()
            return
        os.replace(tmp, path)
    except Exception:
        pass


def _read_installed() -> "tuple[bytes, dict]":
    """(Rohinhalt, Daten); (b"", {}) bei fehlender oder ungültiger Datei."""
    try:
        raw = _installed_path().read_bytes()
        data = json.loads(raw.decode("utf-8"))
    except Exception:
        return b"", {}
    return (raw, data) if isinstance(data, dict) else (b"", {})


def _target_of(entry) -> "tuple[str | None, str] | None":
    """(Projekt-Wurzel oder None für Nutzer, Scope) eines Eintrags; None, wenn unbrauchbar."""
    scope = entry.get("scope") if isinstance(entry, dict) else None
    if not isinstance(scope, str) or not scope or scope.startswith("-"):
        return None
    path = entry.get("projectPath")
    if isinstance(path, str) and path:
        return _project_root(path), scope
    return (None, scope) if scope == "user" else None


def _group(data: dict, key: str, target: tuple) -> list:
    """Positionen aller Einträge eines Ziels in Dateireihenfolge."""
    entries = (data.get("plugins") or {}).get(key) or []
    return [i for i, e in enumerate(entries) if _target_of(e) == target]


def _targets(data: dict, key: str) -> list:
    """Ziele, deren Ordner es noch gibt, je einmal in Dateireihenfolge."""
    out = []
    for entry in (data.get("plugins") or {}).get(key) or []:
        target = _target_of(entry)
        if target is None or target in out or _is_stale(entry):
            continue
        if target[0] is None or os.path.isdir(target[0]):
            out.append(target)
    return out


def _main_first(key: str) -> None:
    """Den Eintrag des Hauptordners vor die seiner Arbeitskopien stellen (#1775).

    `claude plugin update` aktualisiert nur den ersten Eintrag desselben Repos und Scopes
    (anthropics/claude-code#92121). Getauscht wird nur innerhalb dieser Gruppe."""
    raw, data = _read_installed()
    if key not in _plugin_keys(data):
        return
    entries = data["plugins"][key]
    before = list(entries)
    for target in _targets(data, key):
        places = _group(data, key, target)
        ordered = sorted((before[i] for i in places),
                         key=lambda e: e.get("projectPath") not in (None, target[0]))
        for i, entry in zip(places, ordered):
            entries[i] = entry
    if entries != before:
        _replace_installed(raw, data)


def _version_of(data: dict, key: str, target: tuple) -> str:
    """Eingetragene Version des Ziels: Hauptordner, sonst der erste Eintrag der Gruppe."""
    entries = [data["plugins"][key][i] for i in _group(data, key, target)]
    if not entries:
        return ""
    best = min(entries, key=lambda e: e.get("projectPath") not in (None, target[0]))
    return str(best.get("version") or "")


def _cause(text) -> str:
    """Die Zeile mit der Ursache: git schließt mit Hinweisen, der Grund steht davor."""
    lines = [ln.strip() for ln in _ESC_RE.sub("", str(text or "")).splitlines() if ln.strip()]
    for mark in ("ssh: ", "fatal: ", "Fehler: "):  # "Fehler: " melden die eigenen Einrichter
        for line in lines:
            if mark in line:
                return line[:300]
    return lines[-1][:300] if lines else ""


def _error_line(proc) -> str:
    """Fehlerzeile eines gescheiterten Aufrufs fürs Protokoll."""
    if proc is None:
        return "keine Antwort (Zeitgrenze oder Startfehler)"
    stderr = (proc.stderr or b"").decode("utf-8", errors="replace")
    return _cause(stderr) or _cause(_text(proc)) or f"Exit {proc.returncode}"


class _Updater:
    """Aufrufe von `claude plugin …` mit Auswertung (#1775).

    Scheitert einer, folgt genau ein zweiter Versuch über den anderen Weg zu GitHub (SSH bzw.
    HTTPS); was geklappt hat, gilt für den Rest des Laufs. Nach RETRY_WINDOW_S gibt es keine
    zweiten Versuche mehr, damit ein hängendes Netz die Sperre nicht stundenlang hält."""

    def __init__(self, claude: str):
        self.claude = claude
        self.https = False
        self.retry_until = time.monotonic() + RETRY_WINDOW_S

    def may_retry(self) -> bool:
        return time.monotonic() < self.retry_until

    def _try(self, args: list, timeout: float, cwd: str) -> "tuple[dict, str]":
        env = dict(os.environ)
        if self.https:
            env["CLAUDE_CODE_PLUGIN_PREFER_HTTPS"] = "1"
        proc = _call([self.claude, "plugin", *args], timeout=timeout, cwd=cwd, env=env)
        result = _parse_json_output(_text(proc))
        result = result if isinstance(result, dict) else {}
        if proc is not None and proc.returncode == 0 and result.get("outcome") != "failed":
            return result, ""
        return {}, _cause(result.get("message")) or _error_line(proc)

    def call(self, args: list, timeout: float, cwd: str) -> "tuple[dict, str]":
        """(Ergebnis, "") oder ({}, Fehlerzeile)."""
        result, error = self._try(args, timeout, cwd)
        if error and self.may_retry():
            self.https = not self.https
            result, error = self._try(args, timeout, cwd)
            if error:
                self.https = not self.https
        return result, error


def _update_key(updater: _Updater, key: str) -> "tuple[list, list]":
    """Alle Ziele eines Plugin-Schlüssels aktualisieren und an der Datei nachprüfen.

    Was danach noch alt ist, bekommt eine zweite Runde; der Rest steht im Protokoll.
    Ergebnis: (von claude gemeldete Versionen, eingetragene Versionen)."""
    home = str(_home())
    market = key.split("@", 1)[1]
    before = _targets(_read_installed()[1], key)
    _result, error = updater.call(["marketplace", "update", market], 120, home)
    if error:
        _log(f"Marktplatz {market} nicht aktualisiert: {error}")
    # Datei gerade unlesbar (halb geschrieben): der Stand von davor gilt.
    targets = pending = _targets(_read_installed()[1], key) or before
    reported, errors, newest = [], {}, ""
    for _ in range(2):
        _main_first(key)
        for root, scope in pending:
            result, errors[root, scope] = updater.call(
                ["update", key, "--scope", scope, "--json"], 180, root or home)
            if result.get("newVersion"):
                reported.append(str(result["newVersion"]))
        newest = max(reported, key=_version_tuple, default="")
        data = _read_installed()[1]
        current = {t: _version_of(data, key, t) for t in targets}
        pending = [t for t in pending if errors[t]
                   or _version_tuple(current[t]) < _version_tuple(newest)]
        # Ohne einen Erfolg bringt Wiederholen nichts.
        if not pending or not reported or not updater.may_retry():
            break
    for root, scope in pending:
        wanted = f" statt {newest}" if newest else ""
        _log(f"nicht aktualisiert: {root or 'Nutzer'} ({scope}) "
             f"{current[root, scope] or 'unbekannt'}{wanted}: "
             f"{errors[root, scope] or 'Eintrag unverändert'}")
    return reported, [v for v in current.values() if v]


def _newest_script(name: str) -> "Path | None":
    """`scripts/<name>` der neuesten installierten Version; None, wenn es fehlt."""
    data = _load_json(_installed_path())
    entries = [e for k in _plugin_keys(data) for e in data["plugins"][k]
               if isinstance(e, dict) and e.get("version")
               and isinstance(e.get("installPath"), str)] if isinstance(data, dict) else []
    if not entries:
        return None
    best = max(entries, key=lambda e: _version_tuple(str(e["version"])))
    script = Path(best["installPath"]) / "scripts" / name
    return script if script.is_file() else None


def _set_up(script: Path, timeout: float) -> str:
    """`<script> einrichten`; "" bei Erfolg, sonst die Fehlerzeile.

    Mit den Ordnern aus _bin_dirs() im PATH: über SSH gestartet fehlt dort ~/.local/bin und
    damit `herdr-app` (#1792)."""
    env = dict(os.environ, PATH=os.pathsep.join(dict.fromkeys(_bin_dirs())))
    proc = _call([sys.executable, str(script), "einrichten"], timeout=timeout,
                 cwd=str(_home()), env=env)
    return "" if proc is not None and proc.returncode == 0 else _error_line(proc)


def sync_leitstand() -> bool:
    """Leitstand-Vorlage und Agent-JSON aus der neuesten Installation neu erzeugen (#1368).

    Sonst bleibt der eingebettete Auftrag der Leitstände auf altem Stand."""
    script = _newest_script("herdr_app_leitstand.py")
    if script is None:
        return False
    error = _set_up(script, 90)
    _log("Leitstand-Vorlage " + (f"nicht erneuert: {error}" if error else "erneuert"))
    return not error


def sync_cockpit() -> bool:
    """Eingerichtetes Cockpit aus der neuesten Installation neu einrichten (#1599).

    Sonst zeigt der Messpfad in installation.json nach dem Aufräumen alter Versionen ins Leere. Wirft nie."""
    try:
        app_home = Path(os.environ.get("HERDR_APP_HOME") or "~/.config/herdr-app").expanduser()
        if not (app_home / "mods" / "openspec-cockpit" / "installation.json").is_file():
            return False
        script = _newest_script("herdr_app_cockpit.py")
        if script is None:
            return False
        error = _set_up(script, 120)
        _log("Cockpit " + (f"nicht neu eingerichtet: {error}" if error else "neu eingerichtet"))
        return not error
    except Exception:
        return False


def do_update(settings: dict, clock: Clock) -> None:
    claude = find_binary("claude")
    if not claude:
        return
    data = _read_installed()[1]
    if not data:
        return
    updater = _Updater(claude)
    versions, installed = [], []
    for key in _plugin_keys(data):
        marketplace = key.split("@", 1)[1]
        if not marketplace or marketplace.startswith("-"):
            continue
        reported, current = _update_key(updater, key)
        versions += reported
        installed += current
    if settings.get("prune_stale") is not False:
        # #751: nach den Updates frisch lesen, sonst entfällt das Aufräumen, sobald
        # `claude` die Datei neu geschrieben hat.
        try:
            fresh = _installed_path().read_bytes()
        except Exception:
            fresh = None
        if fresh is not None:
            prune_stale(fresh)
    sync_leitstand()
    sync_cockpit()
    # Eingetragene Stände, nicht die Meldung von `claude` (die auch eine Arbeitskopie meinen kann).
    _log("installiert: " + (", ".join(sorted(set(installed))) if versions else "keine Meldung"))
    if versions:
        target = max(versions, key=_version_tuple)
        state = load_state()
        if state.get("target_version") != target:
            state["target_version"] = target
            state["arrived_at"] = clock.now()
            save_state(state)


# --------------------------------------------------------------------------- reload


_ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?")
_TOKEN_RE = re.compile(r"\x1b\[([0-9;:]*)m|\x1b\[[0-?]*[ -/]*[@-~]"
                       r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?|\x1b.?|(.)", re.S)
OBSERVE_READ_S = 1.5
TYPE_WAIT_S = 0.5


def _sgr(params: str, fg: bool, dim: bool) -> "tuple[bool, bool]":
    """Grau-Zustand nach einer SGR-Folge (wie herdr_kontext, #1178): grau = SGR 2 oder
    Vordergrund 38;2;95;95;95 (Vorschlagstext)."""
    parts, i = params.replace(":", ";").split(";"), 0
    while i < len(parts):
        p = parts[i]
        if p in ("", "0"):
            fg, dim = False, False
        elif p == "2":
            dim = True
        elif p == "22":
            dim = False
        elif p in ("38", "48", "58") and parts[i + 1:i + 2] == ["2"]:
            if p == "38":
                fg = parts[i + 2:i + 5] == ["95", "95", "95"]
            if not (p == "38" and fg):
                dim = False  # Farbtext ist kein grauer Vorschlag
            i += 4
        elif p in ("38", "48", "58") and parts[i + 1:i + 2] == ["5"]:
            fg, dim, i = (False if p == "38" else fg), False, i + 2
        elif p == "39" or p in {str(n) for n in (*range(30, 38), *range(90, 98))}:
            fg = False
        i += 1
    return fg, dim


def _chars(raw: str) -> list:
    out, fg, dim = [], False, False
    for m in _TOKEN_RE.finditer(raw):
        if m.group(2) is not None:
            out.append((m.group(2), fg or dim))
        elif m.group(1) is not None:
            fg, dim = _sgr(m.group(1), fg, dim)
    return out


def _is_rule(line: str) -> bool:
    raw = _ANSI_RE.sub("", line).rstrip()
    s = raw.strip()
    lead = len(raw) - len(raw.lstrip())  # Titel-Linie: höchstens ein Leerzeichen (#1372)
    if (lead <= 1 and raw[:lead] == " " * lead and len(s) >= 20 and "❯" not in s
            and re.fullmatch(r"[^─\n]+… ─", s)):
        return True  # obere Linie mit gekürztem Sitzungstitel (#1358)
    return len(s) >= 3 and bool(re.fullmatch(r"─{2,}(?: [^─\n]+ ─+)?", s))


def _input_chars(screen: str) -> "list | None":
    """Zeichen hinter `❯` zwischen den letzten zwei Trennlinien; None, wenn unlesbar oder
    mehrzeilig."""
    lines = [ln.rstrip("\r") for ln in screen.split("\n")]
    rules = [i for i, ln in enumerate(lines) if _is_rule(ln)]
    if len(rules) < 2 or rules[-1] - rules[-2] < 2:
        return None
    inner = lines[rules[-2] + 1:rules[-1]]
    if any(_ANSI_RE.sub("", ln).strip() for ln in inner[1:]):
        return None
    chars = _chars(inner[0])
    seen = [c for c, _g in chars]
    if "❯" not in seen or any(not c.isspace() for c in seen[:seen.index("❯")]):
        return None
    return chars[seen.index("❯") + 1:]


def typed_text(screen: str) -> "str | None":
    """Nicht graue Zeichen der Eingabezeile (None = unlesbar)."""
    if not isinstance(screen, str) or not screen:
        return None
    chars = _input_chars(screen)
    return None if chars is None else "".join(c for c, g in chars if not g).strip()


def input_box_empty(screen: str) -> bool:
    """Positivprüfung: Eingabezeile lesbar und ohne eigenen Text (grauer Vorschlag zählt
    als leer)."""
    return typed_text(screen) == ""


def _observe(binary: str, term: str) -> str:
    """Ausgabe von `hc attach <t> --observe` in einem eigenen Pseudo-Terminal (#1178)."""
    import fcntl
    import pty
    import select
    import struct
    import termios
    import tty
    master, slave = pty.openpty()
    try:
        tty.setraw(slave)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 200, 0, 0))
        env = {k: v for k, v in os.environ.items() if k != "HC_TERMINAL_ID"}
        proc = subprocess.Popen([binary, "attach", term, "--observe"], stdin=slave,
                                stdout=slave, stderr=subprocess.DEVNULL, close_fds=True,
                                start_new_session=True, env=env)
    finally:
        os.close(slave)
    data, end = b"", time.monotonic() + OBSERVE_READ_S
    try:
        while time.monotonic() < end:
            if select.select([master], [], [], 0.05)[0]:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if not chunk:
                    break
                data += chunk
            elif proc.poll() is not None:
                break
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=2)
        os.close(master)
    return data.decode("utf-8", errors="replace")


def _key(ch: str) -> str:
    return "space" if ch == " " else ch


class Herdr:
    """Schnittstelle zur Herdr-App über `hc` (#1358; vorher das abgeschaltete `herdr`)."""

    def __init__(self, binary: str):
        self.bin = binary

    def _json(self, args: list, timeout: float = 15):
        return _parse_json_output(_text(_call([self.bin, *args], timeout=timeout)))

    def _terminals(self) -> list:
        data = self._json(["ls", "--json"])
        items = data.get("terminals") if isinstance(data, dict) else None
        return [t for t in items if isinstance(t, dict)] if isinstance(items, list) else []

    def agents(self) -> list:
        """Lokale claude-Sitzungen (Adresse ohne `maschine/`); andere Rechner starten ihren
        eigenen Lauf."""
        out = []
        for t in self._terminals():
            addr = t.get("address")
            if t.get("agent") == "claude-code" and isinstance(addr, str) and "/" not in addr:
                out.append({"agent": "claude", "pane_id": addr,
                            "agent_status": t.get("status")})
        return out

    def _info(self, pane: str) -> dict:
        data = self._json(["get", pane, "--json"], timeout=5)
        return data if isinstance(data, dict) else {}

    def status_of(self, pane: str) -> "str | None":
        status = self._info(pane).get("status")
        return status.get("state") if isinstance(status, dict) else None

    def pid(self, pane: str) -> "int | None":
        try:
            return int(self._info(pane).get("pid"))
        except Exception:
            return None

    def screen(self, pane: str) -> str:
        try:
            return _observe(self.bin, pane)
        except Exception:
            return ""

    def _keys(self, pane: str, *keys: str) -> bool:
        proc = _call([self.bin, "keys", pane, *keys], timeout=15)
        return proc is not None and proc.returncode == 0

    def _take_back(self, pane: str, typed: "str | None") -> bool:
        if typed is not None and typed.endswith(RELOAD_TEXT):
            self._keys(pane, *["backspace"] * len(RELOAD_TEXT))
        return False

    def send_reload(self, pane: str) -> bool:
        """Zeichen tippen, Zeile prüfen (genau der Text), nochmals Ruhezustand prüfen,
        enter, auf `Reloaded` warten. Bei jeder Abweichung: Tippen zurücknehmen."""
        if not self._keys(pane, *[_key(c) for c in RELOAD_TEXT]):
            return self._take_back(pane, self._typed(pane))
        time.sleep(TYPE_WAIT_S)
        typed = self._typed(pane)
        if typed != RELOAD_TEXT or self.status_of(pane) not in SENDABLE_STATUS:
            return self._take_back(pane, typed)
        if not self._keys(pane, "enter"):
            return False
        end = time.monotonic() + WAIT_OUTPUT_MS / 1000
        while time.monotonic() < end:
            data = self._json(["read", pane, "--json"], timeout=10)
            if isinstance(data, dict) and RELOAD_MATCH in str(data.get("text", "")):
                return True
            time.sleep(1)
        return False

    def _typed(self, pane: str) -> "str | None":
        return typed_text(self.screen(pane))

    def machines(self) -> list:
        data = self._json(["machine", "ls", "--json"])
        items = data.get("machines") if isinstance(data, dict) else None
        return [m for m in items if isinstance(m, dict)] if isinstance(items, list) else []


def process_start(pid) -> "float | None":
    if pid is None:
        return None
    ps = find_binary("ps", extra_dirs=False)
    if not ps:
        return None
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    proc = _call([ps, "-o", "lstart=", "-p", str(pid)], timeout=10, env=env)
    if proc is None or proc.returncode != 0:
        return None
    text = " ".join(_text(proc).split())
    if not text:
        return None
    try:
        return time.mktime(time.strptime(text, "%a %b %d %H:%M:%S %Y"))
    except Exception:
        return None


def _valid_pane(pane) -> bool:
    return isinstance(pane, str) and bool(pane) and not pane.startswith("-")


@contextmanager
def _typing_lock(pane: str):
    """#1723: dieselbe Datei hält `herdr_kontext.py helfer`, solange er im Terminal arbeitet.
    False = belegt. Die Sperre endet mit dem Prozess, alte Dateien stören also nie."""
    import fcntl
    name = re.sub(r"[^A-Za-z0-9._-]", "_", pane)
    path = _home() / ".claude" / "openspec-kontext" / f"{name}.tippen.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
            return
        yield True


def _reload_pane(herdr: Herdr, pane: str) -> bool:
    """Neuladen senden, wenn kein Helfer dort arbeitet und Status und Eingabebox es sicher
    erlauben (zweimal geprüft, zuletzt direkt vor dem Senden)."""
    with _typing_lock(pane) as free:
        if not free or not input_box_empty(herdr.screen(pane)):
            return False
        if herdr.status_of(pane) not in SENDABLE_STATUS or not input_box_empty(
                herdr.screen(pane)):
            return False
        sent = herdr.send_reload(pane)
    _log(f"gesendet an {pane}: {'ok' if sent else 'ohne Bestätigung'}")
    return sent


def reload_round(herdr: Herdr, clock: Clock) -> bool:
    """Eine Runde; True = es bleibt etwas offen (pending)."""
    state = load_state()
    target = state.get("target_version")
    state["last_run"] = clock.now()
    if not target or not _installed_version():  # Rechner ohne Plugin: überspringen (#1358)
        state["pending"] = False
        save_state(state)
        return False
    try:
        arrived = float(state.get("arrived_at") or 0)
    except (TypeError, ValueError):
        arrived = 0.0
    done = [k for k in state.get("done", []) if isinstance(k, str)
            and k.endswith("|" + str(target))]
    own = os.environ.get("HC_TERMINAL_ID", "")
    pending = False
    for agent in herdr.agents():
        pane = agent.get("pane_id")
        if agent.get("agent") != "claude" or not _valid_pane(pane) or pane == own:
            continue
        pid = herdr.pid(pane)
        key = f"{pane}|{pid}|{target}"
        if key in done:
            continue
        started = process_start(pid)
        if started is not None and started >= arrived + START_GRACE_S:
            continue
        if agent.get("agent_status") in SENDABLE_STATUS and _reload_pane(herdr, pane):
            done.append(key)
        else:
            pending = True
    latest = load_state()
    if latest.get("target_version") == target:
        state = {**latest, "last_run": state["last_run"]}
    state["done"] = done[-500:]
    state["pending"] = pending
    save_state(state)
    return pending


def reload_loop(settings: dict, clock: Clock, herdr: "Herdr | None", between=None,
                on_rerun=None) -> None:
    """Runden bis nichts offen ist oder `retry_minutes` um sind; ein hinterlegter Auftrag
    (`on_rerun()` True) startet die Wiederholzeit neu (#1358)."""
    if herdr is None:
        return
    limit = max(0, int(settings.get("retry_minutes", DEFAULTS["retry_minutes"]))) * 60
    start = clock.elapsed
    first = True
    while True:
        pending = reload_round(herdr, clock)
        if first and between is not None:
            between()
        first = False
        if not pending or clock.elapsed - start + ROUND_S > limit:
            if on_rerun is None or not on_rerun():
                return
            start = clock.elapsed
            continue
        clock.wait_round()
        if on_rerun is not None and on_rerun():
            start = clock.elapsed


# --------------------------------------------------------------------------- run


def _ssh_binary() -> "str | None":
    env_bin = os.environ.get("OPENSPEC_PLUGIN_REFRESH_SSH", "")
    if env_bin:
        return env_bin if _is_exe(env_bin) else None
    return find_binary("ssh", extra_dirs=False)


def _newest_module() -> Path:
    """`core/hooks/plugin_refresh.py` der höchsten installierten Version, sonst diese Datei."""
    data = _load_json(_installed_path())
    entries = [e for k in _plugin_keys(data) for e in data["plugins"][k]
               if isinstance(e, dict) and e.get("version")
               and isinstance(e.get("installPath"), str)] if isinstance(data, dict) else []
    if entries:
        best = max(entries, key=lambda e: _version_tuple(str(e["version"])))
        candidate = Path(best["installPath"]) / "core" / "hooks" / "plugin_refresh.py"
        if candidate.is_file():
            return candidate
    return Path(__file__).resolve()


def _own_address(host: str) -> bool:
    """True, wenn `host` dieser Rechner ist: nur eigene Adressen lassen sich binden."""
    try:
        infos = socket.getaddrinfo(host, 0, type=socket.SOCK_STREAM)
    except Exception:
        return False
    for family, kind, proto, _name, addr in infos:
        try:
            with socket.socket(family, kind, proto) as sock:
                sock.bind(addr)
            return True
        except Exception:
            continue
    return False


def _ssh_known(ssh: str, alias: str) -> bool:
    """Kennt die SSH-Konfiguration den Namen (eigener HostName) und ist es ein anderer Rechner?"""
    found = re.search(r"^hostname (\S+)$", _text(_call([ssh, "-G", alias])), re.M)
    return bool(found) and found.group(1) != alias and not _own_address(found.group(1))


def _hosts(herdr: Herdr, ssh: str) -> list:
    """Verbundene Rechner laut `hc machine ls`; ist die Liste leer, die bekannten SSH-Ziele
    (#1775: auf iMac und Server kennt hc keine anderen Rechner)."""
    machines = herdr.machines()
    if not machines:
        return [alias for alias in KNOWN_HOSTS if _ssh_known(ssh, alias)]
    hosts = [m.get("target") or m.get("label") for m in machines if m.get("state") == "connected"]
    return [h for h in hosts if isinstance(h, str) and h and not h.startswith("-")
            and not any(c.isspace() for c in h)]


def spread_to_machines(herdr: Herdr) -> None:
    ssh = _ssh_binary()
    if not ssh:
        return
    try:
        source = _newest_module().read_bytes()
    except Exception:
        return
    # ClearAllForwardings: belegte Weiterleitungen aus der SSH-Konfiguration brechen sonst ab (#1403)
    opts = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10",
            "-o", "ClearAllForwardings=yes"]
    for host in _hosts(herdr, ssh):
        copy = _call([ssh, *opts, host,
                      "mkdir -p ~/.claude/openspec && "
                      "cat > ~/.claude/openspec/plugin_refresh.py.tmp && "
                      "mv ~/.claude/openspec/plugin_refresh.py.tmp "
                      "~/.claude/openspec/plugin_refresh.py"],
                     timeout=60, stdin_bytes=source)
        if copy is None or copy.returncode != 0:
            _log(f"verteilen nach {host}: Kopie fehlgeschlagen: {_error_line(copy)}")
            continue
        _log(f"verteilen nach {host}: kopiert, starte Lauf")
        _call([ssh, *opts, host,
               "cd ~ && nohup python3 ~/.claude/openspec/plugin_refresh.py run --local-only "
               "</dev/null >/dev/null 2>&1 &"], timeout=60)


def do_run(settings: dict, clock: Clock, local_only: bool) -> None:
    do_update(settings, clock)
    herdr_bin = find_binary("hc")
    herdr = Herdr(herdr_bin) if herdr_bin else None
    between = None
    if herdr is not None and not local_only:
        def between():
            spread_to_machines(herdr)
    reload_loop(settings, clock, herdr, between=between,
                on_rerun=lambda: handle_rerun(settings, clock, herdr, local_only))


def handle_rerun(settings: dict, clock: Clock, herdr: "Herdr | None",
                 local_only: bool) -> bool:
    """Hinterlegten Auftrag abarbeiten: neu installieren, bei `spread` neu verteilen."""
    kind = take_rerun()
    if kind is None:
        return False
    _log(f"Auftrag {kind} übernommen")
    do_update(settings, clock)
    if kind == "spread" and not local_only:
        if herdr is None:
            herdr_bin = find_binary("hc")
            herdr = Herdr(herdr_bin) if herdr_bin else None
        if herdr is not None:
            spread_to_machines(herdr)
    return True


# --------------------------------------------------------------------------- hook


def spawn(subcommand: str, *extra: str) -> None:
    """Losgelöster Start dieses Moduls; Fehler werden geschluckt."""
    try:
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), subcommand, *extra],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)
    except Exception:
        pass


def _loaded_version() -> "str | None":
    root = os.environ.get("CLAUDE_PLUGIN_ROOT", "")
    if not root:
        return None
    data = _load_json(Path(root) / ".claude-plugin" / "plugin.json")
    version = data.get("version") if isinstance(data, dict) else None
    return str(version) if version else None


def _installed_version() -> "str | None":
    data = _load_json(_installed_path())
    if not isinstance(data, dict):
        return None
    versions = [str(e.get("version")) for k in _plugin_keys(data) for e in data["plugins"][k]
                if isinstance(e, dict) and e.get("version")]
    return max(versions, key=_version_tuple) if versions else None


def hook(settings: dict, clock: Clock) -> None:
    payload = {}
    try:
        if not sys.stdin.isatty():
            payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    event = payload.get("hook_event_name")
    now = clock.now()
    if event == "SessionStart":
        interval = int(settings.get("check_interval_minutes", 60)) * 60
        if interval <= 0:
            return
        state = load_state()
        try:
            last = float(state.get("last_check") or 0)
        except (TypeError, ValueError):
            last = 0.0
        if now - last < interval:
            return
        state["last_check"] = now
        save_state(state)
        spawn("run")
    elif event == "Stop":
        state = load_state()
        if state.get("pending") is not True:
            return
        try:
            last = float(state.get("last_run") or 0)
        except (TypeError, ValueError):
            last = 0.0
        if now - last <= STOP_MIN_AGE_S:
            return
        spawn("reload")
    elif event == "UserPromptSubmit":
        if os.environ.get("HC_TERMINAL_ID"):
            return
        loaded = _loaded_version()
        installed = _installed_version()
        if not loaded or not installed:
            return
        if _version_tuple(loaded) >= _version_tuple(installed):
            return
        session = str(payload.get("session_id") or "")
        marker = f"{session}|{installed}"
        state = load_state()
        notices = [n for n in state.get("notices", []) if isinstance(n, str)]
        if marker in notices:
            return
        notices.append(marker)
        state["notices"] = notices[-MAX_NOTICES:]
        save_state(state)
        text = (f"Hinweis Plugin agent-os-openspec: In dieser Sitzung ist noch Version "
                f"{loaded} geladen, installiert ist {installed}. Den neuen Stand lädt "
                f"`/reload-plugins` oder ein Neustart der Sitzung (#746).")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": text}}))


# --------------------------------------------------------------------------- main


def main(argv: list) -> int:
    command = argv[0] if argv else ""
    if command not in ("update", "reload", "run", "hook"):
        return 0
    if _env_disabled():
        return 0
    settings = load_settings()
    if not _enabled(settings):
        return 0
    clock = Clock()
    if command == "hook":
        hook(settings, clock)
        return 0
    local_only = "--local-only" in argv[1:]
    if not acquire_lock():
        if command in ("run", "update"):
            kind = "spread" if command == "run" and not local_only else "local"
            leave_rerun(kind)
            _log(f"{command}: Sperre belegt, Auftrag {kind} hinterlegt")
        return 0
    _log(" ".join(["start", command, *argv[1:]]))
    try:
        if command == "update":
            do_update(settings, clock)
        elif command == "reload":
            herdr_bin = find_binary("hc")
            reload_loop(settings, clock, Herdr(herdr_bin) if herdr_bin else None)
        elif command == "run":
            do_run(settings, clock, local_only)
        while (kind := take_rerun()) is not None:
            _log(f"Auftrag {kind} übernommen (Schluss)")
            do_run(settings, clock, local_only or kind != "spread")
    finally:
        release_lock()
    _respawn_if_pending(local_only)
    return 0


def _respawn_if_pending(local_only: bool) -> None:
    """Auftrag nach dem Freigeben (Rennen im letzten Moment): Folgelauf starten, die Datei
    bleibt liegen und wird von dessen Schlussteil übernommen. Nicht, wenn die Datei sich nicht
    löschen lässt: jeder Folgelauf startete sonst wieder einen (#1397)."""
    if _rerun_stuck:
        _log("Auftrag nicht löschbar: kein Folgelauf")
        return
    try:
        kind = _rerun_path().read_text(encoding="utf-8").strip()
    except Exception:
        return
    _log(f"Auftrag {kind or 'local'} nach Ende: starte Folgelauf")
    if kind == "spread" and not local_only:
        spawn("run")
    else:
        spawn("run", "--local-only")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BaseException:
        pass
    sys.exit(0)
