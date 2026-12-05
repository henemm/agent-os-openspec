#!/usr/bin/env python3
"""Plugin-Aktualisierung aller Sitzungen (Issue #746).

Eigenständiges Hilfsprogramm, nur Standardbibliothek, kein Import aus anderen Hooks.

Unterbefehle:
  update              jede Installation von agent-os-openspec auf diesem Rechner
                      aktualisieren, Altlasten in installed_plugins.json aufräumen
  reload              in jede ruhende herdr-Sitzung mit leerer Eingabezeile genau einmal
                      `/reload-plugins --force` senden (lokal auf diesem Rechner)
  run [--local-only]  update + reload, danach (ohne --local-only) dasselbe auf jedem
                      aktivierten herdr-Rechner per ssh starten
  hook                Claude-Code-Hook (SessionStart, Stop, UserPromptSubmit), liest das
                      Ereignis als JSON von stdin

Leitplanken (bewusste Ausnahme von „herdr tippt nie“, #662/#663):
  - einziger gesendeter Text ist exakt `/reload-plugins --force`
  - nie in die eigene Pane (HERDR_PANE_ID)
  - nur bei agent_status idle/done UND positiv erkannter leerer Eingabebox; beides wird
    direkt vor dem Senden erneut geprüft; im Zweifel wird nicht gesendet
  - Abschalten: `plugin_refresh.enabled: false` oder OPENSPEC_PLUGIN_REFRESH=0

Exit ist immer 0 (fail-open); Hooks schreiben nichts auf stdout/stderr außer dem
Einmal-Hinweis bei UserPromptSubmit.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PLUGIN_NAME = "agent-os-openspec"
RELOAD_TEXT = "/reload-plugins --force"
RELOAD_MATCH = "Reloaded"
SENDABLE_STATUS = ("idle", "done")
START_GRACE_S = 60          # Prozessstart nach Ankunft + 60 s gilt als „schon neu“
ROUND_S = 60                # logischer Abstand der Wiederholungsrunden
STOP_MIN_AGE_S = 120        # Stop-Hook startet reload erst, wenn der letzte Lauf älter ist
WAIT_OUTPUT_MS = 20000
CONFIG_NAMES = ("openspec.yaml", "config.yaml", ".openspec.yaml")
DEFAULTS = {"enabled": True, "prune_stale": True, "check_interval_minutes": 60,
            "retry_minutes": 30}
DEFAULT_BIN_DIRS = ("~/.local/bin", "/opt/homebrew/bin", "/usr/local/bin")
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
    if name == "herdr":
        env_bin = os.environ.get("HERDR_BIN_PATH", "")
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
    path = _installed_path()
    try:
        current = path.read_bytes()
    except Exception:
        return
    if hashlib.sha256(current).digest() != hashlib.sha256(original).digest():
        return
    try:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        backup = path.with_name(f"{path.name}.bak-{stamp}-{os.getpid()}")
        backup.write_bytes(original)
        tmp = path.with_name(f"{path.name}.tmp-{os.getpid()}")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        if hashlib.sha256(path.read_bytes()).digest() != hashlib.sha256(original).digest():
            tmp.unlink()
            return
        os.replace(tmp, path)
    except Exception:
        pass


def do_update(settings: dict, clock: Clock) -> None:
    claude = find_binary("claude")
    if not claude:
        return
    try:
        original = _installed_path().read_bytes()
        data = json.loads(original.decode("utf-8"))
    except Exception:
        return
    home = str(_home())
    versions = []
    for key in _plugin_keys(data):
        marketplace = key.split("@", 1)[1]
        if not marketplace or marketplace.startswith("-"):
            continue
        _call([claude, "plugin", "marketplace", "update", marketplace], timeout=120, cwd=home)
        seen = set()
        for entry in data["plugins"][key]:
            if not isinstance(entry, dict):
                continue
            scope = entry.get("scope")
            if not isinstance(scope, str) or not scope or scope.startswith("-"):
                continue
            path = entry.get("projectPath")
            if isinstance(path, str) and path:
                if not os.path.exists(path):
                    continue
                root = _project_root(path)
                if not os.path.isdir(root):
                    continue
            elif scope == "user":
                root = None
            else:
                continue
            if (root, scope) in seen:
                continue
            seen.add((root, scope))
            proc = _call([claude, "plugin", "update", key, "--scope", scope, "--json"],
                         timeout=180, cwd=root or home)
            result = _parse_json_output(_text(proc))
            if isinstance(result, dict) and result.get("newVersion"):
                versions.append(str(result["newVersion"]))
    if settings.get("prune_stale") is not False:
        prune_stale(original)
    if versions:
        target = max(versions, key=_version_tuple)
        state = load_state()
        if state.get("target_version") != target:
            state["target_version"] = target
            state["arrived_at"] = clock.now()
            save_state(state)


# --------------------------------------------------------------------------- reload


def input_box_empty(screen: str) -> bool:
    """Positivprüfung: die letzten zwei Linienzeilen (─) schließen genau eine Zeile ein,
    die mit ❯ beginnt und danach leer ist oder nur gedimmten Text enthält."""
    if not isinstance(screen, str) or not screen:
        return False
    lines = [ln.rstrip("\r") for ln in screen.split("\n")]
    rules = []
    for i, raw in enumerate(lines):
        plain = _ESC_RE.sub("", raw).strip()
        if plain and set(plain) == {"─"}:
            rules.append(i)
    if len(rules) < 2:
        return False
    top, bottom = rules[-2], rules[-1]
    if bottom - top != 2:
        return False
    return _prompt_line_empty(lines[top + 1])


def _sgr_dim(params: str, dim: bool) -> bool:
    """Dim-Zustand nach einer SGR-Folge. Gedimmt nur durch einen eigenständigen Parameter 2;
    Reset (leer/0) und 22 heben ihn auf. Farbangaben (38/48/58, auch mit Doppelpunkt) oder
    nicht eindeutig lesbare Folgen: nachfolgender Text gilt als nicht gedimmt."""
    if ":" in params:
        return False
    for param in params.split(";"):
        if param in ("", "0", "22"):
            dim = False
        elif not param.isdigit():
            return False
        elif int(param) in (38, 48, 58):
            return False
        elif param == "2":
            dim = True
    return dim


def _prompt_line_empty(raw: str) -> bool:
    dim = False
    seen_prompt = False
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\x1b":
            match = _SGR_RE.match(raw, i)
            if not match:
                return False  # unbekannte Steuerfolge: im Zweifel nicht senden
            dim = _sgr_dim(match.group(1), dim)
            i = match.end()
            continue
        if not seen_prompt:
            if ch == "❯":
                seen_prompt = True
            elif not ch.isspace():
                return False
        elif not ch.isspace() and not dim:
            return False
        elif ch.isspace() and ch not in (" ", " ", "\t"):
            return False
        i += 1
    return seen_prompt


class Herdr:
    def __init__(self, binary: str):
        self.bin = binary

    def _json(self, args: list, timeout: float = 15):
        return _parse_json_output(_text(_call([self.bin, *args], timeout=timeout)))

    def agents(self) -> list:
        data = self._json(["agent", "list"])
        try:
            agents = data["result"]["agents"]
        except Exception:
            return []
        return [a for a in agents if isinstance(a, dict)] if isinstance(agents, list) else []

    def status_of(self, pane: str) -> "str | None":
        for agent in self.agents():
            if agent.get("pane_id") == pane:
                return agent.get("agent_status")
        return None

    def pid(self, pane: str) -> "int | None":
        data = self._json(["pane", "process-info", "--pane", pane])
        try:
            procs = data["result"]["process_info"]["foreground_processes"]
        except Exception:
            return None
        if not isinstance(procs, list) or not procs:
            return None
        chosen = next((p for p in procs if isinstance(p, dict) and p.get("name") == "claude"),
                      procs[0])
        try:
            return int(chosen.get("pid"))
        except Exception:
            return None

    def screen(self, pane: str) -> str:
        proc = _call([self.bin, "pane", "read", pane, "--source", "visible",
                      "--format", "ansi"], timeout=15)
        if proc is None or proc.returncode != 0:
            return ""
        return _text(proc)

    def send_reload(self, pane: str) -> bool:
        proc = _call([self.bin, "pane", "run", pane, RELOAD_TEXT], timeout=15)
        if proc is None or proc.returncode != 0:
            return False
        proc = _call([self.bin, "pane", "wait-output", "--match", RELOAD_MATCH,
                      "--timeout", str(WAIT_OUTPUT_MS), pane],
                     timeout=WAIT_OUTPUT_MS / 1000 + 10)
        return proc is not None and proc.returncode == 0

    def machines(self) -> list:
        data = self._json(["machine", "list", "--json"])
        if isinstance(data, dict):
            data = (data.get("result") or {}).get("machines") if isinstance(
                data.get("result"), dict) else data.get("machines")
        return [m for m in data if isinstance(m, dict)] if isinstance(data, list) else []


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


def reload_round(herdr: Herdr, clock: Clock) -> bool:
    """Eine Runde; True = es bleibt etwas offen (pending)."""
    state = load_state()
    target = state.get("target_version")
    state["last_run"] = clock.now()
    if not target:
        state["pending"] = False
        save_state(state)
        return False
    try:
        arrived = float(state.get("arrived_at") or 0)
    except (TypeError, ValueError):
        arrived = 0.0
    done = [k for k in state.get("done", []) if isinstance(k, str)
            and k.endswith("|" + str(target))]
    own = os.environ.get("HERDR_PANE_ID", "")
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
        # Neuladen nötig; senden nur, wenn Status und Eingabebox es sicher erlauben.
        if agent.get("agent_status") not in SENDABLE_STATUS:
            pending = True
            continue
        if not input_box_empty(herdr.screen(pane)):
            pending = True
            continue
        # Erneute Prüfung direkt vor dem Senden.
        if herdr.status_of(pane) not in SENDABLE_STATUS or not input_box_empty(
                herdr.screen(pane)):
            pending = True
            continue
        if herdr.send_reload(pane):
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


def reload_loop(settings: dict, clock: Clock, herdr: "Herdr | None", between=None) -> None:
    if herdr is None:
        return
    limit = max(0, int(settings.get("retry_minutes", DEFAULTS["retry_minutes"]))) * 60
    first = True
    while True:
        pending = reload_round(herdr, clock)
        if first and between is not None:
            between()
        first = False
        if not pending or clock.elapsed + ROUND_S > limit:
            return
        clock.wait_round()


# --------------------------------------------------------------------------- run


def _ssh_binary() -> "str | None":
    env_bin = os.environ.get("OPENSPEC_PLUGIN_REFRESH_SSH", "")
    if env_bin:
        return env_bin if _is_exe(env_bin) else None
    return find_binary("ssh", extra_dirs=False)


def spread_to_machines(herdr: Herdr) -> None:
    ssh = _ssh_binary()
    if not ssh:
        return
    try:
        source = Path(__file__).resolve().read_bytes()
    except Exception:
        return
    opts = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
    for machine in herdr.machines():
        if machine.get("enabled") is not True:
            continue
        host = machine.get("target") or machine.get("label")
        if not isinstance(host, str) or not host or host.startswith("-") or any(
                c.isspace() for c in host):
            continue
        copy = _call([ssh, *opts, host,
                      "mkdir -p ~/.claude/openspec && "
                      "cat > ~/.claude/openspec/plugin_refresh.py.tmp && "
                      "mv ~/.claude/openspec/plugin_refresh.py.tmp "
                      "~/.claude/openspec/plugin_refresh.py"],
                     timeout=60, stdin_bytes=source)
        if copy is None or copy.returncode != 0:
            continue
        _call([ssh, *opts, host,
               "cd ~ && nohup python3 ~/.claude/openspec/plugin_refresh.py run --local-only "
               "</dev/null >/dev/null 2>&1 &"], timeout=60)


def do_run(settings: dict, clock: Clock, local_only: bool) -> None:
    do_update(settings, clock)
    herdr_bin = find_binary("herdr")
    herdr = Herdr(herdr_bin) if herdr_bin else None
    between = None
    if herdr is not None and not local_only:
        def between():
            spread_to_machines(herdr)
    reload_loop(settings, clock, herdr, between=between)


# --------------------------------------------------------------------------- hook


def spawn(subcommand: str) -> None:
    """Losgelöster Start dieses Moduls; Fehler werden geschluckt."""
    try:
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), subcommand],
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
        if os.environ.get("HERDR_ENV") or os.environ.get("HERDR_PANE_ID"):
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
    if not acquire_lock():
        return 0
    try:
        if command == "update":
            do_update(settings, clock)
        elif command == "reload":
            herdr_bin = find_binary("herdr")
            reload_loop(settings, clock, Herdr(herdr_bin) if herdr_bin else None)
        elif command == "run":
            do_run(settings, clock, "--local-only" in argv[1:])
    finally:
        release_lock()
    return 0


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except BaseException:
        pass
    sys.exit(0)
