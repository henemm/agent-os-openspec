#!/usr/bin/env python3
"""Herdr-Bridge: meldet den Workflow-Stand an die Herdr-Sidebar (Issue #466).

Kein Hook — ein Utility, das workflow.py, phase_listener.py
und session_banner.py an ihren Schreibstellen aufrufen. Rein anzeigend: die
Bridge schreibt keinen State und uebernimmt nicht die State-Autoritaet der
offiziellen Herdr-Claude-Integration.

Aktiv nur, wenn ALLE Bedingungen gelten (sonst No-op ohne Seiteneffekt):
- Sitzung in der neuen Herdr-App (`herdr_env.umgebung() == "hc"`, Terminal-ID, Socket da)
- `config.yaml` -> `herdr.enabled` ist nicht `false` (Opt-out, Default an)
#1386: die Meldewege des alten herdr (`pane report-metadata`, Pane-Kennung, Sitzungs-Epic)
sind entfernt; `HERDR_BIN_PATH` (`_binary`) nutzt nur noch der Fernstart des Dirigenten.

Fail-open ist die tragende Anforderung: jede oeffentliche Funktion faengt alle
Ausnahmen, schreibt nie auf stdout/stderr und aendert keinen Exit-Code. Der
Herdr-Prozess laeuft detached (eigene Session, alle Streams DEVNULL), damit ein
haengendes Binary keinen Hook ausbremst.

Das Auto-/clear (#467) ist mit #663 entfernt: kein Code-Pfad tippt mehr in
einen Herdr-Pane; alte CLI-Aufrufe (`signal ...`, `auto-clear ...`) enden
still mit Exit 0.

Die Plan-Anzeige des alten herdr (Fenster „Workflow“, #476/#478/#496) ist mit #1383
entfernt; alte CLI-Aufrufe (`plan-pane`, `plan-pane-close`) enden still mit Exit 0.
Geblieben sind die geteilten Helfer (`_pp_log`, `_pp_flock`, `_pp_store`) und `plan_pane_settings().machines` (#765).

#667: `start_session` (aufgerufen von `workflow.py handoff --start`) startet das
naechste Issue eines autarken Auftrags per `pane run <neu> "exec claude
<Startauftrag>"`. Es startet nur einen Prozess und tippt nie in ein laufendes
Claude-Pane.

#694: Neuer Tab „#M Titel“ (`tab create ... --env OPENSPEC_HANDOFF_PREV_PANE=<eigen>
--no-focus`, Rueckfall `pane split` mit demselben Env). Der SessionStart der
Nachfolgerin startet `handoff-cleanup <prev>`: ruht die Vorgaengerin und ist die
Uebergabe belegt (sonst: letzte Marke ⏳), schliesst er den Tab der Vorgaengerin bzw. nur sie und ihre
Plan-Panes. Sperre `.claude/herdr_handoff_cleanup_<pane>.lock`, immer Exit 0.
#706: Er beobachtet bis 12 h (`_hc_watch`), solange beide Sitzungen existieren; zusaetzlich
schliesst die Nachfolgerin selbst: `workflow.py handoff --close-prev` (`close_predecessor`).

#1114: In der neuen Herdr-App (`herdr_env.umgebung() == "hc"`) raeumen `report_active`
und `clear` die Labels `openspec.*` am eigenen Terminal (`hc label`, `_app_*`); die
Workflow-Meldung (`report_workflow`, `build_report`) ist mit #1712 entfernt.

#1116: Dort laufen auch Start und Uebergabe (`start_session`, `handoff-cleanup`,
`close_predecessor`): Kennung ist die Terminal-ID (`eigene_sitzung`), gesteuert wird ueber
`herdr_app.py`. Bedingungen, Sperre und Belege sind dieselben wie im alten herdr.
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent

MAX_LEN = 80  # Herdr kappt Titel/Token-Werte ohnehin bei 80 Zeichen

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


def _clean(value) -> str:
    """Control-Chars entfernen, auf MAX_LEN kuerzen."""
    return _CONTROL_RE.sub("", str(value or ""))[:MAX_LEN]


def _binary() -> "str | None":
    """HERDR_BIN_PATH nur als absolute, ausfuehrbare regulaere Datei."""
    path = os.environ.get("HERDR_BIN_PATH", "")
    if not path or not os.path.isabs(path):
        return None
    if not os.path.isfile(path) or not os.access(path, os.X_OK):
        return None
    return path


def _enabled() -> bool:
    """Kill-Switch `herdr.enabled: false` in config.yaml (Default: an)."""
    try:
        if str(_HOOK_DIR) not in sys.path:
            sys.path.insert(0, str(_HOOK_DIR))
        from config_loader import load_config
        section = (load_config() or {}).get("herdr")
        if isinstance(section, dict) and section.get("enabled") is False:
            return False
    except Exception:
        pass
    return True


def _launch(binary: str, args, wait: bool, timeout: float):
    """Popen ohne Shell, detached, alle Streams DEVNULL; fail-open."""
    try:
        proc = subprocess.Popen(
            [binary, *[str(a) for a in args]],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
        if not wait:
            return None
        try:
            return proc.wait(timeout=timeout)
        except Exception:
            try:
                proc.kill()
                proc.wait(timeout=1)
            except Exception:
                pass
            return None
    except Exception:
        return None


# --- Neue Herdr-App (#1114) --------------------------------------------------

APP_LABELS = ("ticket", "phase", "step", "next", "turn", "briefing")  # #1344: briefing
APP_TIMEOUT_S = 1.0


def _app_target() -> "tuple[str, str] | None":
    """(`hc`-Pfad, eigene Terminal-ID), wenn in der neuen App gemeldet wird; sonst None."""
    if str(_HOOK_DIR) not in sys.path:
        sys.path.insert(0, str(_HOOK_DIR))
    import herdr_env
    if herdr_env.umgebung() != "hc":
        return None
    binary = herdr_env.hc_binary()
    # Ohne Socket liefe die App nicht; `hc` koennte sie ungewollt starten
    if binary is None or not herdr_env.hc_socket_da() or not _enabled():
        return None
    return binary, herdr_env.hc_terminal()


def eigene_sitzung() -> "str | None":
    """Kennung der eigenen Sitzung (#1116): Terminal-ID in der neuen App, sonst None.
    Wirft nie."""
    try:
        return (_app_target() or (None, None))[1]
    except Exception:
        return None


def _steuerung() -> "str | None":
    """Binary, das die eigene Umgebung steuert (#1116): `hc` in der neuen App, sonst None."""
    app = _app_target()
    return app[0] if app is not None else None


def _app_modul(binary: str):
    """`herdr_app`, wenn `binary` das `hc` der neuen App ist, sonst None. Haengt nicht an
    der Umgebung: so wechselt ein laufender Beobachter nie mitten im Lauf den Weg."""
    if os.path.basename(str(binary)) != "hc":
        return None
    _hooks_on_path()
    import herdr_app
    return herdr_app


def _app_labels(target: "tuple[str, str]", behalte: tuple = ()) -> None:
    """Alle Labels `openspec.*` ausser `behalte` in einem Aufruf entfernen (#1712: ohne
    Workflow gibt es keinen Stand mehr zu melden)."""
    binary, terminal = target
    args = ["label", terminal] + [f"openspec.{k}=" for k in APP_LABELS if k not in behalte]
    # Synchron: `hc label` kennt keine Sequenznummer, eine abgeloeste aeltere Meldung
    # koennte sonst nach der neueren ankommen und geraeumte Labels wieder setzen
    _launch(binary, args, True, APP_TIMEOUT_S)


def clear() -> None:
    """Titel und alle Tokens raeumen (complete/abandon/phase8/kein Workflow)."""
    try:
        app = _app_target()
        if app is not None:
            _app_labels(app)
    except Exception:
        pass


def report_active() -> None:
    """Labels beim Sitzungsstart raeumen; das Ticket bleibt (#1652, ohne Workflow seit #1712)."""
    try:
        app = _app_target()
        if app is not None:
            _app_labels(app, ("ticket",))
    except Exception:
        pass


def nachfolge_vermerken(nachfolgerin: str) -> None:
    """Eigenes Terminal als uebergeben kennzeichnen (#1652). Wirft nie."""
    try:
        app = _app_target()
        if app is not None:
            _app_modul(app[0]).beschriften(*app, [f"openspec.nachfolge={nachfolgerin}"])
    except Exception:
        pass


# --- Gemeinsame Helfer (Basisordner, Log) -----------------------------------

LOG_MAX_LINES = 200


def _hooks_on_path() -> None:
    if str(_HOOK_DIR) not in sys.path:
        sys.path.insert(0, str(_HOOK_DIR))


def _base_dir(cwd=None) -> Path:
    """Worktree-lokale Basis (Vorbild: footer_gate._state_path).

    Mit `cwd` wird dieselbe Aufloesung fuer dieses Verzeichnis gerechnet, ohne
    den Prozess-cwd zu aendern; fehlt es oder existiert es nicht, gilt der
    Prozess-cwd.
    """
    if isinstance(cwd, str) and cwd.strip() and os.path.isdir(cwd):
        return _base_dir_for(Path(cwd))
    _hooks_on_path()
    from hook_utils import _find_worktree_root, find_project_root
    try:
        wt = _find_worktree_root()
        if wt is not None:
            return wt
    except Exception:
        pass
    return find_project_root()


def _base_dir_for(start: Path) -> Path:
    """`_base_dir` fuer ein gegebenes Verzeichnis (Worktree, sonst Projekt-Root)."""
    _hooks_on_path()
    from hook_utils import find_project_root
    current = start.absolute()
    for parent in [current, *current.parents]:
        marker = parent / ".git"
        if marker.is_file():
            return parent
        if marker.is_dir():
            break
    if os.environ.get("CLAUDE_PROJECT_DIR"):
        return find_project_root()
    for parent in [current, *current.parents]:
        if (parent / ".git").is_dir():
            return parent
    return current


def _log(line: str, log_file: str) -> None:
    """Zeile mit Zeitstempel an `.claude/<log_file>` haengen (rotierend); fail-open."""
    try:
        from hook_utils import atomic_write_text, read_state_text
        path = _base_dir() / ".claude" / log_file
        root = path.parent.parent
        try:
            old = read_state_text(path, root).splitlines()
        except Exception:
            old = []
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
        lines = old[-(LOG_MAX_LINES - 1):] +[f"{stamp} {_CONTROL_RE.sub(' ', line)}"]
        atomic_write_text(path, "\n".join(lines) + "\n", root=root)
    except Exception:
        pass


# --- Geteilte Herdr-Helfer (ehemals Plan-Pane, #476; Rest nach #1383) ----------

PP_LOG_FILE = "herdr_plan_pane.log"
PP_LOCK_STALE_S = 30


def plan_pane_settings() -> dict:
    """`herdr.plan_pane` mit `machines` (#765): nur Strings einer Liste, sonst []. Wirft nie."""
    cfg = {"machines": []}
    try:
        _hooks_on_path()
        from config_loader import load_config
        section = (load_config() or {}).get("herdr")
        pp = section.get("plan_pane") if isinstance(section, dict) else None
        if isinstance(pp, dict):
            machines = pp.get("machines")
            if isinstance(machines, list):
                cfg["machines"] = [m.strip() for m in machines
                                   if isinstance(m, str) and m.strip()]
    except Exception:
        pass
    return cfg


def _pp_log(line: str) -> None:
    _log(line, PP_LOG_FILE)


def _pp_store() -> Path:
    """`.claude/` im Haupt-Repo: alle Worktrees teilen ID-Datei und Lock (#493)."""
    _hooks_on_path()
    from hook_utils import find_project_root
    return find_project_root() / ".claude"


def _pp_flock(path: Path):
    """Exklusive Sperre `<path>.lock` (max ~2 s); None = ohne Sperre weiter (fail-open)."""
    try:
        import fcntl
        fd = os.open(str(path) + ".lock", os.O_CREAT | os.O_RDWR, 0o644)
    except Exception:
        return None  # kein fcntl (Windows) oder Datei nicht anlegbar
    deadline = time.monotonic() + 2.0
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except BlockingIOError:
            if time.monotonic() >= deadline:
                break
            time.sleep(0.01)
        except Exception:
            break
    os.close(fd)
    return None


# --- Frische Sitzung je Auftrags-Issue (#667, #694) --------------------------

HANDOFF_ENV = "OPENSPEC_HANDOFF_PREV_PANE"


MODEL_NAME_RE = r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}"
# #895: herdr-Rechnernamen duerfen Leerzeichen enthalten ("MacBook Pro"); argv-Liste, keine Shell
MACHINE_NAME_RE = r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}"


def _model_arg(model) -> str:
    """`--model <name> ` fuer gueltige Modellnamen (#759), sonst "" (Log bei Verwurf)."""
    import re
    import shlex
    if model is None:
        return ""
    if isinstance(model, str) and re.fullmatch(MODEL_NAME_RE, model):
        return f"--model {shlex.quote(model)} "
    _pp_log(f"handoff: Modellname verworfen ({type(model).__name__}), Start ohne --model")
    return ""


def start_session(prompt: str, cwd, label=None, workspace=False,
                  info: "dict | None" = None, model=None, track=True,
                  handoff=True) -> "tuple[bool, str]":
    """Neue Claude-Sitzung starten; Rueckgabe wie `_start_session`. Wirft nie.

    #867: bei Erfolg und `track` wird das gestartete Issue in den eigenen Auftrag
    aufgenommen (`_record_started`); `handoff --same` uebergibt `track=False`.
    #886: `handoff=False` (Dirigent, Geschwister-Start) setzt keinen Uebergabe-Vermerk
    (`OPENSPEC_HANDOFF_PREV_PANE`), die neue Sitzung schliesst den Starter nicht.
    """
    result = _start_session(prompt, cwd, label, workspace, info, model, handoff)
    if result[0] and track:
        _record_started(cwd, label, prompt)
    return result


def _start_app(app: "tuple[str, str]", prompt: str, cwd, label, info, model,
               handoff: bool) -> "tuple[bool, str]":
    """Start in der neuen Herdr-App (#1116): eigener Bereich, Auftrag im Startbefehl."""
    import shlex
    hc, me = app
    try:
        ensure_plugin_enabled(cwd)
    except Exception as exc:
        _pp_log(f"handoff: Plugin nicht geprueft (Fehler {type(exc).__name__})")
    ticket = (info or {}).get("ticket") or started_issue(prompt, label)  # #1652
    new, reason = _app_modul(hc).starten(
        hc, me, prompt, cwd, _clean(label) or Path(cwd).name, shlex.split(_model_arg(model)),
        f"{HANDOFF_ENV}={me}" if handoff else "", ticket)
    if new is None:
        return _ss_done(False, reason)
    if isinstance(info, dict):
        info["pane"] = new
    return _ss_done(True, f"Sitzung in {new} gestartet (Herdr-App)")


def _start_session(prompt: str, cwd, label=None, workspace=False,
                   info: "dict | None" = None, model=None,
                   handoff=True) -> "tuple[bool, str]":
    """Neue Claude-Sitzung starten, nur noch ueber die neue Herdr-App (#1116, #1385).

    Der alte Startweg (Arbeitsbereich/Tab/Split des alten herdr) ist entfernt (#1385);
    `workspace` bleibt nur als Parameter fuer bestehende Aufrufer. Ohne Herdr-App-Ziel
    klarer Fehlschlag. Rueckgabe (ok, Grund); wirft nie.
    """
    try:
        app = _app_target()
        if app is None:
            return _ss_done(False, "keine Herdr-App")
        return _start_app(app, prompt, cwd, label, info, model, handoff)
    except Exception as exc:
        return _ss_done(False, f"Fehler {type(exc).__name__}")


_LABEL_ISSUE_RE = re.compile(r"^\s*#(\d+)\b")
_INTAKE_ISSUE_RE = re.compile(r"/(?:[\w.-]+:)?00-intake\s+#(\d+)\b")  # #981: auch /<plugin>:


def started_issue(prompt, label) -> "int | None":
    """Issue einer gestarteten Sitzung (#867): Label `#N …` vor `/00-intake #N` im
    Startauftrag; sonst None. Rein, wirft nie."""
    for text, pattern in ((label, _LABEL_ISSUE_RE), (prompt, _INTAKE_ISSUE_RE)):
        m = pattern.search(text) if isinstance(text, str) else None
        if m and int(m.group(1)) > 0:
            return int(m.group(1))
    return None


def same_project(start_cwd, own_root) -> bool:
    """Gehoert `start_cwd` zum Projekt `own_root` (#867)? Repo-Name gleich nach
    `lage_uebersicht.repo_from_path` (Worktree- und Mac-Pfad). Rein, wirft nie."""
    try:
        if not isinstance(start_cwd, (str, Path)) or not isinstance(own_root, (str, Path)):
            return False
        _hooks_on_path()
        from lage_uebersicht import repo_from_path
        theirs, own = repo_from_path(start_cwd), repo_from_path(own_root)
        return bool(own) and theirs == own
    except Exception:
        return False


def _record_started(cwd, label, prompt) -> None:
    """Gestartetes Issue des eigenen Projekts als offen in den eigenen Auftrag (#867).

    Nur mit Issue (`started_issue`) und eigenem Projekt (`same_project`); Kill-Switch
    `auftrag.enabled: false` -> nichts. Unter Sperre neu lesen, nur fehlende Nummer
    anhaengen. Wirft nie.
    """
    try:
        _hooks_on_path()
        import hook_utils
        n = started_issue(prompt, label)
        if n is None or not hook_utils.auftrag_settings()["enabled"]:
            return
        root = hook_utils.find_project_root()
        if not same_project(cwd, root):
            return
        path = hook_utils.auftrag_path(root, hook_utils.auftrag_owner_key())
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        fd = _pp_flock(path)
        try:
            if not hook_utils.auftrag_add_open_issue(root, n):
                return
        finally:
            if fd is not None:
                os.close(fd)
        _pp_log(f"start: #{n} in den Auftrag aufgenommen")
    except Exception as exc:
        try:
            _pp_log(f"start: Auftrag nicht ergaenzt (Fehler {type(exc).__name__})")
        except Exception:
            pass


def _ss_done(ok: bool, reason: str) -> "tuple[bool, str]":
    _pp_log(f"handoff: {'OK' if ok else 'ABBRUCH'}: {reason}")
    return ok, reason


# --- Plugin im Zielordner der Uebergabe einschalten (#728) ------------------

PLUGIN_NAME = "agent-os-openspec"


def _read_json_object(path: Path):
    """JSON-Objekt aus `path`; None wenn fehlend, kaputt oder kein Objekt."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def _plugin_key() -> "str | None":
    """Schluessel `agent-os-openspec@<marketplace>` aus der User-Registry; None = nichts tun.

    Bevorzugt der Eintrag, dessen `installPath` der Plugin-Wurzel dieser Datei entspricht;
    sonst der einzige vorhandene Schluessel; mehrdeutig, fehlend oder Kopier-Modus -> None.
    """
    registry = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
    data = _read_json_object(registry)
    plugins = data.get("plugins") if data else None
    if not isinstance(plugins, dict):
        return None
    keys = [k for k in plugins if isinstance(k, str) and k.startswith(PLUGIN_NAME + "@")]
    root = Path(__file__).resolve().parents[2]
    matches = []
    for key in keys:
        entries = plugins.get(key)
        for entry in entries if isinstance(entries, list) else []:
            install = entry.get("installPath") if isinstance(entry, dict) else None
            try:
                if install and Path(os.path.expanduser(install)).resolve() == root:
                    matches.append(key)
                    break
            except Exception:
                continue
    if len(matches) == 1:
        return matches[0]
    if not matches and len(keys) == 1:
        return keys[0]
    return None


def _plugin_decided(key: str, local: Path, target: Path) -> bool:
    """True, wenn `key` in User-, Projekt- oder lokaler Einstellung unter enabledPlugins steht."""
    for path in (Path.home() / ".claude" / "settings.json",
                 target / ".claude" / "settings.json", local):
        data = _read_json_object(path)
        plugins = data.get("enabledPlugins") if data else None
        if isinstance(plugins, dict) and key in plugins:
            return True
    return False


def _plugin_enable_reason(cwd) -> str:
    """Kern von `ensure_plugin_enabled`; darf werfen."""
    key = _plugin_key()
    if key is None:
        return "kein eindeutiger Registry-Eintrag, nichts geaendert"
    target = Path(os.path.expanduser(str(cwd))).absolute()
    if not target.is_dir():
        return f"Zielordner fehlt, nichts geaendert ({key})"
    local = target / ".claude" / "settings.local.json"
    if _plugin_decided(key, local, target):
        return f"im Zielordner schon entschieden ({key})"
    data = {}
    if local.exists():
        data = _read_json_object(local)
        if data is None:
            return f"settings.local.json kein gueltiges JSON-Objekt, nicht ueberschrieben ({key})"
    plugins = data.get("enabledPlugins")
    if not isinstance(plugins, dict):
        plugins = {}
    plugins[key] = True
    data["enabledPlugins"] = plugins
    _hooks_on_path()
    from hook_utils import atomic_write_text
    atomic_write_text(local, json.dumps(data, indent=2) + "\n", root=target, keep_perms=True)
    return f"im Zielordner eingeschaltet ({key})"


def ensure_plugin_enabled(cwd) -> str:
    """Plugin im Zielordner `cwd` einschalten, wenn nirgends entschieden (#728). Wirft nie.

    Schreibt nur `<cwd>/.claude/settings.local.json` (Merge) und eine Log-Zeile; liefert den Grund.
    """
    try:
        reason = _plugin_enable_reason(cwd)
    except Exception as exc:
        reason = f"nicht eingeschaltet (Fehler {type(exc).__name__})"
    try:
        _pp_log(f"handoff: Plugin {reason}")
    except Exception:
        pass
    return reason


# --- Nachfolgerin raeumt den Tab der Vorgaengerin auf (#694) ----------------

HC_WAIT_MS = 30 * 60 * 1000  # Obergrenze EINES `agent wait` auf idle/done
HC_TOTAL_MS = 12 * 60 * 60 * 1000  # Gesamtfrist der Beobachtung (#706)
HC_RETRY_S = 10.0  # Pause zwischen zwei Beobachtungsrunden (#706)
HC_GRACE_S = 5.0  # Nachpruefung (Footer-Gate kann den Turn wieder aufnehmen)
HC_REST = ("idle", "done", "ended")  # ruht; "ended": Pane ohne Claude (#706)
HC_MARKS = ("⏳", "✅", "❗", "‼")  # Endzustandsmarken; die letzte im Text gewinnt


def start_predecessor_cleanup() -> bool:
    """SessionStart (#694): Runner `handoff-cleanup <prev>` detached starten; True = gestartet.

    Nur mit `OPENSPEC_HANDOFF_PREV_PANE` ungleich dem eigenen Pane und aktiver Bridge.
    Wartet nicht, schreibt nichts auf stdout/stderr, wirft nie.
    """
    try:
        prev = os.environ.get(HANDOFF_ENV, "").strip()
        pane = eigene_sitzung()
        if not prev or pane is None or prev == pane:
            return False
        base = str(_base_dir())
        subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "handoff-cleanup", prev],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True, close_fds=True, cwd=base)
        return True
    except BaseException:
        return False


def _hc_parse(argv) -> "tuple | None":
    """`<prev> [--timeout-ms N] [--grace S] [--retry S]` ohne Ausgabe; None = ungueltig."""
    args = [str(a) for a in argv]
    if not args or args[0].startswith("-") or not args[0].strip():
        return None
    prev, timeout_ms, grace, retry = args[0].strip(), HC_TOTAL_MS, HC_GRACE_S, HC_RETRY_S
    rest = args[1:]
    while rest:
        if len(rest) < 2:
            return None
        flag, value = rest[0], rest[1]
        try:
            if flag == "--timeout-ms":
                timeout_ms = max(1, int(value))
            elif flag == "--grace":
                grace = max(0.0, float(value))
            elif flag == "--retry":
                retry = max(0.0, float(value))
            else:
                return None
        except ValueError:
            return None
        rest = rest[2:]
    return prev, timeout_ms, grace, retry


def _hc_lock(prev: str) -> Path:
    """Sperre je Vorgaenger-Pane: `.claude/herdr_handoff_cleanup_<pane>.lock`."""
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", prev)[:80] or "_"
    return _pp_store() / f"herdr_handoff_cleanup_{safe}.lock"


def _hc_pid_alive(path: Path) -> bool:
    try:
        pid = int(path.read_text().strip())
        if pid <= 0:
            return False
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except Exception:
        return False


def _hc_take_lock(path: Path) -> bool:
    """Sperre per O_EXCL mit PID; gehalten, solange der Halter
    lebt oder die Datei juenger als PP_LOCK_STALE_S ist (der Runner beobachtet bis 12 h)."""
    for _ in range(2):
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if (_hc_pid_alive(path)
                        or time.time() - path.stat().st_mtime < PP_LOCK_STALE_S):
                    return False
                path.unlink()
            except FileNotFoundError:
                pass
    return False


def _hc_state(binary: str, pane: str) -> str:
    """Zustand per `herdr_app.zustand` (#706, #1116), wirft nie: "gone", "unreadable",
    "ended" (Terminal ohne Claude), sonst idle, done, working, blocked, unknown. Ohne `hc`
    (#1386: das alte herdr gibt es nicht mehr) "unreadable"."""
    app = _app_modul(binary)
    if app is None:
        return "unreadable"
    return app.zustand(binary, pane)


def _hc_wait(binary: str, prev: str, left_ms: int, grace: float) -> bool:
    """Warten auf idle/done per `herdr_app.ruht_abwarten` (hoechstens HC_WAIT_MS); bei
    Erfolg `grace` Sekunden Abstand zur Nachpruefung. False = Frist, blocked, kein Claude,
    Fehler oder kein `hc` (#706, #1386)."""
    wait_ms = min(left_ms, HC_WAIT_MS)
    app = _app_modul(binary)
    if app is None:
        return False
    return app.ruht_abwarten(binary, prev, wait_ms, grace)


def _hc_me_gone(binary: str, me: "str | None", states=("gone",)) -> bool:
    """Existiert die Nachfolgerin `me` nicht mehr (#756)? Dann Log-Zeile und True."""
    if not me or _hc_state(binary, me) not in states:
        return False
    _pp_log(f"handoff-cleanup: Nachfolgerin {me} existiert nicht mehr, nichts geschlossen")
    return True


def _hc_watch(binary: str, prev: str, me: "str | None", timeout_ms: int, grace: float,
              retry: float) -> bool:
    """Vorgaengerin beobachten, bis sie ruht und uebergeben hat (#706); True = schliessen.

    Nach einem Fehlversuch naechste Runde in `retry` Sekunden. False erst, wenn sie oder die
    Nachfolgerin `me` (None beim Fernstart) weg ist oder die Frist ablaeuft. Schliessen nur
    nach erfolgreichem `agent wait` mit Nachpruefung; bei beendetem Claude (dort scheitert
    `agent wait` immer) nach zwei Runden "ended". Log nur beim Wechsel des Grundes."""
    deadline = time.monotonic() + timeout_ms / 1000.0
    left_ms, seen, state = timeout_ms, "noch nicht geprüft", ""
    while left_ms > 0:
        settled, was_ended = _hc_wait(binary, prev, left_ms, grace), state == "ended"
        state = _hc_state(binary, prev)
        if state == "gone":
            _pp_log(f"handoff-cleanup: {prev} existiert nicht mehr, nichts geschlossen")
            return False
        why = f"Zustand {state!r}"
        if state in HC_REST and (settled or (was_ended and state == "ended")):
            why = _hc_open_reason(binary, prev)
            if not why:  # #756: unmittelbar vor dem Schliessen zaehlt auch unlesbar als weg
                return not _hc_me_gone(binary, me, ("gone", "unreadable"))
        if _hc_me_gone(binary, me):
            return False
        if why != seen:
            _pp_log(f"handoff-cleanup: {prev} {why}, beobachte weiter")
            seen = why
        pause = min(0.5, retry) if state == "working" else retry
        time.sleep(max(0.0, min(max(0.05, pause), deadline - time.monotonic())))
        left_ms = int((deadline - time.monotonic()) * 1000)
    _pp_log(f"handoff-cleanup: {prev} Frist um, zuletzt {seen}, nichts geschlossen")
    return False


def last_end_mark(text) -> "str | None":
    """Zuletzt vorkommende Endzustandsmarke (⏳ ✅ ❗ ‼) im Text oder None. Pure."""
    text = str(text or "")
    pos, mark = max((text.rfind(m), m) for m in HC_MARKS)
    return mark if pos >= 0 else None


def _hc_open_reason(binary: str, prev: str) -> str:
    """Leer, wenn die Uebergabe feststeht, sonst der Grund (#706): mit Beleg
    (`_hc_marker_for`) bei jeder letzten Marke, ohne Beleg nur bei ⏳."""
    if _hc_marker_for(prev):
        return ""
    app = _app_modul(binary)
    text = app.bildschirm(binary, prev) if app is not None else None
    if text is None:
        return "Bildschirm nicht lesbar"
    mark = last_end_mark(text)
    return "" if mark == "⏳" else f"letzte Marke {mark!r} ohne Beleg"


def _hc_marker_for(prev: str) -> bool:
    """Belegt ein Uebergabe-Vermerk die Pane `prev`? (#716) Startumgebung der Nachfolgerin
    (#706, setzt nur eine Uebergabe) und Auftraege (`handoff.pane`); Workflow-States
    liest es nicht mehr (#1712, Teil 4g). Wirft nie."""
    if prev and os.environ.get(HANDOFF_ENV, "").strip() == prev:
        return True
    try:
        _hooks_on_path()
        import hook_utils
        claude = Path(hook_utils.find_project_root()) / ".claude"
        for path in [claude / "auftrag.json"] + sorted((claude / "auftrag").glob("*.json")):
            data = None if path.is_symlink() else _read_json_object(path)
            mark = (data or {}).get("handoff")
            if isinstance(mark, dict) and mark.get("pane") == prev:
                return True
    except Exception:
        return False
    return False


def _hc_close(binary: str, prev: str, me: "str | None") -> bool:
    """Neue App (#1116): nur das Terminal der Vorgaengerin per `hc kill` beenden, nie das
    eigene; bei Erfolg (True) ihre Auftragsdatei mit Uebergabe-Vermerk weg. Ohne `hc` (#1386)
    nichts schliessen, nur eine Log-Zeile."""
    app = _app_modul(binary)
    if app is None:
        _pp_log(f"handoff-cleanup: kein hc, {prev} nicht geschlossen")
        return False
    ok = prev != me and bool(app.beenden(binary, prev))
    _pp_log(f"handoff-cleanup: hc kill {prev} {'OK' if ok else 'fehlgeschlagen'}")
    if ok:
        _app_drop_auftrag(prev)
    return ok


def _offenes_uebernehmen(binary: str, prev: str, me: str) -> None:
    """„Für dich“ (#1781): Offenes der beendeten Vorgaengerin zieht in die eigene Liste. Fail-open."""
    try:
        _hooks_on_path()
        import fuer_dich
        import herdr_needs_you
        fuer_dich.uebernehmen(prev, me, herdr_needs_you.terminal_name(binary, me))
    except Exception as exc:
        _pp_log(f"handoff-cleanup: Offenes von {prev} nicht uebernommen (Fehler {type(exc).__name__})")


def _app_drop_auftrag(prev: str) -> None:
    """Neue App (#1116): Auftragsdateien im Haupt-Repo mit gueltigem Uebergabe-Vermerk auf
    genau das Terminal `prev` loeschen; die eigene nie, keine Verweise. Fail-open."""
    try:
        _hooks_on_path()
        import hook_utils
        own = hook_utils.auftrag_owner_key()
        for path in sorted(hook_utils.auftrag_path(None, "x").parent.glob("*.json")):
            data = None if path.stem == own or path.is_symlink() else _read_json_object(path)
            mark = hook_utils._normalize_handoff((data or {}).get("handoff"))
            if mark is not None and mark.get("pane") == prev:
                path.unlink(missing_ok=True)
                _pp_log(f"handoff-cleanup: Auftragsdatei {path.name} entfernt")
    except Exception as exc:
        _pp_log(f"handoff-cleanup: Auftragsdatei nicht entfernt (Fehler {type(exc).__name__})")


def run_handoff_cleanup(argv) -> int:
    """CLI `handoff-cleanup`, Argumente siehe `_hc_parse` (#694, #706); immer 0, stumm."""
    lock = None
    try:
        parsed = _hc_parse(argv)
        if parsed is None:
            _pp_log("handoff-cleanup: ABBRUCH: ungueltige Argumente")
            return 0
        prev, timeout_ms, grace, retry = parsed
        me, binary = eigene_sitzung(), _steuerung()
        if me is None or binary is None or prev == me:
            _pp_log("handoff-cleanup: ABBRUCH: kein Herdr oder Vorgaengerin = eigenes Pane")
            return 0
        path = _hc_lock(prev)
        if not _hc_take_lock(path):
            _pp_log(f"handoff-cleanup: {prev} läuft bereits")
            return 0
        lock = path
        if _hc_watch(binary, prev, me, timeout_ms, grace, retry):
            weg = _hc_close(binary, prev, me)
        else:  # schloss sie sich selbst, uebernimmt nur eine Nachfolgerin, die es noch gibt
            weg = (_hc_state(binary, prev) == "gone"
                   and _hc_state(binary, me) not in ("gone", "unreadable"))
        if weg:
            _offenes_uebernehmen(binary, prev, me)
    except BaseException as exc:
        _pp_log(f"handoff-cleanup: ABBRUCH: Fehler {type(exc).__name__}")
    finally:
        if lock is not None:
            try:
                lock.unlink()
            except Exception:
                pass
    return 0


def _hc_bin_env() -> "str | None":
    """`OPENSPEC_HC_BIN` (#1382) nur als absolute, ausfuehrbare Datei namens `hc`."""
    path = os.environ.get("OPENSPEC_HC_BIN", "").strip()
    if (not path or not os.path.isabs(path) or os.path.basename(path) != "hc"
            or not os.path.isfile(path) or not os.access(path, os.X_OK)):
        return None
    return path


def close_predecessor(prev: str, timeout_ms: int, grace: float,
                      retry: float, fertig: bool = False) -> "tuple[bool, str]":
    """`workflow.py handoff --close-prev` (#706): (weg?, Grund) im Vordergrund, wirft nie.

    Laeuft auch ohne eigenes Pane (Aufruf per ssh). Die Sperre des Hintergrund-Laeufers
    bleibt unbeachtet: er haelt sie stundenlang, doppeltes Schliessen ist harmlos.
    `fertig=True` (#882, Dirigent: Issue geschlossen) entbindet nur von der Beleg-Pruefung;
    eigene Pane, nur ruhende Panes schliessen und "schon weg = Erfolg" gelten unveraendert.
    #1116: in der neuen App mit `hc` und der eigenen Terminal-ID. #1382: per ssh ohne eigene
    App-Sitzung mit `OPENSPEC_HC_BIN` (dann keine eigene Sitzung)."""
    try:
        hc = _hc_bin_env()
        binary, me = _app_target() or ((hc, None) if hc else (None, None))
        if binary is None:
            return False, "keine Herdr-App auf diesem Rechner (hc, OPENSPEC_HC_BIN)"
        if prev == me:
            return False, f"{prev} ist die eigene Pane"
        deadline = time.monotonic() + timeout_ms / 1000.0
        state = _hc_state(binary, prev)
        # schon weg zaehlt ohne Beleg: das Aufraeumen loescht den Auftrag mit dem Vermerk
        beleg = not fertig and _hc_marker_for(prev)  # vor dem Schliessen, es loescht den Vermerk
        if state != "gone" and not fertig and not beleg:
            return False, f"kein Beleg, dass {prev} übergeben hat"
        while state != "gone":
            if state in HC_REST:
                time.sleep(grace)
                if _hc_state(binary, prev) in HC_REST:
                    _hc_close(binary, prev, me)
                    if _hc_state(binary, prev) == "gone":
                        break
            left = deadline - time.monotonic()
            if left <= 0:
                return False, f"{prev} nicht geschlossen, Frist um, Zustand {state}"
            time.sleep(min(max(0.05, retry), left))
            state = _hc_state(binary, prev)
        if me and beleg:  # nur die Nachfolgerin; wer bloss aufraeumt (auch `fertig`), ist keine
            _offenes_uebernehmen(binary, prev, me)
        return True, f"{prev} ist weg"
    except Exception as exc:
        return False, f"Fehler {type(exc).__name__}"


# Gueltige Pane-Kennung (genutzt von `handoff --close-prev`, #706)
PANE_ID_RE = r"[A-Za-z0-9][A-Za-z0-9:._-]{0,63}"


if __name__ == "__main__":
    # Nur `handoff-cleanup` (#694); jeder andere
    # Modus (auch entfernte wie `plan-pane`/`plan-pane-close`, #1383) endet still
    # mit Exit 0 (#663)
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "handoff-cleanup":
            run_handoff_cleanup(sys.argv[2:])
    except BaseException:
        pass
    sys.exit(0)
