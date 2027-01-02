#!/usr/bin/env python3
"""SessionStart-Banner: zeigt, welche Framework-Version wirklich geladen ist.

Ausgabe (stdout, JSON) → `systemMessage`, die Claude Code dem User anzeigt:

    agent-os-openspec 3.23.0 aktiv

Zusaetzlich eine Warnzeile, wenn `setup.py --command-aliases` erzeugte
Befehls-Kopien in `~/.claude/commands` oder `<projekt>/.claude/commands`
veraltet sind. Solche Vollkopien (Skills mit `disable-model-invocation: true`)
aendern sich bei einem Plugin-Update NICHT mit — der User tippt `/name` und
bekommt still die alte Anleitung. Soll-Inhalt und Vergleich kommen aus
`alias_sync.py`, derselben Logik, mit der setup.py die Kopien schreibt.

Zwei Regeln haelt der Banner dabei ein (#163): Kopien mit einem beweisbar
neueren Versions-Marker als die geladene Fassung bleiben unerwaehnt — ein
Neuerzeugen wuerde sie herabstufen. Und der genannte Reparatur-Befehl kommt
immer aus der INSTALLIERTEN Fassung; laesst sie sich nicht aufloesen, nennt
der Banner gar keinen Pfad.

Der genannte Befehl ist immer `--refresh-aliases` (#205), nie `--command-aliases`:
er ueberschreibt nur vorhandene veraltete Kopien und legt nie eine neue Datei an —
sicher auch im globalen Scope `~`, wo `--command-aliases` projekteigene Befehle
ueberschatten wuerde (#87).

Seit #399 erledigt der Start die ungefaehrliche Wartung selbst, statt dem User
Befehle zu nennen: veraltete Kurzbefehle in `~` werden aufgefrischt, ein
sauberer Haupt-Ordner wird fast-forward nachgezogen. Sichtbar bleibt nur
Klartext ("Kurzbefehle aktualisiert (N)", "Projektstand aktualisiert (N
Änderungen)"). Was der Start nicht beheben darf (Projekt-Kurzbefehle sind
versioniert; Haupt-Ordner mit lokalen Aenderungen), geht nur als
`additionalContext` an Claude. Bei `source == "compact"` keine Wartung.
Ein offener Mehr-Issue-Auftrag (`.claude/auftrag.json`, #551) geht bei jeder
Quelle als Satz in den `additionalContext`. Ebenso geht bei jeder Quelle die
Umgebung (neue Herdr-App, altes herdr, keine) samt Befehlen dorthin (#1115).

Robust by design: jede Exception → still Exit 0. Ein Banner darf den
Session-Start nie blockieren. Bei `framework: {enabled: false}` bzw.
OPENSPEC_FRAMEWORK=off wird nichts ausgegeben.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent


def plugin_root() -> Path:
    env = os.environ.get("CLAUDE_PLUGIN_ROOT", "").strip()
    if env:
        return Path(env)
    # core/hooks/session_banner.py → Plugin-Wurzel zwei Ebenen darueber
    return _HOOK_DIR.parent.parent


def plugin_version(root: Path) -> "str | None":
    try:
        data = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
    except Exception:
        return None
    version = data.get("version") if isinstance(data, dict) else None
    return version if isinstance(version, str) and version else None


def _read_payload() -> dict:
    """SessionStart-Payload von stdin (einmal gelesen), sonst {} — wirft nie."""
    try:
        if sys.stdin is None or sys.stdin.isatty():
            return {}
        raw = sys.stdin.read()
        data = json.loads(raw) if raw.strip() else {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _payload_str(payload: dict, key: str) -> "str | None":
    value = payload.get(key)
    return value if isinstance(value, str) and value else None


def project_dir(payload_cwd: "str | None") -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR", "").strip()
    return Path(env or payload_cwd or os.getcwd())


def installed_plugin() -> "tuple[Path, str] | None":
    """setup.py-Pfad und Version der INSTALLIERTEN Fassung, sonst None.

    Wirft nie: fehlende oder defekte Registry-Datei ergibt None.

    Quelle ist `~/.claude/plugins/installed_plugins.json`: der Eintrag, dessen
    Schluessel mit `agent-os-openspec@` beginnt, bevorzugt `scope: user`. Die
    Version kommt aus der `plugin.json` dieser Installation, nicht aus dem
    Verzeichnisnamen. Aufloesbar ist sie nur, wenn dort auch wirklich eine
    `setup.py` liegt — sonst waere der Reparatur-Befehl eine Luege.

    Bewusst NICHT `CLAUDE_PLUGIN_ROOT`: das ist die beim Session-Start
    eingefrorene, moeglicherweise aeltere Fassung (#163).
    """
    registry = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
    entries = []
    try:
        data = json.loads(registry.read_text())
        for key, value in (data.get("plugins") or {}).items():
            if key.startswith("agent-os-openspec@") and isinstance(value, list):
                entries.extend(e for e in value if isinstance(e, dict))
    except Exception:
        return None
    if not entries:
        return None
    entry = next((e for e in entries if e.get("scope") == "user"), entries[0])
    install_path = entry.get("installPath")
    if not isinstance(install_path, str) or not install_path:
        return None
    root = Path(install_path)
    setup_py = root / "setup.py"
    version = plugin_version(root)
    if not setup_py.is_file() or not version:
        return None
    return setup_py, version


def _repair_hint(label: str, installed: "tuple[Path, str] | None") -> str:
    """Wie der User die Kopien erneuert — oder warum hier kein Befehl steht."""
    if installed is None:
        return ("installierte Plugin-Fassung nicht auffindbar — bitte Kopien "
                "nach dem Plugin-Update von Hand neu erzeugen")
    setup_py, version = installed
    # --refresh-aliases erneuert nur vorhandene, veraltete Kopien und legt nie
    # eine neue Datei an — kann daher nichts ueberschatten (#87), auch nicht
    # im globalen Scope `~` (#205).
    return f"aktualisieren mit {version}: python3 {setup_py} {label} --refresh-aliases"


def _alias_scopes(project: Path) -> "list[tuple[str, Path]]":
    """Scopes (Label, Pfad) fuer Alias-Pruefungen: ~ und, falls verschieden, das Projekt."""
    home = Path.home()
    scopes = [("~", home)]
    try:
        same = project.resolve() == home.resolve()
    except Exception:
        same = False
    if not same:
        scopes.append((str(project), project))
    return scopes


def refresh_home_aliases(root: Path) -> "list[str]":
    """Kurzbefehle in `~` selbst auffrischen (#399); sichtbare Zeile oder nichts.

    Gleiche Regeln wie `setup.py --refresh-aliases`: legt nie an, stuft nie
    herab (#163), fasst nur markierte Dateien an. Fehler → still nichts;
    Uebersprungenes (Symlink, Schreibschutz) wird mitgezaehlt (#400).
    """
    skipped: list = []
    try:
        from alias_sync import refresh_aliases
        refreshed, removed = refresh_aliases(
            root / "skills", Path.home() / ".claude" / "commands", plugin_version(root),
            skipped=skipped,
        )
    except Exception:
        return []
    count = len(refreshed) + len(removed)
    if count and skipped:
        return [f"Kurzbefehle aktualisiert ({count}) · {len(skipped)} übersprungen"]
    if count:
        return [f"Kurzbefehle aktualisiert ({count})"]
    if skipped:
        return [f"Kurzbefehle: {len(skipped)} übersprungen"]
    return []


def project_alias_context(root: Path, project: Path) -> "list[str]":
    """Hinweise an Claude zu veralteten Kurzbefehlen im Projekt-Scope (#399).

    Das Projekt-Scope ist versioniert — der Start schreibt dort nie; ein
    Schreiben wuerde den Haupt-Ordner aendern und das Nachziehen blockieren.
    """
    from alias_sync import find_removed_aliases, find_stale_aliases

    try:
        installed = installed_plugin()
    except Exception:
        installed = None
    lines = []
    for label, scope in _alias_scopes(project)[1:]:
        commands = scope / ".claude" / "commands"
        try:
            stale = find_stale_aliases(root / "skills", commands,
                                       loaded_version=plugin_version(root))
            removed = [p.stem for p in find_removed_aliases(commands)]
        except Exception:
            continue
        hint = _repair_hint(label, installed)
        if stale:
            lines.append(f"Veraltete Kurzbefehl-Kopien im Projekt: {', '.join(stale)} "
                         f"(Scope {label}) — {hint}")
        if removed:
            if installed is None:
                hint = (f"aufraeumen per --refresh-aliases im Scope {label} "
                        "(installierte Plugin-Fassung nicht auffindbar)")
            lines.append(f"Kurz-Alias(e) entfernter Befehle im Projekt: {', '.join(removed)} "
                         f"(Scope {label}) — {hint}")
    if lines:
        lines.append("Diese Dateien sind versioniert und wurden beim Start nicht geaendert: "
                     "im Arbeitsordner mit --refresh-aliases auffrischen und mit der "
                     "naechsten Aenderung mitliefern.")
    return lines


_FETCH_TIMEOUT_S = 3


_PLINK_VARIANTS = ("plink", "putty", "tortoiseplink")


def _ssh_program(cmd: str) -> str:
    """Basisname des Programms im ssh-Kommando, klein und ohne .exe.

    Kein POSIX-shlex: der wuerde Backslashes unquotierter Windows-Pfade
    (C:\\...\\ssh.exe) verschlucken (#379).
    """
    cmd = cmd.strip()
    if cmd[:1] in ("'", '"'):
        end = cmd.find(cmd[0], 1)
        prog = cmd[1:end] if end > 0 else cmd[1:]
    else:
        prog = cmd.split()[0] if cmd.split() else ""
    base = prog.replace("\\", "/").rsplit("/", 1)[-1].lower()
    return base[:-4] if base.endswith(".exe") else base


def _core_ssh_command(cwd, timeout: float = 1) -> str:
    """`core.sshCommand` aus der Git-Config oder "" — wirft nie."""
    import subprocess
    if cwd is None:
        return ""
    try:
        r = subprocess.run(["git", "config", "--get", "core.sshCommand"], cwd=str(cwd),
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                           stdin=subprocess.DEVNULL, text=True, timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def _batch_ssh(env: dict, cwd=None, timeout: float = 1) -> None:
    """Eigenes ssh-Kommando des Users behalten, aber nie ohne BatchMode (#371).

    `-oBatchMode=yes` versteht nur OpenSSH. Bei plink/putty brach der Fetch
    sonst ab und die Warnung fiel still weg (#379) — dort bleibt alles, wie es
    ist. Ein gesetztes GIT_SSH ohne GIT_SSH_COMMAND bleibt ebenfalls unberuehrt:
    GIT_SSH_COMMAND hat Vorrang und wuerde den Client des Users ersetzen. Aus
    demselben Grund dient ein konfiguriertes `core.sshCommand` als Basis statt
    eines nackten `ssh`.
    """
    ssh = env.get("GIT_SSH_COMMAND", "").strip()
    if not ssh and env.get("GIT_SSH", "").strip():
        return
    if env.get("GIT_SSH_VARIANT", "").strip().lower() in _PLINK_VARIANTS:
        return
    if not ssh:
        ssh = _core_ssh_command(cwd, timeout)
    ssh = ssh or "ssh"
    if "BatchMode" in ssh:
        return
    if _ssh_program(ssh) == "ssh":
        env["GIT_SSH_COMMAND"] = f"{ssh} -oBatchMode=yes"


def _monotonic() -> float:
    import time
    return time.monotonic()


def _git_env() -> dict:
    # Kein Dialog beim Session-Start: weder Terminal- noch GUI-Abfrage (VS Code
    # setzt GIT_ASKPASS), weder ssh-askpass noch Git Credential Manager.
    return dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="", SSH_ASKPASS="",
                SSH_ASKPASS_REQUIRE="never", GCM_INTERACTIVE="never")


def _git(args: "list[str]", cwd: Path, timeout: float) -> "str | None":
    """git-Ausgabe oder None (Fehler, Timeout, kein Repo) — wirft nie."""
    import subprocess
    env = _git_env()
    if "fetch" in args:
        # Nur der Fetch nutzt ssh. Das Config-Lesen zaehlt zum Timeout des
        # Aufrufs, damit ein haengendes `git config` das Budget nicht sprengt (#382).
        start = _monotonic()
        try:
            _batch_ssh(env, cwd, min(1.0, timeout))
        except Exception:
            pass
        timeout = max(0.1, timeout - (_monotonic() - start))
    try:
        # Eigene Prozessgruppe: beim Timeout endet die GANZE Kette (remote-http,
        # Credential-Helper, ssh) — nicht nur git selbst (#371).
        proc = subprocess.Popen(["git", *args], cwd=str(cwd), stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                text=True, env=env, start_new_session=True)
    except Exception:
        return None
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        if "fetch" in args:
            _kill_fetch_group(proc, cwd)
        else:
            _kill_group(proc)
        return None
    except Exception:
        _kill_group(proc)
        return None
    return out.strip() if proc.returncode == 0 else None


_PROC_ROOT = "/proc"
_LSOF_TIMEOUT_S = 1.0


def _kill_fetch_group(proc, cwd: Path) -> None:
    """Fetch-Gruppe anhalten, ihre offenen tmp_*-Dateien merken, Gruppe beenden,
    genau diese Dateien loeschen (#911). Wirft nie; die Gruppe endet immer."""
    import signal
    offen = None
    # Waechter vor dem Anhalten: stirbt der Hook zwischen SIGSTOP und SIGKILL,
    # beendet er die Gruppe trotzdem. Ohne Waechter wird nicht angehalten.
    waechter = _start_waechter(proc.pid)
    try:
        if waechter is not None:
            os.killpg(proc.pid, signal.SIGSTOP)
            offen = _open_files(proc.pid)
    except Exception:
        offen = None
    finally:
        _kill_group(proc)
        _stop_waechter(waechter)
    try:
        if offen:
            _remove_tmp_files(offen, cwd)
    except Exception:
        pass


_WAECHTER_S = 3.0
_WAECHTER_PY = ("import os,sys,time\ntime.sleep(float(sys.argv[2]))\n"
                "try:\n    os.killpg(int(sys.argv[1]), 9)\nexcept Exception:\n    pass\n")


def _start_waechter(pgid: int):
    """Abgekoppelter Prozess, der die Gruppe nach _WAECHTER_S hart beendet, oder None."""
    import subprocess
    import sys
    if not sys.executable:
        return None
    try:
        return subprocess.Popen([sys.executable, "-I", "-S", "-c", _WAECHTER_PY,
                                 str(pgid), str(_WAECHTER_S)],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True)
    except Exception:
        return None


def _stop_waechter(waechter) -> None:
    """Waechter samt seiner Gruppe beenden und einsammeln; wirft nie."""
    if waechter is not None:
        _kill_group(waechter)


def _open_files(pgid: int) -> "set[str] | None":
    """Offene Dateien der Prozessgruppe (Linux /proc, sonst lsof) oder None."""
    if Path(_PROC_ROOT).is_dir():
        return _proc_open_files(pgid)
    return _lsof_open_files(pgid)


def _proc_open_files(pgid: int) -> "set[str]":
    files: "set[str]" = set()
    for entry in Path(_PROC_ROOT).iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat_line = (entry / "stat").read_text()
            if int(stat_line.rsplit(")", 1)[1].split()[2]) != pgid:
                continue
            for fd in (entry / "fd").iterdir():
                files.add(os.readlink(fd))
        except Exception:
            continue
    return files


def _lsof_open_files(pgid: int) -> "set[str] | None":
    import subprocess
    import sys
    # UTF-8-Locale: unter LC_ALL=C maskiert lsof Nicht-ASCII-Pfade.
    env = {k: v for k, v in os.environ.items() if k not in ("LC_ALL", "LANG")}
    env["LC_CTYPE"] = "en_US.UTF-8" if sys.platform == "darwin" else "C.UTF-8"
    try:
        res = subprocess.run(["lsof", "-n", "-P", "-w", "-g", str(pgid), "-Fn"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             stdin=subprocess.DEVNULL, encoding="utf-8",
                             errors="surrogateescape", env=env,
                             timeout=_LSOF_TIMEOUT_S)
    except Exception:
        return None
    if res.returncode != 0:
        return None
    return {line[1:] for line in res.stdout.splitlines() if line.startswith("n/")}


def _remove_tmp_files(offen: "set[str]", cwd: Path) -> None:
    """Nur tmp_*-Dateien im objects-Ordner des (gemeinsamen) Repos loeschen."""
    common = _git(["rev-parse", "--git-common-dir"], cwd, 1)
    if not common:
        return
    objects = os.path.realpath(str(Path(cwd) / common / "objects"))
    # Pfade, die lsof maskiert (Backslash-Escapes) oder in abweichender
    # Gross-/Kleinschreibung meldet, passen nicht und bleiben bewusst liegen.
    for name in offen:
        real = os.path.realpath(name)
        if not os.path.basename(real).startswith("tmp_"):
            continue
        if os.path.commonpath([objects, real]) != objects or real == objects:
            continue
        try:
            if os.path.isfile(real):
                os.unlink(real)
        except Exception:
            pass


def _kill_group(proc) -> None:
    """Prozessgruppe beenden; wirft nie."""
    import signal
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    try:
        proc.wait(timeout=1)
    except Exception:
        pass


_TOTAL_BUDGET_S = 8.0  # Hook-Timeout ist 10 s (#399); Rest fuer Start und Ausgabe
_MERGE_TIMEOUT_S = 4.0
_MIN_MERGE_S = 0.5


_MERGE_LOG = "agentos-nachziehen.log"
_MERGE_LOG_MAX = 64 * 1024
# Exit-Code landet auch bei Ende im Hintergrund und bei Signal (128+n) im Protokoll (#1121).
# Argumente nur als Positionsparameter, nie in den Text eingesetzt.
_MERGE_SH = '"$@"; rc=$?; echo "exit=$rc"; exit $rc'


def _merge_log(folder: Path) -> "Path | None":
    """Pfad des Merge-Protokolls `<git-dir>/agentos-nachziehen.log` oder None."""
    gitdir = _git(["rev-parse", "--absolute-git-dir"], folder, 1)
    return Path(gitdir) / _MERGE_LOG if gitdir else None


def _open_merge_log(folder: Path, upstream: str):
    """Protokoll zum Anhaengen (ab 64 KB neu) mit Kopfzeile, sonst None — wirft nie."""
    from datetime import datetime, timezone
    try:
        log = _merge_log(folder)
        if log is None:
            return None
        mode = "w" if log.exists() and log.stat().st_size >= _MERGE_LOG_MAX else "a"
        fh = open(log, mode)
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        fh.write(f"--- {stamp} merge --ff-only {upstream} in {folder}\n")
        fh.flush()
        return fh
    except Exception:
        return None


def _ff_merge(folder: Path, upstream: str, timeout: float) -> str:
    """`git merge --ff-only --no-overwrite-ignore` mit Protokoll; "ok", "fehler" oder
    "laeuft". Nach der Wartezeit wird nur nicht mehr gewartet, der Merge wird nie
    beendet (#1121, kippt das SIGTERM aus #399). Wirft nie."""
    import subprocess
    log = _open_merge_log(folder, upstream)
    try:
        proc = subprocess.Popen(
            ["sh", "-c", _MERGE_SH, "sh", "git", "-c", "maintenance.auto=false",
             "-c", "gc.auto=0", "-c", "merge.autoStash=false", "merge", "--ff-only",
             "--no-overwrite-ignore", "--quiet",
             upstream],
            cwd=str(folder), stdout=log or subprocess.DEVNULL, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, env=_git_env(), start_new_session=True)
    except Exception:
        return "fehler"
    finally:
        if log is not None:
            log.close()
    try:
        proc.wait(timeout=max(0.1, timeout))
    except Exception:
        return "laeuft"
    return "ok" if proc.returncode == 0 else "fehler"


def _behind_check_enabled() -> bool:
    try:
        from config_loader import load_config
        return (load_config().get("session_banner") or {}).get("behind_check", True) is not False
    except Exception:
        return True


def _main_checkout(cwd: Path, left) -> "tuple[Path, str | None] | None":
    """(Haupt-Ordner = erster Eintrag von `git worktree list`, Zweig oder None bei
    detached), auch aus einem Worktree (#1069); der Banner misst dort nie (#399)."""
    listing = _git(["worktree", "list", "--porcelain"], cwd, left(1))
    if not listing:
        return None
    first = listing.split("\n\n", 1)[0].splitlines()
    path = next((ln.split(" ", 1)[1] for ln in first if ln.startswith("worktree ")), None)
    branch = next((ln.split(" ", 1)[1] for ln in first if ln.startswith("branch ")), None)
    if not path:
        return None
    return Path(path), (branch.removeprefix("refs/heads/") if branch else None)


def _same_dir(a, b) -> bool:
    try:
        return Path(a).resolve() == Path(b).resolve()
    except Exception:
        return False


def worktree_main_folder(cwd: Path, timeout: float = 2) -> "Path | None":
    """Haupt-Ordner, wenn cwd in einem verknuepften Worktree liegt (eigenes Git-Verzeichnis
    ungleich dem gemeinsamen; --separate-git-dir und Submodule zaehlen nicht), sonst None."""
    dirs = (_git(["rev-parse", "--git-dir", "--git-common-dir"], cwd, timeout) or "").split("\n")
    if len(dirs) != 2 or _same_dir(Path(cwd) / dirs[0], Path(cwd) / dirs[1]):
        return None
    checkout = _main_checkout(cwd, lambda cap: min(cap, timeout))
    return checkout[0] if checkout else None


class SyncResult:
    """status: aktuell | nachgezogen | lokal_voraus | nicht_nachgezogen | nicht_messbar
    | laeuft_noch (Merge laeuft nach der Wartezeit im Hintergrund zu Ende, #1121)"""

    def __init__(self, status: str, folder, count: int = 0, reason: str = "",
                 upstream: str = "") -> None:
        self.status, self.folder, self.count = status, folder, count
        self.reason, self.upstream = reason, upstream
        self.lock_moved: "Path | None" = None  # gesicherte index.lock (#1141)
        self.switched_from: "str | None" = None  # Zweigwechsel auf den Standardzweig (#1550)
        self.saved_files: list = []  # einzeln genannte gesicherte Dateien (Option, #1550)
        self.saved: "Path | None" = None  # Sicherungsordner agentos-reste/<Zeit> (#1550)
        self.left_over = ""  # was nach einem Abbruch anders ist als vorher (#1815)
        self.setup_patch: "Path | None" = None  # Patch der Setup-Reste unter .claude/ (#1627)


def _default_branch(folder: Path, left) -> "str | None":
    """Standardzweig: Ziel von origin/HEAD, ersatzweise main, dann master."""
    ref = _git(["symbolic-ref", "-q", "refs/remotes/origin/HEAD"], folder, left(1))
    if ref and ref.startswith("refs/remotes/origin/"):
        return ref[len("refs/remotes/origin/"):]
    for name in ("main", "master"):
        if _git(["rev-parse", "-q", "--verify", f"refs/heads/{name}"], folder, left(1)):
            return name
    return None


def _count(folder: Path, rev_range: str, left) -> "int | None":
    out = _git(["rev-list", "--count", rev_range], folder, left(1))
    return int(out) if out and out.isdigit() else None


def _upstream(folder: Path, branch: str, left) -> "tuple[str | None, str | None, str]":
    """(Upstream, Remote, Grund) — Upstream None, wenn nicht vergleichbar."""
    upstream = _git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", f"{branch}@{{u}}"],
                    folder, left(1))
    if not upstream:
        return None, None, f"Der Zweig {branch} hat keinen Upstream"
    remote = _git(["config", f"branch.{branch}.remote"], folder, left(1))  # darf `/` enthalten
    if not remote or remote == ".":
        return None, None, f"Der Upstream {upstream} liegt nicht auf einem Remote"
    return upstream, remote, ""


def _fetch(folder: Path, remote: str, deadline: float, fetch_timeout: float, left) -> bool:
    """Fetch; ein schneller Fehlschlag (Ref-Sperre, paralleler Nachzug) einmal wiederholen."""
    import time
    for attempt in range(2):
        if _monotonic() >= deadline:
            return False
        start = _monotonic()
        if _git(["-c", "maintenance.auto=false", "-c", "gc.auto=0", "fetch", "--quiet",
                 "--no-recurse-submodules", remote], folder, left(fetch_timeout)) is not None:
            return True
        if attempt or _monotonic() - start >= 1.0:
            return False
        time.sleep(0.2)
    return False


_UNSAVED = "Im Hauptordner gibt es ungespeicherte Änderungen an versionierten Dateien"


_STATUS_RECHECKS = 4
_STATUS_PAUSE_S = 0.2


def _status(folder: Path, left) -> "str | None":
    """`git status --porcelain`; eine schmutzige Messung wird kurz nachgemessen (#1106).

    Läuft gleichzeitig ein Fast-Forward (anderer Abgleich), ist der Index schon neu und
    `HEAD` noch alt: `status` zeigt dann kurz gestagte Dateien. Nur was über rund eine
    Sekunde schmutzig bleibt, gilt als ungespeicherte Änderung."""
    import time
    status = _git(["--no-optional-locks", "status", "--porcelain", "--untracked-files=no"], folder, left(2))
    for _ in range(_STATUS_RECHECKS):
        if not status or left(_STATUS_PAUSE_S) < _STATUS_PAUSE_S:
            break
        time.sleep(_STATUS_PAUSE_S)
        status = _git(["--no-optional-locks", "status", "--porcelain", "--untracked-files=no"], folder, left(2))
    return status


def _overlap(folder: Path, upstream: str, left) -> bool:
    """Beruehrt der eingehende Stand lokal geaenderte Dateien (#1815)? Im Zweifel ja."""
    try:
        import main_folder_heal
        return main_folder_heal.changes_overlap(folder, upstream, left(3))
    except Exception:
        return True


def _blocker(folder: Path, upstream: str, left, untouched_ok: bool = False,
             pushed_ok: bool = False) -> "str | None":
    """Grund in Alltagssprache, warum nicht nachgezogen werden darf, sonst None.

    `untouched_ok` (nur `sync-main`, #1815): geaenderte Dateien, die der eingehende Stand
    nicht beruehrt, blockieren nicht; `merge --ff-only` laesst sie stehen.
    `pushed_ok` (#1815): eigene Commits blockieren nicht, sie liegen schon auf dem Server."""
    for name in ("MERGE_HEAD", "rebase-merge", "rebase-apply"):
        marker = _git(["rev-parse", "--git-path", name], folder, left(1))
        if marker is None:
            return "Der Zustand des Hauptordners ist nicht lesbar"
        if (folder / marker).exists():
            return ("Im Hauptordner ist ein Zusammenführen von Ständen unterbrochen und "
                    f"nicht abgeschlossen ({name})")
    status = _status(folder, left)
    if status is None:
        return "Der Zustand des Hauptordners ist nicht lesbar"
    if status and not (untouched_ok and not _overlap(folder, upstream, left)):
        return _UNSAVED
    if not pushed_ok and _git(["merge-base", "--is-ancestor", "HEAD", upstream],
                              folder, left(1)) is None:
        return ("Der Hauptordner enthält eigene Änderungen, die auf dem Server fehlen "
                "(Historie abgewichen)")
    return None


def _branch_reason(current: "str | None", default: str) -> str:
    if current is None:
        return ("Der Hauptordner steht auf keinem Zweig (losgelöster Stand), nicht auf "
                f"dem Standardzweig {default}")
    return f"Der Hauptordner steht auf dem Zweig {current}, nicht auf dem Standardzweig {default}"


def _retry_after_failed_merge(folder: Path, branch: str, upstream: str, deadline: float,
                              left, untouched_ok: bool = False) -> SyncResult:
    """Nach gescheitertem Fast-Forward (`index.lock`) neu messen; 0 gilt als erledigt."""
    import time
    lock = _git(["rev-parse", "--git-path", "index.lock"], folder, left(1))
    end = min(deadline, _monotonic() + 2.0)
    while lock and (folder / lock).exists() and _monotonic() < end:
        time.sleep(0.1)
    behind = _count(folder, f"refs/heads/{branch}..{upstream}", left)
    if behind == 0:
        return SyncResult("aktuell", folder, upstream=upstream)
    if (behind and _blocker(folder, upstream, left, untouched_ok) is None
            and deadline - _monotonic() >= _MIN_MERGE_S):
        outcome = _ff_merge(folder, upstream, min(_MERGE_TIMEOUT_S, deadline - _monotonic()))
        if outcome == "ok":
            return SyncResult("nachgezogen", folder, behind, upstream=upstream)
        if outcome == "laeuft":
            return SyncResult("laeuft_noch", folder, behind, upstream=upstream)
    log = _merge_log(folder)
    reason = "Das Nachziehen ist fehlgeschlagen oder hat zu lange gedauert"
    if log is not None:
        reason += f" (Protokoll: {log})"
    return SyncResult("nicht_nachgezogen", folder, behind or 0, upstream=upstream,
                      reason=reason)


def _heal(folder: Path, upstream: str, left, differing_ok: bool = False) -> "tuple[str | None, list]":
    """Inhaltsgleiche unversionierte Dateien beiseitelegen (#1121); wirft nie."""
    try:
        import main_folder_heal
        return main_folder_heal.heal_untracked(folder, upstream, left(3), differing_ok)
    except Exception:
        return None, []


def _heal_remnants(folder: Path, upstream: str, left, pyc_ok: bool = False,
                   differing_ok: bool = False,
                   pushed_ok: bool = False) -> "tuple[str | None, list]":
    """Reste eines abgebrochenen Nachziehens sichern und herstellen (#1141); wirft nie,
    jeder Fehler blockiert wie bisher."""
    try:
        import main_folder_heal
        reason, remnants = main_folder_heal.heal_remnants(folder, upstream, left(8), pyc_ok,
                                                         differing_ok)
    except Exception:
        return _UNSAVED, []
    if reason is None:
        reason = _blocker(folder, upstream, left, pushed_ok=pushed_ok)
    return reason, remnants


def _heal_setup(folder: Path, left) -> "tuple[str | None, Path | None, list]":
    """Versionierte Setup-Reste unter .claude/ als Patch sichern (#1627); wirft nie."""
    try:
        import main_folder_heal
        return main_folder_heal.heal_setup_remnants(folder, left(8))
    except Exception:
        return _UNSAVED, None, []


def _restore(moved: list, remnants: "list | None" = None, folder: "Path | None" = None,
             patch: "Path | None" = None) -> None:
    if patch and folder:
        try:
            import main_folder_heal
            main_folder_heal.restore_setup(folder, patch)
        except Exception:
            pass
    if not moved and not remnants:
        return
    try:
        import main_folder_heal
        main_folder_heal.restore(moved)
        main_folder_heal.restore_remnants(remnants)
    except Exception:
        pass


def _pull_forward(folder: Path, branch: str, upstream: str, count: int, deadline: float,
                  left, save_setup: bool = False, untouched_ok: bool = False) -> SyncResult:
    """Haupt-Ordner fast-forward nachziehen oder den Grund nennen."""
    reason = _blocker(folder, upstream, left, untouched_ok)
    moved: list = []
    remnants: list = []
    patch: "Path | None" = None
    setup_files: list = []
    if reason == _UNSAVED:
        reason, remnants = _heal_remnants(folder, upstream, left)
        if reason is not None and save_setup and reason.startswith(_UNSAVED):
            why, patch, setup_files = _heal_setup(folder, left)
            reason = why or _blocker(folder, upstream, left)
    if reason is None and deadline - _monotonic() < _MIN_MERGE_S:
        reason = "Das Zeitbudget war erschöpft"
    if reason is None:
        reason, moved = _heal(folder, upstream, left)
    if reason is not None:
        _restore(moved, remnants, folder, patch)
        return SyncResult("nicht_nachgezogen", folder, count, reason, upstream)
    outcome = _ff_merge(folder, upstream, min(_MERGE_TIMEOUT_S, deadline - _monotonic()))
    if outcome in ("ok", "laeuft"):
        res = SyncResult("nachgezogen" if outcome == "ok" else "laeuft_noch", folder, count,
                         upstream=upstream)
    else:
        res = _retry_after_failed_merge(folder, branch, upstream, deadline, left, untouched_ok)
        if res.status == "nicht_nachgezogen":
            _restore(moved, remnants, folder, patch)
    if patch and res.status in ("nachgezogen", "laeuft_noch"):
        res.setup_patch, res.saved_files = patch, setup_files
    return res


def _saved_dir(*moved: list) -> "Path | None":
    for item in (m for group in moved for m in group if m[1] is not None):
        parts = item[1].parts
        if "agentos-reste" in parts:
            return Path(*parts[:parts.index("agentos-reste") + 2])
    return None


def _pushed(folder: Path, current: str, remote: str, left) -> bool:
    """Liegt der ganze Stand des Zweigs auf dem Server (kein Commit nur lokal)?"""
    return bool(_git(["for-each-ref", "--count=1", "--format=%(refname)", "--contains",
                      f"refs/heads/{current}", f"refs/remotes/{remote}/"], folder, left(3)))


_SWITCH_S = 10.0
_MIN_SWITCH_S = 2.0
_BACK_S = 3.0  # fuer den Rueckweg frei gehalten, damit das Gesamtbudget haelt (#1815)


def _switch(folder: Path, branch: str, timeout: float) -> str:
    """Zweig wechseln, ohne ignorierte Dateien zu ueberschreiben: "ok", "fehler", "laeuft".
    Es zaehlt, wo HEAD danach steht (ein post-checkout-Hook kann scheitern, obwohl
    gewechselt wurde). Der Wechsel wird nie mittendrin beendet (#1815). Wirft nie."""
    import subprocess
    try:
        proc = subprocess.Popen(["git", "checkout", "-q", "--no-overwrite-ignore", branch],
                                cwd=str(folder), stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                env=_git_env(), start_new_session=True)
    except Exception:
        return "fehler"
    try:
        proc.wait(timeout=max(0.1, timeout))
    except Exception:
        pass
    running = proc.poll() is None
    head = _git(["symbolic-ref", "-q", "HEAD"], folder, 2)
    if head and head.strip() == f"refs/heads/{branch}":
        return "ok"
    return "laeuft" if running else "fehler"


def _full_status(folder: Path, left) -> "str | None":
    return _git(["--no-optional-locks", "status", "--porcelain"], folder, left(3))


def _undo(folder: Path, before: "str | None", remnants: list, moved: list, left) -> str:
    """Gesichertes zuruecklegen; was danach anders ist als vorher, als Satz, sonst ""
    (#1815: kein "nichts geaendert", wenn es nicht stimmt)."""
    _restore(moved, remnants)
    kept = [f"{src.relative_to(folder)} (gesichert: {dest})" for src, dest in
            [*remnants, *moved] if dest is not None and os.path.lexists(dest)]
    if kept:
        return "Nicht zurückgelegt: " + ", ".join(kept)
    if _full_status(folder, left) != before:
        return "Der Hauptordner ist nicht ganz wie vorher, bitte den Stand dort prüfen"
    return ""


def _leave_reason(folder: Path, current: str, branch: str, upstream: str, remote: str, left,
                  save_differing: bool) -> "tuple[str | None, bool]":
    """(Grund gegen das Verlassen des Zweigs, hat er einen anderen Verlauf?)"""
    def ancestor(name: str) -> bool:
        return _git(["merge-base", "--is-ancestor", f"refs/heads/{name}", upstream],
                    folder, left(2)) is not None

    foreign = not ancestor(current)
    if foreign:
        pushed = _pushed(folder, current, remote, left)
        if not (pushed and save_differing):
            hint = (" (liegt aber vollständig auf dem Server; zurückholen mit "
                    "`sync-main --abweichende-sichern`)" if pushed else "")
            return f"er enthält Eigenes, das nicht in {upstream} steht{hint}", True
    if not ancestor(branch) and _count(folder, f"refs/heads/{branch}..{upstream}", left) != 0:
        return (f"der Standardzweig {branch} enthält eigene Änderungen, die auf dem Server "
                "fehlen (Historie abgewichen)"), foreign
    return None, foreign


def _leave_branch(folder: Path, current: "str | None", branch: str, upstream: str, left,
                  save_differing: bool = False,
                  remote: str = "origin") -> "tuple[str | None, str, list, list]":
    """Hauptordner von einem ausgelieferten Zweig auf den Standardzweig holen (#1550).
    (Status, Grund, versionierte Reste, unversionierte Reste): Status None heisst
    gewechselt, "laeuft_noch" der Wechsel laeuft weiter, sonst legt der Aufrufer zurueck.
    Nie loeschen. Mit `save_differing` auch von einem Zweig mit anderem Verlauf, wenn sein
    Stand ganz auf dem Server liegt (#1815: Inhalt kam ueber andere Commits an)."""
    stop, base = "nicht_nachgezogen", _branch_reason(current, branch)
    if current is None:
        return stop, base, [], []
    why, foreign = _leave_reason(folder, current, branch, upstream, remote, left, save_differing)
    if why:
        return stop, f"{base}; {why}", [], []
    reason = _blocker(folder, upstream, left, pushed_ok=foreign)
    remnants: list = []
    moved: list = []
    if reason == _UNSAVED:
        reason, remnants = _heal_remnants(folder, upstream, left, pyc_ok=True,
                                         differing_ok=save_differing, pushed_ok=foreign)
    if reason is None:
        reason, moved = _heal(folder, upstream, left, save_differing)
    need = _MIN_SWITCH_S + _BACK_S
    if reason is None and left(need) < need:
        reason = "Das Zeitbudget war erschöpft"
    if reason is None:
        outcome = _switch(folder, branch, left(_SWITCH_S + _BACK_S) - _BACK_S)
        if outcome == "laeuft":
            return "laeuft_noch", "", remnants, moved
        if outcome == "fehler":
            reason = f"Der Wechsel auf {branch} ist fehlgeschlagen"
    if reason is not None:
        return stop, f"{base}; {reason}", remnants, moved
    return None, "", remnants, moved


def _named(folder: Path, remnants: list, moved: list) -> "list[str]":
    """Gesicherte Dateien einzeln; lokal Geloeschtes hat keine Sicherung (#1815)."""
    return sorted(str(src.relative_to(folder)) + ("" if dest else " (war gelöscht)")
                  for src, dest in [*remnants, *moved])


def _sync_folder(folder: Path, fetch_timeout: float, deadline: float,
                 default_branch_only: bool, leave_branch: bool = False,
                 save_differing: bool = False, save_setup: bool = False,
                 untouched_ok: bool = False) -> SyncResult:
    def left(cap: float) -> float:
        return max(0.1, min(cap, deadline - _monotonic()))

    if _git(["rev-parse", "--git-dir"], folder, left(1)) is None:
        return SyncResult("nicht_messbar", folder, reason="Kein Git-Repository")
    current = _git(["symbolic-ref", "-q", "HEAD"], folder, left(1))
    current = current.removeprefix("refs/heads/") if current else None
    branch = _default_branch(folder, left) if default_branch_only else current
    if not branch:
        return SyncResult("nicht_messbar", folder,
                          reason="Kein Zweig ausgecheckt, also kein Upstream zum Vergleich")
    upstream, remote, why = _upstream(folder, branch, left)
    if not upstream:
        return SyncResult("nicht_messbar", folder, reason=why)
    if not _fetch(folder, remote, deadline, fetch_timeout, left):
        return SyncResult("nicht_messbar", folder, upstream=upstream,
                          reason=f"Abgleich mit dem Server ({remote}) fehlgeschlagen, offline?")
    behind = _count(folder, f"refs/heads/{branch}..{upstream}", left)
    if behind is None:
        return SyncResult("nicht_messbar", folder, upstream=upstream,
                          reason="Rückstand nicht messbar")
    def forward(end: float, rest) -> SyncResult:
        return _sync_branch(folder, branch, upstream, behind, end, rest, save_setup, untouched_ok)

    if not default_branch_only or current == branch:
        return forward(deadline, left)
    if not leave_branch:  # auch ohne Rueckstand nie "aktuell"
        return SyncResult("nicht_nachgezogen", folder, behind,
                          _branch_reason(current, branch), upstream)
    return _sync_from_branch(folder, current, branch, upstream, remote, behind, deadline, left,
                             save_differing, forward)


def _sync_from_branch(folder: Path, current: "str | None", branch: str, upstream: str,
                      remote: str, behind: int, deadline: float, left, save_differing: bool,
                      forward) -> SyncResult:
    """Erst auf den Standardzweig, dann nachziehen; scheitert es, alles zurueck (#1815)."""
    before = _full_status(folder, left)
    status, why, remnants, moved = _leave_branch(folder, current, branch, upstream, left,
                                                 save_differing, remote)
    if status == "nicht_nachgezogen":
        res = SyncResult(status, folder, behind, why, upstream)
        res.left_over = _undo(folder, before, remnants, moved, left)
        return res
    if status:
        res = SyncResult(status, folder, behind, upstream=upstream)
    else:
        end = deadline - _BACK_S
        res = forward(end, lambda cap: max(0.1, min(cap, end - _monotonic())))
        if res.status == "nicht_nachgezogen":
            back = _switch(folder, current, max(1.0, left(_SWITCH_S) - 1))
            if back == "ok":
                res.left_over = _undo(folder, before, remnants, moved, left)
                return res
            res.left_over = f"Der Wechsel zurück auf {current} " + (
                "läuft noch" if back == "laeuft" else "ist fehlgeschlagen")
    res.switched_from, res.saved = current, _saved_dir(remnants, moved)
    if save_differing:
        res.saved_files = _named(folder, remnants, moved)
    return res


def _sync_branch(folder: Path, branch: str, upstream: str, behind: int, deadline: float,
                 left, save_setup: bool = False, untouched_ok: bool = False) -> SyncResult:
    if behind == 0:
        ahead = _count(folder, f"{upstream}..refs/heads/{branch}", left)
        return SyncResult("lokal_voraus" if ahead else "aktuell", folder, upstream=upstream)
    return _pull_forward(folder, branch, upstream, behind, deadline, left, save_setup,
                         untouched_ok)


def _heal_lock(folder: Path, end: float) -> "Path | None":
    try:
        import main_folder_heal
        return main_folder_heal.heal_stale_lock(folder, max(0.1, min(2, end - _monotonic())))
    except Exception:
        return None


def sync_folder(folder, *, fetch_timeout: float = _FETCH_TIMEOUT_S,
                deadline: "float | None" = None,
                default_branch_only: bool = False, heal_lock: bool = False,
                leave_branch: bool = False, save_differing: bool = False,
                save_setup: bool = False, untouched_ok: bool = False) -> SyncResult:
    """Gemeinsamer Kern (#1069): Fetch, Rueckstand, Ausschlussgruende, `merge --ff-only`;
    `default_branch_only` (Ausloeser aus einem Worktree) nur der Standardzweig;
    `heal_lock` (nur `sync-main`, #1141) sichert eine verwaiste `index.lock`;
    `leave_branch` (nur `sync-main`, #1550) holt von einem ausgelieferten Zweig zurueck;
    `untouched_ok` (nur `sync-main`, #1815) laesst geaenderte Dateien ohne Ueberschneidung stehen.
    Wirft nie."""
    try:
        end = deadline if deadline is not None else _monotonic() + _TOTAL_BUDGET_S
        lock = _heal_lock(Path(folder), end) if heal_lock else None
        res = _sync_folder(Path(folder), fetch_timeout, end, default_branch_only, leave_branch,
                           save_differing, save_setup, untouched_ok)
        res.lock_moved = lock
        return res
    except Exception as exc:
        return SyncResult("nicht_messbar", folder, reason=f"interner Fehler ({type(exc).__name__})")


def stale_note(res: SyncResult, occasion: str) -> str:
    """Hinweis an Claude: Haupt-Ordner liegt zurueck und wurde nicht nachgezogen."""
    guard = _HOOK_DIR / "session_singleton_guard.py"
    return (f"Der Hauptordner {res.folder} liegt {res.count} Änderung(en) hinter dem Stand "
            f"auf dem Server ({res.upstream}) und wurde {occasion} NICHT nachgezogen. Grund: "
            f"{res.reason}. Auftrag an Claude: Erklaere dem PO in Klartext ohne Git-Vokabular, "
            "dass der Projektstand im Hauptordner veraltet ist und warum; analysiere Fehler "
            "nicht gegen diesen veralteten Stand. Nach Behebung des Grundes nachziehen "
            f"(auch aus einem Worktree): python3 {guard} sync-main")


def main_folder_sync(cwd: Path) -> "tuple[list[str], list[str]]":
    """(sichtbare Zeilen, Hinweise an Claude) zum Haupt-Ordner (#185, #399), nur wenn cwd
    der Haupt-Ordner ist; Regeln im Kern `sync_folder`. Schalter session_banner.behind_check."""
    if not _behind_check_enabled():
        return [], []
    deadline = _monotonic() + _TOTAL_BUDGET_S
    checkout = _main_checkout(cwd, lambda cap: max(0.1, min(cap, deadline - _monotonic())))
    if checkout is None or checkout[1] is None or not _same_dir(checkout[0], cwd):
        return [], []
    res = sync_folder(checkout[0], fetch_timeout=_FETCH_TIMEOUT_S, deadline=deadline)
    if res.status == "nachgezogen":
        return [f"Projektstand aktualisiert ({res.count} Änderungen)"], []
    if res.status == "nicht_nachgezogen":
        return [], [stale_note(res, "beim Start")]
    return [], []


def umgebung_context() -> str:
    """Umgebung der Sitzung samt passender Befehle (#1115), sonst "".

    Nur fuer Claude (`additionalContext`). Leer in der Cloud und bei
    `herdr.enabled: false`. Wirft nie.
    """
    try:
        if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
            return ""
        if str(_HOOK_DIR) not in sys.path:
            sys.path.insert(0, str(_HOOK_DIR))
        import herdr_bridge
        import herdr_env
        return herdr_env.start_hinweis() if herdr_bridge._enabled() else ""
    except Exception:
        return ""


def auftrag_context(project: Path) -> str:
    """Satz zum offenen Auftrag (#551) aus `<Haupt-Repo>/.claude/auftrag.json`, sonst "".

    Nur fuer Claude (`additionalContext`): nach `/clear` und `compact` ginge der
    Mehr-Issue-Auftrag sonst verloren. Wirft nie.
    """
    try:
        if str(_HOOK_DIR) not in sys.path:
            sys.path.insert(0, str(_HOOK_DIR))
        import hook_utils
        main = hook_utils.find_main_repo_from_worktree(Path(project)) or Path(project)
        return hook_utils.auftrag_note_text(hook_utils.read_auftrag(main))
    except Exception:
        return ""


_CLOUD_REF_RE = re.compile(r"^agent-os-openspec--v([0-9]+\.[0-9]+\.[0-9]+)$")


def cloud_pin_drift(root: Path, project: Path) -> "tuple[list[str], list[str]]":
    """(PO-Zeilen, Claude-Kontext), wenn der Cloud-Pin hinter dem lokalen Plugin liegt (#562).

    Nur lokal (`CLAUDE_CODE_REMOTE` != "true": in der Cloud IST der Pin das
    Framework). Die PO-Zeile nennt keinen Befehl (Regel aus #399); den Befehl
    bekommt nur Claude. Jeder Fehler ergibt keinen Hinweis (fail-open).
    """
    try:
        if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
            return [], []
        data = json.loads((project / ".claude" / "framework_version.json")
                          .read_text(encoding="utf-8"))
        ref = data.get("cloud_ref") if isinstance(data, dict) else None
        match = _CLOUD_REF_RE.match(ref) if isinstance(ref, str) else None
        if not match:
            return [], []
        if str(_HOOK_DIR) not in sys.path:
            sys.path.insert(0, str(_HOOK_DIR))
        from alias_sync import version_tuple
        local, pinned = version_tuple(plugin_version(root)), version_tuple(match.group(1))
        if local is None or pinned is None or local <= pinned:
            return [], []
        cmd = (f"python3 {shlex.quote(str(root / 'setup.py'))} "
               f"{shlex.quote(str(project))} --update")
    except Exception:
        return [], []
    return (["Cloud-Sitzungen nutzen noch einen älteren Stand des Frameworks; "
             "Claude bringt ihn auf den Stand dieses Geräts."],
            [f"Cloud-Pin {ref} liegt hinter dem lokalen Plugin (#562): im Projekt "
             f"`{cmd}` ausführen und die geänderten Dateien committen."])


def worktree_notice(cwd: Path) -> "tuple[str, str] | None":
    """Starthinweis, wenn das Projekt die Worktree-Pflicht abgeschaltet hat (#1048).

    (sichtbare Zeile, Kontext-Satz fuer Claude) oder None. Wirft nie.
    """
    try:
        from hook_utils import worktree_required
        if worktree_required(cwd):
            return None
    except Exception:
        return None
    return ("Worktree-Pflicht ist für dieses Projekt abgeschaltet: parallele "
            "Sitzungen im Hauptordner teilen sich Dateien und Git-Stand.",
            "Worktree-Pflicht abgeschaltet (worktree: required: false): alle "
            "Sitzungen im Hauptordner arbeiten im selben Zweig (ship.py schaltet "
            "den gemeinsamen Ordner auf den Feature-Zweig), teilen sich den "
            "Stop-Lock, und das LoC-Gate zählt alle offenen Änderungen mit, auch "
            "fremde.")


def build_output(root: Path, project: Path, cwd: "Path | None" = None,
                 source: "str | None" = None) -> "dict | None":
    """Hook-Ausgabe: sichtbare `systemMessage`, optional `additionalContext` fuer Claude."""
    version = plugin_version(root)
    if not version:
        return None
    lines = [f"agent-os-openspec {version} aktiv"]
    context: "list[str]" = []
    notice = worktree_notice(cwd or project)  # #1048: bei jeder Quelle
    if notice:
        lines.append(notice[0])
        context.append(notice[1])
    if source != "compact":  # nach Kontext-Kompaktierung keine Wartung (#399)
        lines.extend(refresh_home_aliases(root))
        try:
            context.extend(project_alias_context(root, project))
        except Exception:
            pass
        try:
            visible, hints = main_folder_sync(cwd or project)
        except Exception:
            visible, hints = [], []
        lines.extend(visible)
        context.extend(hints)
        drift_lines, drift_context = cloud_pin_drift(root, project)
        lines.extend(drift_lines)
        context.extend(drift_context)
    umgebung = umgebung_context()  # #1115: bei jeder Quelle, auch clear/compact
    if umgebung:
        context.append(umgebung)
    sentence = auftrag_context(project)  # #551: bei jeder Quelle, auch clear/compact
    if sentence:
        context.append(sentence)
    output: dict = {"systemMessage": "\n".join(lines)}
    if context:
        output["hookSpecificOutput"] = {"hookEventName": "SessionStart",
                                        "additionalContext": "\n".join(context)}
    return output


def main() -> None:
    sys.path.insert(0, str(_HOOK_DIR))
    from hook_utils import framework_disabled

    payload = _read_payload()
    payload_cwd = _payload_str(payload, "cwd")
    if framework_disabled():
        # #1048: auch ohne Framework nur den Worktree-Hinweis, sonst nichts.
        notice = worktree_notice(Path(payload_cwd) if payload_cwd
                                 else project_dir(payload_cwd))
        if notice:
            print(json.dumps({"systemMessage": notice[0],
                              "hookSpecificOutput": {"hookEventName": "SessionStart",
                                                     "additionalContext": notice[1]}},
                             ensure_ascii=False))
        return
    output = build_output(plugin_root(), project_dir(payload_cwd),
                          Path(payload_cwd) if payload_cwd else None,
                          _payload_str(payload, "source"))
    if output:
        print(json.dumps(output, ensure_ascii=False))
    try:  # #466: Herdr-Sidebar nach startup/resume/clear/compact wiederherstellen
        import herdr_bridge
        herdr_bridge.report_active()
    except Exception:
        pass
    try:  # #694: Nachfolgerin raeumt den Tab der Vorgaengerin nach ⏳ auf (Runner, detacht)
        import herdr_bridge
        herdr_bridge.start_predecessor_cleanup()
    except Exception:
        pass


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
