#!/usr/bin/env python3
"""Herdr-Bridge: meldet den Workflow-Stand an die Herdr-Sidebar (Issue #466).

Kein Hook (nur `plan-pane-close` steht in hooks.json) — ein Utility, das workflow.py, phase_listener.py
und session_banner.py an ihren Schreibstellen aufrufen. Rein anzeigend: die
Bridge schreibt keinen State und uebernimmt nicht die State-Autoritaet der
offiziellen Herdr-Claude-Integration.

Aktiv nur, wenn ALLE Bedingungen gelten (sonst No-op ohne Seiteneffekt):
- `HERDR_ENV == "1"` und `HERDR_PANE_ID` nicht leer
- `HERDR_BIN_PATH` ist ein absoluter Pfad auf eine ausfuehrbare regulaere Datei
- `config.yaml` -> `herdr.enabled` ist nicht `false` (Opt-out, Default an)

Fail-open ist die tragende Anforderung: jede oeffentliche Funktion faengt alle
Ausnahmen, schreibt nie auf stdout/stderr und aendert keinen Exit-Code. Der
Herdr-Prozess laeuft detached (eigene Session, alle Streams DEVNULL), damit ein
haengendes Binary keinen Hook ausbremst.

Das Auto-/clear (#467) ist mit #663 entfernt: kein Code-Pfad tippt mehr in
einen Herdr-Pane. `herdr.auto_clear` und `OPENSPEC_HERDR_AUTO_CLEAR` werden
nicht mehr gelesen; alte CLI-Aufrufe (`signal ...`, `auto-clear ...`) enden
still mit Exit 0.

Plan-Pane (#476, Opt-out `herdr.plan_pane.enabled: false`): `workflow.py start`
ruft `open_plan_pane`, das den Runner `herdr_bridge.py plan-pane ...` detached
startet. Der Runner splittet den Claude-Pane nach rechts (`pane split`), benennt
den neuen Pane `Workflow` und tippt `workflow.py plan --watch` hinein. Lock
`.claude/herdr_plan_pane.lock`, gemerkte ID `.claude/herdr_plan_pane.json`,
Log `.claude/herdr_plan_pane.log`; immer Exit 0.

#478: session_banner ruft `open_plan_pane_for_active` (Pane nur bei aktivem
Workflow).

#496 Lebenszyklus: Besitz steht als Token am Pane (`owner`, `workflow`,
`version`), nicht mehr in der ID-Datei (die nur noch das cwd fuer
`plan --watch --target` cached). Der Runner raeumt vor dem Oeffnen im EIGENEN
Workspace auf (`pane list --workspace $HERDR_WORKSPACE_ID`, `_pp_sweep`) und
fasst nie ein Pane an, dessen Owner ein anderes lebendes Claude-Pane ist. Der
SessionEnd-Hook `herdr_bridge.py plan-pane-close` schliesst das eigene Pane.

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

#766: Startet `handoff --start` die Folgesitzung per `--machine` auf einem anderen
Rechner, startet die Vorgaengerin `handoff-cleanup-self --machine <m> --successor <neu>`
auf ihrem eigenen Rechner: unter denselben Bedingungen (#706) und nach
bestaetigter Nachfolgerin (`--machine <m> pane get <neu>`) schliesst er den eigenen
Arbeitsbereich (sonst Tab, sonst eigene Panes einzeln), nie fremde Panes.

#1114: In der neuen Herdr-App (`herdr_env.umgebung() == "hc"`) melden `report_workflow`,
`report_active` und `clear` denselben Stand als Labels `openspec.*` am eigenen Terminal
(`hc label`, `_app_*`). Plan-Panes und Fernstart gibt es nur im alten herdr.

#1116: Dort laufen auch Start und Uebergabe (`start_session`, `handoff-cleanup`,
`close_predecessor`): Kennung ist die Terminal-ID (`eigene_sitzung`), gesteuert wird ueber
`herdr_app.py`. Bedingungen, Sperre und Belege sind dieselben wie im alten herdr.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

_HOOK_DIR = Path(__file__).resolve().parent

SOURCE = "user:openspec"
AGENT = "claude"
TOKEN_NAMES = ("workflow", "issue", "phase", "step", "next", "state", "spur", "wartet",
               "wartet_bis")
# Endzustand (#550) als Seitenleisten-Token: dieselbe Quelle wie Chat und Plan.
STATE_TOKENS = {"done": "erledigt", "waiting": "läuft", "you": "du"}
MAX_LEN = 80  # Herdr kappt Titel/Token-Werte ohnehin bei 80 Zeichen

# Kurzlabels der Sidebar. phase0_idle, phase8_complete und Unbekanntes fehlen
# bewusst: dort gibt es keinen laufenden Stand anzuzeigen -> Clear.
STEP_LABELS = {
    "phase1_context": "CONTEXT",
    "phase2_analyse": "ANALYSE",
    "phase3_spec": "SPEC",
    "phase4_approved": "APPROVED",
    "phase5_tdd_red": "TDD-RED",
    "phase6_implement": "IMPLEMENT",
    "phase6b_adversary": "ADVERSARY",
    "phase7_validate": "VALIDATE",
}

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_last_seq = 0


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


def _pane() -> "str | None":
    """Pane-ID, wenn die Bridge aktiv ist; sonst None."""
    if os.environ.get("HERDR_ENV") != "1":
        return None
    pane = os.environ.get("HERDR_PANE_ID", "").strip()
    if not pane or _binary() is None or not _enabled():
        return None
    return pane


def _next_seq() -> int:
    """Millisekunden-Zeitstempel, im Prozess streng monoton (Herdr verwirft aeltere Reports)."""
    global _last_seq
    _last_seq = max(int(time.time() * 1000), _last_seq + 1)
    return _last_seq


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


def run_herdr(args, wait: bool = False, timeout: float = 2.0):
    """Startet `[HERDR_BIN_PATH, *args]` ohne Shell, detached; fail-open.

    wait=False kehrt sofort zurueck (None). wait=True wartet hoechstens
    `timeout` Sekunden, danach Kill; Rueckgabe ist der Exit-Code oder None.
    """
    try:
        if _pane() is None:
            return None
        return _launch(_binary(), args, wait, timeout)
    except Exception:
        return None


def _spur_token(workflow) -> str:
    """Spur (#591) aus dem Auftrag, nur lesend; "" ohne Spur oder bei Fehlern."""
    try:
        auftrag = workflow.read_auftrag()
        return _clean((auftrag or {}).get("spur") or "")
    except Exception:
        return ""


_HASH_NUM_RE = re.compile(r"#(\d+)(?!\d)")
SCOPE_TIMEOUT_S = 3.0


def parse_session_scope(payload, workspace: str) -> dict:
    """Sitzungs-Epic und belegte Issues aus `herdr workspace list` (#610). Pure, wirft nie.

    `epic`: erste `#N` im Label des eigenen Workspaces (`workspace_id == workspace`),
    sonst None. `busy`: alle `#N` im Token `wf` der ANDEREN Workspaces (dort
    bearbeitet gerade eine andere Sitzung), aufsteigend.
    """
    out = {"workspace": workspace, "epic": None, "busy": []}
    try:
        spaces = payload["result"]["workspaces"]
        if not isinstance(spaces, list):
            return out
        busy = set()
        for space in spaces:
            if not isinstance(space, dict):
                continue
            if space.get("workspace_id") == workspace:
                match = _HASH_NUM_RE.search(str(space.get("label") or ""))
                out["epic"] = int(match.group(1)) if match else None
                continue
            tokens = space.get("tokens")
            wf = tokens.get("wf") if isinstance(tokens, dict) else None
            if isinstance(wf, str):
                busy.update(int(n) for n in _HASH_NUM_RE.findall(wf))
        out["busy"] = sorted(n for n in busy if n > 0)
    except Exception:
        pass
    return out


def session_scope(timeout: float = SCOPE_TIMEOUT_S) -> "dict | None":
    """`parse_session_scope` fuer den eigenen Workspace per `herdr workspace list` (#610).

    Nur in einer aktiven herdr-Sitzung (`_pane`, `HERDR_WORKSPACE_ID`); sonst und bei
    jedem Fehler None. Wirft nie, schreibt nichts.
    """
    try:
        workspace = os.environ.get("HERDR_WORKSPACE_ID", "").strip()
        if not workspace or _pane() is None:
            return None
        res = _pp_quick(_binary(), ["workspace", "list"], timeout)
        if res is None or res[0] != 0:
            return None
        return parse_session_scope(json.loads(res[1]), workspace)
    except Exception:
        return None


def _wartet(data: dict) -> str:
    """Gueltiger Wartevermerk (#1011, Regel in `workflow.waiting_note`)."""
    if str(_HOOK_DIR) not in sys.path:
        sys.path.insert(0, str(_HOOK_DIR))
    import workflow  # Lazy: workflow.py importiert diese Datei (zirkulaer vermeiden)
    return workflow.waiting_note(data)


def _wartet_bis(data: dict) -> str:
    """ISO-Frist aus `waiting_until` (#902); leer ohne gueltige Frist oder anderem Wartegrund."""
    frist = data.get("waiting_until")
    if not isinstance(frist, dict) or not _wartet(data):  # #1011: veralteter Vermerk
        return ""
    if frist.get("fuer") != data.get("waiting_on"):
        return ""
    try:
        bis = datetime.fromisoformat(str(frist.get("bis") or ""))
    except ValueError:
        return ""
    return _clean(bis.isoformat()) if bis.tzinfo is not None else ""


def build_report(data) -> "dict | None":
    """Titel + Tokens fuer den Workflow-Stand; None = Clear statt Report."""
    if not isinstance(data, dict):
        return None
    phase = data.get("current_phase")
    step = STEP_LABELS.get(phase) if isinstance(phase, str) else None
    if str(_HOOK_DIR) not in sys.path:
        sys.path.insert(0, str(_HOOK_DIR))
    import workflow  # Lazy: workflow.py importiert diese Datei (zirkulaer vermeiden)

    if step is None and phase == "phase8_complete" and workflow._ship_pending(data):
        step = "SHIP"  # #612: Code fertig, Auslieferung laeuft noch -> kein Clear
    if step is None and phase != "phase8_complete":
        return None
    # #555: dieselben Auftrags-Argumente wie `endstate` und Plan; #1072: in Phase 8
    # ohne offene Auslieferung auch Deploy-Modus und `deploy.autonomous`
    kw = workflow.end_state_kwargs(data) if step is None else workflow.queue_end_args(data)
    es = workflow.end_state(data, **kw)
    if step is None and _deploy_fixing(workflow, data, kw, es):
        step = "DEPLOY"  # #1072: Claude behebt bzw. wiederholt das Deploy selbst
    if step is None:
        return None

    name = str(data.get("name") or "")
    issue = workflow.workflow_issue_number(data) or ""  # #513: State-Feld vor Name
    phase_nr = f"{workflow.PHASE_NUMBERS[phase]}/{workflow.TOTAL_PHASES}"
    fixing = es["kind"] == "waiting" and bool(es["cmd"])  # #1072: Befehl fuer den Dirigenten
    head = f"#{issue}" if issue else name
    return {
        "title": _clean(f"{head} {phase_nr} {step}"),
        "tokens": {
            "workflow": _clean(name),
            "issue": _clean(issue),
            "phase": _clean(phase_nr),
            "step": _clean(step),
            "next": _clean(es["cmd"] if fixing else _next_token(workflow, data)),
            "state": STATE_TOKENS.get(es["kind"], "du"),
            # #591: nur Anzeige, die Hoheit ueber die Spur liegt beim Framework
            "spur": _spur_token(workflow),
            # #913: echtes Warten (CI, Hintergrund, frische Sitzung), leer ohne `waiting_on`
            "wartet": "" if fixing else _clean(_wartet(data)),  # #1011, #1072
            "wartet_bis": "" if fixing else _wartet_bis(data),  # #902: geplante Wartefrist
        },
        "briefing": _briefing_pfad(workflow, data),  # #1344: nur fuer die neue App, kein Token
    }


def _briefing_pfad(workflow, data: dict) -> str:
    """#1344: absoluter Pfad des Briefings, solange die Anforderungs-Freigabe aussteht; sonst leer."""
    entry = data.get("po_briefing")
    if data.get("current_phase") != "phase3_spec" or not isinstance(entry, dict) or not entry.get("file"):
        return ""
    try:
        pfad = str(workflow._worktree_first_path(str(entry["file"])).resolve())
    except Exception:
        return ""
    return "" if _CONTROL_RE.search(pfad) else pfad  # ungekuerzt: ein Pfad ist nur ganz brauchbar


def _next_token(workflow, data: dict) -> str:
    """Token `next` aus dem naechsten Schritt (#470, #781, #794)."""
    nxt = workflow.expected_footer_command(data) or ""
    if nxt and not nxt.startswith("/"):
        # Freitext-Schritt: "Auto-..." fuehrt Claude selbst aus (#470),
        # sonst ist es die Freigabe-Phrase des PO.
        nxt = "auto" if nxt.startswith("Auto-") else "approved"
        if data.get("workflow_type") == "direct":
            nxt = ""  # #781 F002: Direkt-Weg, Claude arbeitet, keine PO-Freigabe
        if nxt == "approved" and workflow.next_step(data) == workflow.ESCALATION_STEP:
            nxt = ""  # #794/#1081: Leitstand/PO nach drittem BROKEN, kein Freigabe-Wort
        if nxt == "approved" and data.get("spec_leitstand"):
            nxt = ""  # #1368: der Leitstand gibt die Spec frei, nicht der PO
    return nxt


def _deploy_fixing(workflow, data: dict, kw: dict, es: dict) -> bool:
    """#1072: Stand `DEPLOY` in Phase 8 — Auto-Modus, `deploy.autonomous`, Deploy
    konfiguriert, `deploy_status` failed/running und Endzustand ⏳."""
    return (kw.get("auto_mode") is True and kw.get("autonomous") is True
            and workflow._plan_deploy_mode(kw.get("deploy")) == "configured"
            and data.get("deploy_status") in ("failed", "running")
            and es["kind"] == "waiting")


def _base_args(pane: str) -> list:
    return ["pane", "report-metadata", pane, "--source", SOURCE,
            "--agent", AGENT, "--seq", str(_next_seq())]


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
    """Kennung der eigenen Sitzung (#1116): Pane im alten herdr, Terminal-ID in der neuen
    App, sonst None. Wirft nie."""
    try:
        pane = _pane()
        return pane if pane is not None else (_app_target() or (None, None))[1]
    except Exception:
        return None


def _steuerung() -> "str | None":
    """Binary, das die eigene Umgebung steuert (#1116): `hc` in der neuen App, sonst herdr."""
    app = _app_target()
    return app[0] if app is not None else _binary()


def _app_modul(binary: str):
    """`herdr_app`, wenn `binary` das `hc` der neuen App ist, sonst None. Haengt nicht an
    der Umgebung: so wechselt ein laufender Beobachter nie mitten im Lauf den Weg."""
    if os.path.basename(str(binary)) != "hc":
        return None
    _hooks_on_path()
    import herdr_app
    return herdr_app


def _app_turn(tokens: dict) -> str:
    """Wer ist am Zug: wartet | claude | du. Der Endzustand entscheidet zuerst: ein
    Vermerk zaehlt nicht, wenn z. B. die Auslieferung gescheitert und der PO dran ist."""
    if tokens["state"] != STATE_TOKENS["waiting"]:
        return "du"
    return "wartet" if tokens["wartet"] else "claude"


def _app_labels(target: "tuple[str, str]", report: "dict | None") -> None:
    """Alle Labels in einem Aufruf setzen; leerer Wert (report None) entfernt sie."""
    werte = {}
    if report is not None:
        tokens = report["tokens"]
        werte = {"ticket": tokens["issue"], "phase": tokens["phase"], "step": tokens["step"],
                 "next": tokens["next"], "turn": _app_turn(tokens), "briefing": report.get("briefing", "")}
    binary, terminal = target
    args = ["label", terminal] + [f"openspec.{k}={werte.get(k, '')}" for k in APP_LABELS]
    # Synchron: `hc label` kennt keine Sequenznummer, eine abgeloeste aeltere Meldung
    # koennte sonst nach der neueren ankommen und geraeumte Labels wieder setzen
    _launch(binary, args, True, APP_TIMEOUT_S)


def clear() -> None:
    """Titel und alle Tokens raeumen (complete/abandon/phase8/kein Workflow)."""
    try:
        app = _app_target()
        if app is not None:
            _app_labels(app, None)
            return
        pane = _pane()
        if pane is None:
            return
        args = _base_args(pane) + ["--clear-title"]
        for token in TOKEN_NAMES:
            args += ["--clear-token", token]
        _launch(_binary(), args, False, 0)
    except Exception:
        pass


def report_workflow(data) -> None:
    """Stand des Workflows melden; ohne anzeigbaren Stand -> Clear."""
    try:
        app = _app_target()
        if app is not None:
            _app_labels(app, build_report(data))
            return
        pane = _pane()
        if pane is None:
            return
        report = build_report(data)
        if report is None:
            clear()  # prueft das Gate erneut; nur im seltenen Clear-Fall
            return
        args = _base_args(pane) + ["--title", report["title"]]
        for token in TOKEN_NAMES:
            args += ["--token", f"{token}={report['tokens'][token]}"]
        _launch(_binary(), args, False, 0)
    except Exception:
        pass


def report_active() -> None:
    """Aktiven Workflow melden bzw. Clear, wenn keiner aufloesbar ist (SessionStart)."""
    try:
        if _pane() is None and _app_target() is None:
            return
        if str(_HOOK_DIR) not in sys.path:
            sys.path.insert(0, str(_HOOK_DIR))
        import workflow
        found = workflow.read_active_workflow_fast()
        data = None
        if found:
            data = dict(found[1])
            data.setdefault("name", found[0])
        report_workflow(data)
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


# --- Plan-Pane rechts neben Claude (#476) -----------------------------------

PP_LOG_FILE = "herdr_plan_pane.log"
PP_LOCK_FILE = "herdr_plan_pane.lock"
PP_ID_FILE = "herdr_plan_pane.json"
PP_LOCK_STALE_S = 30
PP_DEFAULTS = {"enabled": True, "ratio": 0.75}
PP_LABEL = "Workflow"
PP_VERSION_UNKNOWN = "unbekannt-0"  # passt nie zu einer echten Version (#496)


def _valid_ratio(value) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and 0.1 <= value <= 0.9)


def plan_pane_settings() -> dict:
    """`herdr.plan_pane` mit Defaults: Opt-out (nur Literal `false` schaltet ab),
    Ratio nur als Zahl 0.1–0.9, sonst 0.75; `machines` (#765) nur Strings einer
    Liste, sonst []. Wirft nie."""
    cfg = dict(PP_DEFAULTS)
    cfg["machines"] = []
    try:
        _hooks_on_path()
        from config_loader import load_config
        section = (load_config() or {}).get("herdr")
        pp = section.get("plan_pane") if isinstance(section, dict) else None
        if isinstance(pp, dict):
            if pp.get("enabled") is False:
                cfg["enabled"] = False
            if _valid_ratio(pp.get("ratio")):
                cfg["ratio"] = float(pp["ratio"])
            machines = pp.get("machines")
            if isinstance(machines, list):
                cfg["machines"] = [m.strip() for m in machines
                                   if isinstance(m, str) and m.strip()]
    except Exception:
        pass
    return cfg


def plan_pane_enabled() -> bool:
    """True, solange `herdr.plan_pane.enabled` nicht `false` ist."""
    return plan_pane_settings()["enabled"]


def open_plan_pane(force: bool = False) -> bool:
    """Runner detached starten; True = gespawnt. force ignoriert plan_pane.enabled,
    nie aber `herdr.enabled`/Herdr-Env (ueber `_pane()`)."""
    try:
        pane = _pane()
        if pane is None:
            return False
        settings = plan_pane_settings()
        if not force and not settings["enabled"]:
            return False
        base = str(_base_dir())
        argv = [sys.executable, str(Path(__file__).resolve()), "plan-pane",
                "--pane", pane, "--cwd", base, "--ratio", str(settings["ratio"])]
        subprocess.Popen(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
            cwd=base,
        )
        return True
    except Exception:
        return False


def open_plan_pane_for_active() -> bool:
    """SessionStart (#478/#496): Runner immer anstossen — er raeumt im eigenen
    Workspace auf (Sweep) und oeffnet nur bei aktivem Workflow; fail-open."""
    try:
        return open_plan_pane()
    except (Exception, SystemExit):
        return False


def _pp_log(line: str) -> None:
    _log(line, PP_LOG_FILE)


def _pp_call(binary: str, argv, timeout: float):
    """Herdr-Aufruf mit Timeout; None bei Fehler/Zeitlimit."""
    try:
        return subprocess.run([binary, *argv], stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=timeout,
                              close_fds=True)
    except Exception:
        return None


def _pp_take_lock(path: Path) -> bool:
    """Lock per O_EXCL; ein Lock aelter als PP_LOCK_STALE_S wird ersetzt."""
    for _ in range(2):
        try:
            fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - path.stat().st_mtime < PP_LOCK_STALE_S:
                    return False
                path.unlink()
            except FileNotFoundError:
                pass
    return False


def _pp_pane_lock(claude_pane: str) -> Path:
    """Lock je Claude-Pane: `.claude/herdr_plan_pane.lock/<pane>` (#493 F002)."""
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", claude_pane)[:80] or "_"
    return _pp_store() / PP_LOCK_FILE / safe


def _pp_take_pane_lock(lock: Path) -> bool:
    """Ordner anlegen (F003) und Pane-Lock nehmen; frischer Alt-Lock (Datei) blockt."""
    folder = lock.parent
    for _ in range(3):
        try:
            if folder.is_file():  # globaler Lock einer aelteren Fassung
                if time.time() - folder.stat().st_mtime < PP_LOCK_STALE_S:
                    return False
                folder.unlink()
            folder.mkdir(parents=True, exist_ok=True)
            return _pp_take_lock(lock)
        except (FileNotFoundError, FileExistsError, NotADirectoryError):
            continue  # Wettlauf mit rmdir/unlink eines anderen Runners
    return False


def _pp_release_lock(lock: Path) -> None:
    for step in (lock.unlink, lock.parent.rmdir):  # rmdir scheitert, wenn andere halten
        try:
            step()
        except Exception:
            pass


def _pp_store() -> Path:
    """`.claude/` im Haupt-Repo: alle Worktrees teilen ID-Datei und Lock (#493)."""
    _hooks_on_path()
    from hook_utils import find_project_root
    return find_project_root() / ".claude"


def _pp_entries(path: Path) -> dict:
    """Eintraege `{claude_pane: {pane_id, cwd}}`; {} bei Fehler/altem Format."""
    from hook_utils import read_state_json
    try:
        data = read_state_json(path, path.parent.parent)
        panes = data.get("panes") if isinstance(data, dict) else None
        return dict(panes) if isinstance(panes, dict) else {}
    except Exception:
        return {}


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


def _pp_set_entry(path: Path, claude_pane: str, entry: dict) -> None:
    """Eintrag fuer `claude_pane` setzen, andere erhalten (atomar + flock, #493 R2)."""
    from hook_utils import atomic_write_json
    fd = _pp_flock(path)
    try:
        panes = _pp_entries(path)
        panes[claude_pane] = entry
        atomic_write_json(path, {"panes": panes}, root=path.parent.parent)
    finally:
        if fd is not None:
            os.close(fd)  # gibt die Sperre frei


def plugin_version() -> str:
    """Version aus `.claude-plugin/plugin.json` des Plugins (#496); Ersatzwert sonst."""
    try:
        path = _HOOK_DIR.parent.parent / ".claude-plugin" / "plugin.json"
        version = json.loads(path.read_text(encoding="utf-8")).get("version")
        if isinstance(version, str) and version.strip():
            return _clean(version.strip())
    except Exception:
        pass
    return PP_VERSION_UNKNOWN


def _pp_quick(binary: str, argv, timeout: float, with_err: bool = False):
    """Herdr-Aufruf mit hartem Zeitlimit (eigene Prozessgruppe, Kill der Gruppe).

    Rueckgabe (returncode, stdout) oder None bei Fehler/Zeitlimit; wirft nie.
    `with_err` (#706): (returncode, stdout, stderr).
    """
    try:
        proc = subprocess.Popen([binary, *argv], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE if with_err else subprocess.DEVNULL,
                                text=True, close_fds=True, start_new_session=True)
    except Exception:
        return None
    try:
        out, err = proc.communicate(timeout=max(0.05, timeout))
        return (proc.returncode, out or "") + ((err or "",) if with_err else ())
    except Exception:
        try:
            os.killpg(proc.pid, 9)
        except Exception:
            pass
        try:
            proc.kill()
            proc.wait(timeout=0.2)
        except Exception:
            pass
        return None


def _pp_list(binary: str, workspace: str, timeout: float = 3.0) -> "list | None":
    """`pane list --workspace W` — IMMER mit Workspace (#496); None bei jedem Fehler."""
    if not workspace:
        return None
    res = _pp_quick(binary, ["pane", "list", "--workspace", workspace], timeout)
    if res is None or res[0] != 0:
        return None
    try:
        panes = json.loads(res[1])["result"]["panes"]
    except Exception:
        return None
    if not isinstance(panes, list):
        return None
    return [p for p in panes if isinstance(p, dict) and p.get("workspace_id") == workspace]


def _pp_tokens(pane: dict) -> dict:
    tokens = pane.get("tokens")
    return tokens if isinstance(tokens, dict) else {}


PP_WHY_ORPHAN = "ohne owner-Token (Altlast)"
PP_ORPHAN_GRACE_S = 2.0  # zweiter Blick auf ownerlose Panes (#496 R1 F002, Guertel)


def _pp_own_unlabelled(pane: dict, me: str) -> bool:
    """Eigenes Plan-Pane ohne Label (#496 R2 F002): owner == ich plus workflow- und
    version-Token, wie sie nur `_pp_spawn_watcher` setzt (Rename danach gescheitert)."""
    tokens = _pp_tokens(pane)
    return (tokens.get("owner") == me and bool(tokens.get("workflow"))
            and bool(tokens.get("version")))


def _pp_candidate(pane: dict, me: str) -> bool:
    """Plan-Pane-Kandidat: Label „Workflow“ (oder eigenes ohne Label, R2 F002), nicht ich,
    KEIN Agent-Pane (#496 R1 F001)."""
    return ((pane.get("label") == PP_LABEL or _pp_own_unlabelled(pane, me))
            and pane.get("pane_id") != me and not pane.get("agent"))


def _pp_owns_pane(binary: str, me: str, timeout: float) -> bool:
    """#496 R2 F001: True nur, wenn DIESE Claude-Session Vordergrundprozess von `me` ist.

    Ein verschachteltes Kind (`claude -p` aus dem Bash-Werkzeug oder einem Skript der
    Eltern-Session) erbt `HERDR_PANE_ID`, aber nicht den Vordergrund: Herdr meldet per
    `pane process-info` nur den Eltern-Prozess, waehrend `CLAUDE_PID` (setzt Claude Code
    fuer Hooks und Werkzeuge auf den eigenen Prozess) die PID des Kindes ist. Beleg:
    docs/artifacts/fix-496-plan-pane-lebenszyklus/nested-detection.txt.
    Im Zweifel (kein CLAUDE_PID, Fehler, kaputtes JSON) False: lieber nichts tun.
    """
    try:
        own = int(str(os.environ.get("CLAUDE_PID", "")).strip())
    except Exception:
        return False
    if own <= 0:
        return False
    res = _pp_quick(binary, ["pane", "process-info", "--pane", me], timeout)
    if res is None or res[0] != 0:
        return False
    try:
        info = json.loads(res[1])["result"]["process_info"]
        fg = info["foreground_processes"]
        if info.get("pane_id", me) != me or not isinstance(fg, list):
            return False
        return any(isinstance(p, dict) and type(p.get("pid")) is int and p["pid"] == own
                   for p in fg)
    except Exception:
        return False


def _pp_legacy_protected(by_id: dict, me: str) -> set:
    """Pane-IDs, die die #493-ID-Datei einem ANDEREN lebenden Claude-Pane zuordnet (F004).

    Altbestand laufender Sessions aelterer Plugin-Fassungen (ohne Tokens) bleibt stehen.
    Fehler beim Lesen -> leere Menge.
    """
    try:
        entries = _pp_entries(_pp_store() / PP_ID_FILE)
    except Exception:
        return set()
    out = set()
    for claude, entry in entries.items():
        if claude == me or not isinstance(entry, dict):
            continue
        pid = entry.get("pane_id")
        if isinstance(pid, str) and (by_id.get(claude) or {}).get("agent") == AGENT:
            out.add(pid)
    return out


def _pp_verdict(pane: dict, by_id: dict, me: str, active, version: str,
                kept) -> "str | None":
    """Grund zum Schliessen eines Plan-Panes oder None (behalten / nicht anfassen)."""
    tokens = _pp_tokens(pane)
    owner = tokens.get("owner")
    deleted = str(pane.get("cwd") or "").endswith(" (deleted)")
    if owner == me:
        if deleted:
            return "eigenes, cwd geloescht"
        if not active:
            return "eigenes, kein aktiver Workflow"
        if tokens.get("version") != version:
            return f"eigenes, Version {tokens.get('version')} != {version}"
        return "eigenes, Duplikat" if kept else None
    if owner and (by_id.get(owner) or {}).get("agent") == AGENT:
        return None  # fremder lebender Owner: NIE anfassen (Vorrang vor allem anderen)
    if deleted:
        return "cwd geloescht"
    if not owner:
        return PP_WHY_ORPHAN
    if owner not in by_id:
        return f"Owner {owner} fehlt"
    return f"Owner {owner} ohne {AGENT}"


def _pp_close(binary: str, pid: str, why: str) -> None:
    res = _pp_quick(binary, ["pane", "close", pid], 3)
    ok = res is not None and res[0] == 0
    _pp_log(f"plan-pane: close {pid} ({why}) {'OK' if ok else 'fehlgeschlagen'}")


def _pp_sweep(binary: str, me: str, active, version: str) -> "tuple":
    """Plan-Panes im eigenen Workspace abgleichen.

    Rueckgabe (weiter, behaltenes eigenes Pane | None); weiter=False: nichts oeffnen.
    Grundsatz: lieber ein ueberzaehliges Pane stehen lassen als je ein Pane einer
    lebenden Session schliessen.
    """
    workspace = os.environ.get("HERDR_WORKSPACE_ID", "").strip()
    panes = _pp_list(binary, workspace)
    if not _pp_owns_pane(binary, me, 3):  # R2 F001: gilt auch fuers Oeffnen
        _pp_log(f"plan-pane: nichts angefasst (CLAUDE_PID={os.environ.get('CLAUDE_PID', '')!r} "
                f"nicht Vordergrund von {me}: verschachtelte Session oder unklar)")
        return False, None
    if panes is None:
        _pp_log("plan-pane: Sweep uebersprungen (kein Workspace oder pane list fehlgeschlagen)")
        return True, None
    by_id = {p.get("pane_id"): p for p in panes if isinstance(p.get("pane_id"), str)}
    if me not in by_id:  # F003: Env veraltet (z. B. nach `pane move`) -> nicht unser Workspace
        _pp_log(f"plan-pane: Sweep uebersprungen ({me} nicht in pane list {workspace})")
        return False, None
    legacy = _pp_legacy_protected(by_id, me)
    kept = None
    orphans = []
    for pid, pane in by_id.items():
        if not _pp_candidate(pane, me):
            continue
        if not _pp_tokens(pane).get("owner") and pid in legacy:
            _pp_log(f"plan-pane: {pid} behalten (Altbestand einer lebenden Session)")
            continue
        why = _pp_verdict(pane, by_id, me, active, version, kept)
        if why == PP_WHY_ORPHAN:
            orphans.append(pid)
        elif why:
            _pp_close(binary, pid, why)
        elif _pp_tokens(pane).get("owner") == me:
            kept = pane
    if orphans:
        # Guertel (F002): ownerlos kann auch ein gerade entstehendes Pane sein -> nach
        # PP_ORPHAN_GRACE_S neu lesen und nur schliessen, was dann immer noch ownerlos ist.
        time.sleep(PP_ORPHAN_GRACE_S)
        again = _pp_list(binary, workspace)
        if again is None:
            _pp_log("plan-pane: zweiter Blick fehlgeschlagen, ownerlose Panes bleiben")
            return True, kept
        again_by = {p.get("pane_id"): p for p in again if isinstance(p.get("pane_id"), str)}
        legacy = _pp_legacy_protected(again_by, me)
        for pid in orphans:
            pane = again_by.get(pid)
            if (pane is None or not _pp_candidate(pane, me) or pid in legacy
                    or _pp_tokens(pane).get("owner")):
                continue
            _pp_close(binary, pid, PP_WHY_ORPHAN)
    return True, kept


def _pp_spawn_watcher(binary: str, args, active: str, version: str) -> None:
    """split/rename/report-metadata (owner, workflow, version)/run (#476/#496)."""
    import shlex
    ratio = args.ratio if _valid_ratio(args.ratio) else PP_DEFAULTS["ratio"]
    res = _pp_call(binary, ["pane", "split", args.pane, "--direction", "right",
                            "--ratio", str(ratio), "--cwd", args.cwd, "--no-focus"], 5)
    if res is None or res.returncode != 0:
        code = "Zeitlimit/Fehler" if res is None else f"Exit {res.returncode}"
        _pp_log(f"plan-pane: ABBRUCH: pane split {code}")
        return
    try:
        new = json.loads(res.stdout)["result"]["pane"]["pane_id"]
    except Exception:
        new = None
    if not isinstance(new, str) or not new:
        _pp_log("plan-pane: ABBRUCH: pane split ohne pane_id")
        return
    if new == args.pane:  # R2 F003: nie das eigene Claude-Pane anfassen
        _pp_log(f"plan-pane: ABBRUCH: pane split lieferte das eigene Pane {new}")
        return
    # #496 R1 F002: ERST owner-Token, DANN Label. Ein Pane mit Label „Workflow“ hat so
    # immer schon seinen Owner; ohne Label betrachtet kein Sweep es.
    meta = _pp_call(binary, ["pane", "report-metadata", new, "--source", SOURCE,
                             "--token", f"owner={args.pane}",
                             "--token", f"workflow={_clean(active)}",
                             "--token", f"version={version}"], 3)
    if meta is None or meta.returncode != 0:
        _pp_quick(binary, ["pane", "close", new], 3)  # eigenes, gerade gesplittetes Pane
        _pp_log(f"plan-pane: ABBRUCH: report-metadata auf {new} fehlgeschlagen, Pane geschlossen")
        return
    ren = _pp_call(binary, ["pane", "rename", new, PP_LABEL], 3)
    if ren is None or ren.returncode != 0:  # R2 F002: ohne Label kein Watcher, kein Pane
        _pp_quick(binary, ["pane", "close", new], 3)
        _pp_log(f"plan-pane: ABBRUCH: rename auf {new} fehlgeschlagen, Pane geschlossen")
        return
    if args.delay > 0:
        time.sleep(args.delay)
    workflow_py = Path(__file__).resolve().parent / "workflow.py"
    command = (f"exec {shlex.quote(sys.executable)} "
               f"{shlex.quote(str(workflow_py))} plan --watch "
               f"--target {shlex.quote(args.pane)}")
    run = _pp_call(binary, ["pane", "run", new, command], 5)
    _pp_set_entry(_pp_store() / PP_ID_FILE, args.pane, {"pane_id": new, "cwd": args.cwd})
    ok = run is not None and run.returncode == 0
    _pp_log(f"plan-pane: {new} geoeffnet, pane run {'OK' if ok else 'fehlgeschlagen'}")


# --- Frische Sitzung je Auftrags-Issue (#667, #694) --------------------------

HANDOFF_ENV = "OPENSPEC_HANDOFF_PREV_PANE"


SS_VERIFY_DELAY_S = 0.3  # kurze Nachpruefung nach `pane run` (#719-1)
SS_AGENT_WAIT_S = 20.0  # Hoechstwartezeit auf den Claude-Agenten nach Fernstart (#918)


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
    new, reason = _app_modul(hc).starten(
        hc, me, prompt, cwd, _clean(label) or Path(cwd).name, shlex.split(_model_arg(model)),
        f"{HANDOFF_ENV}={me}" if handoff else "")
    if new is None:
        return _ss_done(False, reason)
    if isinstance(info, dict):
        info["pane"] = new
    return _ss_done(True, f"Sitzung in {new} gestartet (Herdr-App)")


def _start_session(prompt: str, cwd, label=None, workspace=False,
                   info: "dict | None" = None, model=None,
                   handoff=True) -> "tuple[bool, str]":
    """Neue Claude-Sitzung starten: eigener Arbeitsbereich (#743), Tab (#694), Split (#667).

    Mit `workspace=True` zuerst `workspace create --cwd <cwd> --label <label> --env
    OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane> --no-focus` (eigener Eintrag in der
    Seitenleiste); unbrauchbar -> Rueckfall Tab. Mit `HERDR_WORKSPACE_ID` dann
    `tab create --workspace W ...`; scheitert das, Rueckfall `pane split <eigenes Pane>
    --direction right --cwd <cwd> --no-focus --env ...`. Danach `pane run <neues Pane>
    "exec claude <prompt>"`; scheitert das im neuen Arbeitsbereich bzw. Tab, wird er
    geschlossen. Nie das eigene Pane bzw. den eigenen Arbeitsbereich als Ziel. Wirft nie.
    #719-1: erst wenn die neue Pane nach dem Start per `pane get <neu>` (Exit 0) noch
    existiert, gilt der Start als gelungen; sonst (False, Grund). Bei Erfolg steht die
    neue Pane in `info["pane"]` (optionales Ausgabe-Dict).
    Rueckgabe (ok, Grund); Log-Zeile.
    #759: `model` (gueltiger Name) -> `exec claude --model <name> <prompt>`; ungueltig
    oder None -> bisheriger Befehl.
    #1116: in der neuen Herdr-App stattdessen `_start_app`.
    """
    try:
        import shlex
        app = _app_target()
        if app is not None:
            return _start_app(app, prompt, cwd, label, info, model, handoff)
        pane, binary = _pane(), _binary()
        if pane is None or binary is None:
            return _ss_done(False, "kein Herdr-Pane")
        try:
            ensure_plugin_enabled(cwd)  # vor tab create / pane split (#728)
        except Exception as exc:
            _pp_log(f"handoff: Plugin nicht geprueft (Fehler {type(exc).__name__})")
        env_arg = f"{HANDOFF_ENV}={pane}" if handoff else ""
        command = f"exec claude {_model_arg(model)}{shlex.quote(prompt)}"
        if workspace:
            created = _ss_workspace(binary, pane, cwd, label, env_arg)
            if created is not None:
                ok, reason = _ss_run_workspace(binary, created, command)
                return _ss_verified(binary, created[1], ok, reason, info,
                                    ["workspace", "close", created[0]])
        tab = _ss_tab(binary, pane, cwd, label, env_arg)
        if tab is not None:
            tab_id, new = tab
            run = _pp_call(binary, ["pane", "run", new, command], 5)
            closer = ["tab", "close", tab_id] if tab_id else ["pane", "close", new]
            if run is not None and run.returncode == 0:
                return _ss_verified(binary, new, True,
                                    f"Sitzung in {new} (Tab {tab_id}) gestartet", info, closer,
                                    log=True)
            code = "Zeitlimit/Fehler" if run is None else f"Exit {run.returncode}"
            _pp_quick(binary, closer, 3)
            return _ss_done(False, f"pane run {code}, neuer Tab geschlossen")
        new, reason = _ss_split(binary, pane, cwd, env_arg)
        if new is None:
            return _ss_done(False, reason)
        run = _pp_call(binary, ["pane", "run", new, command], 5)
        if run is None or run.returncode != 0:
            code = "Zeitlimit/Fehler" if run is None else f"Exit {run.returncode}"
            return _ss_done(False, f"pane run {code}")
        return _ss_verified(binary, new, True, f"Sitzung in {new} gestartet (Split)", info,
                            ["pane", "close", new], log=True)
    except Exception as exc:
        return _ss_done(False, f"Fehler {type(exc).__name__}")


def start_session_remote(prompt: str, cwd, label, machine,
                         model=None, info=None, track=True) -> "tuple[bool, str]":
    """Fernstart (#585) wie `_start_session_remote`; Wirft nie.

    #867: bei Erfolg und `track` Issue in den eigenen Auftrag (`_record_started`).
    """
    result = _start_session_remote(prompt, cwd, label, machine, model, info)
    if result[0] and track:
        _record_started(cwd, label, prompt)
    return result


def _ssr_command(prompt: str, model, remote: bool) -> str:
    """Startbefehl fuer den Fernstart (#918).

    Mac-Ziel (`remote`) oder eigener Rechner mit `taskpolicy`: `taskpolicy -b claude ...`;
    sonst (z. B. Linux-Server) `nice -n 10 claude ...`.
    #981: mit eindeutigem Plugin-Schluessel (`_plugin_key`) schaltet
    `--settings '{"enabledPlugins":{"<key>":true}}'` das Plugin nur fuer diese Sitzung ein.
    #988: das gilt auch gegen `enabledPlugins: false` in den Einstellungen des Zielrepos
    (die `--settings`-Angabe hat Vorrang); die Einstellungen des Repos bleiben unveraendert.
    """
    import shlex
    prefix = "taskpolicy -b" if remote or shutil.which("taskpolicy") else "nice -n 10"
    key = _plugin_key()
    plugin = (f"--settings {shlex.quote(json.dumps({'enabledPlugins': {key: True}}))} "
              if key else "")
    return f"{prefix} claude {plugin}{_model_arg(model)}{shlex.quote(prompt)}"


def _ssr_agent_ready(binary: str, base, pane: str) -> bool:
    """Wartet (Takt `SS_VERIFY_DELAY_S`, hoechstens `SS_AGENT_WAIT_S`), bis
    `[--machine M] agent list` einen Agenten in `pane` zeigt (#918). Wirft nie."""
    deadline = time.monotonic() + max(0.0, SS_AGENT_WAIT_S)
    while True:
        if SS_VERIFY_DELAY_S > 0:
            time.sleep(SS_VERIFY_DELAY_S)
        got = _pp_quick(binary, base + ["agent", "list"], 10)
        if got is not None and got[0] == 0:
            try:
                agents = (json.loads(got[1]).get("result") or {}).get("agents") or []
            except (ValueError, AttributeError):
                agents = []
            if any(isinstance(a, dict) and a.get("pane_id") == pane for a in agents):
                return True
        if SS_VERIFY_DELAY_S <= 0 or time.monotonic() >= deadline:
            return False


def _start_session_remote(prompt: str, cwd, label, machine,
                          model=None, info=None) -> "tuple[bool, str]":
    """Neue Claude-Sitzung auf einem anderen Rechner starten (#585). Wirft nie.

    `herdr --machine <m> workspace create --cwd <cwd> [--label <l>] --no-focus`, dann
    `pane run <neu> "<Startbefehl>"` (`_ssr_command`), Nachpruefung per `agent list`
    (`_ssr_agent_ready`, #918). Scheitert run/kein Agent: Arbeitsbereich schliessen.
    #887: `cwd` per `remote_cwd` auf den Mac-Pfad uebersetzt; vor `pane run` prueft
    `_ssr_check_cwd` den Ordner der neuen Pane (Abweichung/Fehler: schliessen, False).
    Kein `--env` (Vorgaengerin liegt auf einem anderen Rechner), kein Plugin-Check.
    Nur bei Erfolg und `info` als dict: `info["pane"]`, `info["workspace"]` (#766).
    #895: `machine=None` = eigener Rechner (Dirigent-Dienst ohne eigene Pane): ohne
    `--machine`, ohne Pfaduebersetzung; Rechnernamen nach `MACHINE_NAME_RE`.
    """
    try:
        binary = _binary()
        if binary is None:
            return _ss_done(False, "kein herdr")
        if machine is None:
            base, target, machine = [], str(cwd), "eigenem Rechner"
        elif isinstance(machine, str) and re.fullmatch(MACHINE_NAME_RE, machine):
            base, target = ["--machine", machine], remote_cwd(cwd)
        else:
            return _ss_done(False, "ungueltiger Rechnername")
        created = _ssr_workspace(binary, base, target, label)
        if isinstance(created, str):
            return _ss_done(False, f"{machine}: {created}")
        ws, new = created
        bad = _ssr_check_cwd(binary, base, ws, new, target)
        if bad is not None:
            return _ss_done(False, f"{machine}: {bad}")
        command = _ssr_command(prompt, model, bool(base))
        run = _pp_call(binary, base + ["pane", "run", new, command], 10)
        if run is not None and run.returncode == 0:
            if _ssr_agent_ready(binary, base, new):
                if isinstance(info, dict):
                    info["pane"], info["workspace"] = new, ws
                return _ss_done(True, f"Sitzung auf {machine} in {new} "
                                      f"(Arbeitsbereich {ws}) gestartet")
            why = f"kein Claude-Agent in {new} nach dem Start"
        else:
            why = f"pane run {'Zeitlimit/Fehler' if run is None else f'Exit {run.returncode}'}"
        _pp_quick(binary, base + ["workspace", "close", ws], 5)
        return _ss_done(False, f"{machine}: {why}, Arbeitsbereich {ws} geschlossen")
    except Exception as exc:
        return _ss_done(False, f"Fehler {type(exc).__name__}")


def close_pane_workspace(pane, machine=None) -> "tuple[bool, str]":
    """Arbeitsbereich einer Pane schliessen (#895, Dirigent-Dienst). Wirft nie.

    `[--machine M] pane get <pane>` -> `workspace_id`, dann `workspace close`.
    Pane nicht mehr da (`pane get` Exit != 0) = Erfolg. `machine=None` = eigener Rechner.
    """
    try:
        binary = _binary()
        if binary is None:
            return False, "kein herdr"
        if not isinstance(pane, str) or not pane.strip():
            return False, "keine Pane"
        if machine is not None and not (isinstance(machine, str)
                                        and re.fullmatch(MACHINE_NAME_RE, machine)):
            return False, "ungueltiger Rechnername"
        base = ["--machine", machine] if machine else []
        got = _pp_quick(binary, base + ["pane", "get", pane], 10)
        if got is None:
            return False, "pane get Zeitlimit/Fehler"
        if got[0] != 0:
            return True, f"Pane {pane} schon weg"
        try:
            ws = json.loads(got[1])["result"]["pane"].get("workspace_id")
        except Exception:
            ws = None
        if not isinstance(ws, str) or not ws.strip():
            return False, f"Pane {pane} ohne workspace_id"
        res = _pp_quick(binary, base + ["workspace", "close", ws], 10)
        if res is None or res[0] != 0:
            code = "Zeitlimit/Fehler" if res is None else f"Exit {res[0]}"
            return False, f"workspace close {ws} {code}"
        return True, f"Arbeitsbereich {ws} geschlossen"
    except Exception as exc:
        return False, f"Fehler {type(exc).__name__}"


def prompt_pane(pane, text, machine=None) -> "tuple[bool, str]":
    """Text an den Agenten einer Pane senden (#913, Dirigent stoesst an). Wirft nie.

    `[--machine M] agent prompt <pane> <text>` mit Zeitlimit. `machine=None` = eigener Rechner.
    """
    try:
        binary = _binary()
        if binary is None:
            return False, "kein herdr"
        if not isinstance(pane, str) or not pane.strip():
            return False, "keine Pane"
        if not isinstance(text, str) or not text.strip():
            return False, "kein Text"
        if machine is not None and not (isinstance(machine, str)
                                        and re.fullmatch(MACHINE_NAME_RE, machine)):
            return False, "ungueltiger Rechnername"
        base = ["--machine", machine] if machine else []
        res = _pp_quick(binary, base + ["agent", "prompt", pane, text], 15)
        if res is None or res[0] != 0:
            code = "Zeitlimit/Fehler" if res is None else f"Exit {res[0]}"
            return False, f"agent prompt {pane} {code}"
        return True, f"an {pane} gesendet"
    except Exception as exc:
        return False, f"Fehler {type(exc).__name__}"


PANE_LESEN_ZEILEN = 40


def pane_lesen(pane, machine=None, roh=False) -> "tuple[str, str] | None":
    """Status und letzte Ausgabe einer Pane (#917, Dirigent schliesst Fragesitzungen).

    `[--machine M] pane get` (Exit != 0 -> `("weg", "")`), `agent list` -> `agent_status`
    der Pane (kein Agent mehr in der Pane -> `done`), `pane read --source recent-unwrapped`
    -> letzte `PANE_LESEN_ZEILEN` Zeilen. Fehler/Zeitlimit/Unlesbares -> None. Wirft nie.
    #1012: ruhende Pane mit gueltiger Limit-Meldung -> `working` (ausser `roh`).
    """
    try:
        binary = _binary()
        if binary is None or not isinstance(pane, str) or not pane.strip():
            return None
        if machine is not None and not (isinstance(machine, str)
                                        and re.fullmatch(MACHINE_NAME_RE, machine)):
            return None
        base = ["--machine", machine] if machine else []
        got = _pp_quick(binary, base + ["pane", "get", pane], 10)
        if got is None:
            return None
        if got[0] != 0:
            return "weg", ""
        liste = _pp_quick(binary, base + ["agent", "list"], 10)
        if liste is None or liste[0] != 0:
            return None
        agents = json.loads(liste[1])["result"]["agents"]
        agent = next((a for a in agents if isinstance(a, dict) and a.get("pane_id") == pane),
                     None)
        status = "done" if agent is None else agent.get("agent_status")
        if not isinstance(status, str) or not status:
            return None
        text = _pp_quick(binary, base + ["pane", "read", pane, "--source",
                                         "recent-unwrapped"], 10)
        if text is None or text[0] != 0:
            return None
        zeilen = "\n".join(str(text[1]).splitlines()[-PANE_LESEN_ZEILEN:])
        if not roh and status in ("idle", "done") and _am_limit(pane, machine, zeilen):
            status = "working"
        return status, zeilen
    except Exception:
        return None


def _am_limit(pane, machine, text) -> bool:
    """#1012: gueltige, nicht als alt vermerkte Limit-Meldung? Fehler -> False."""
    try:
        import dirigent_limit
        return dirigent_limit.am_limit(pane, machine, text, time.time())
    except Exception:
        return False


def kein_agent(pane, machine=None) -> "bool | None":
    """#943: True = Pane da, aber kein Agent in `agent list`; False = Agent da oder Pane
    weg (Sache der Module); None = Fehler/Zeitlimit/Unlesbares. Wirft nie."""
    try:
        binary = _binary()
        if binary is None or not isinstance(pane, str) or not pane.strip():
            return None
        if machine is not None and not (isinstance(machine, str)
                                        and re.fullmatch(MACHINE_NAME_RE, machine)):
            return None
        base = ["--machine", machine] if machine else []
        got = _pp_quick(binary, base + ["pane", "get", pane], 10)
        if got is None:
            return None
        if got[0] != 0:
            return False
        liste = _pp_quick(binary, base + ["agent", "list"], 10)
        if liste is None or liste[0] != 0:
            return None
        agents = json.loads(liste[1])["result"]["agents"]
        return not any(isinstance(a, dict) and a.get("pane_id") == pane for a in agents)
    except Exception:
        return None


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
    anhaengen, danach Plan-Fenster anstossen. Wirft nie.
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
        open_plan_pane()
    except Exception as exc:
        try:
            _pp_log(f"start: Auftrag nicht ergaenzt (Fehler {type(exc).__name__})")
        except Exception:
            pass


def remote_cwd(cwd) -> str:
    """Server-Pfad fuer den Fernstart auf den Mac uebersetzen (#887). Rein, wirft nie.

    `/home/hem/<repo>[/...]` (auch Worktree) -> `/Users/hem/Developer/<repo>`;
    alles andere unveraendert als str.
    """
    try:
        m = re.match(r"^/home/hem/([^/]+)(?:/.*)?$", str(cwd))
        if m:
            return f"/Users/hem/Developer/{m.group(1)}"
        return str(cwd)
    except Exception:
        return ""


def _ssr_check_cwd(binary: str, base: list, ws, new, target: str) -> "str | None":
    """Ordner der neuen Pane vor `pane run` pruefen (#887): None = weiter, sonst Grund.

    `pane get` scheitert oder `result.pane.cwd` weicht vom Ziel ab: Arbeitsbereich
    schliessen. Fehlt der cwd-Wert, geht es weiter.
    """
    got = _pp_quick(binary, base + ["pane", "get", new], 10)
    if got is None or got[0] != 0:
        why = f"pane get vor dem Start {'Zeitlimit/Fehler' if got is None else f'Exit {got[0]}'}"
    else:
        try:
            actual = json.loads(got[1])["result"]["pane"].get("cwd")
        except Exception:
            actual = None
        if not isinstance(actual, str) or not actual \
                or actual.rstrip("/") == target.rstrip("/"):
            return None
        why = f"neue Pane im falschen Ordner (Soll {target}, Ist {actual})"
    _pp_quick(binary, base + ["workspace", "close", ws], 5)
    return f"{why}, Arbeitsbereich {ws} geschlossen"


def _ssr_workspace(binary: str, base: list, cwd, label) -> "tuple | str":
    """`workspace create` auf dem anderen Rechner (#585): (Arbeitsbereich, Pane) oder Grund."""
    argv = base + ["workspace", "create", "--cwd", str(cwd)]
    text = _clean(label or "").strip()
    if text:
        argv += ["--label", text]
    res = _pp_call(binary, argv + ["--no-focus"], 15)
    if res is None or res.returncode != 0:
        return f"workspace create {'Zeitlimit/Fehler' if res is None else f'Exit {res.returncode}'}"
    try:
        result = json.loads(res.stdout)["result"]
    except Exception:
        result = None
    ws = _ss_field(result, "workspace", "workspace_id")
    new = _ss_field(result, "root_pane", "pane_id")
    if ws is None:
        return "workspace create ohne workspace_id"
    if new is None:
        _pp_quick(binary, base + ["workspace", "close", ws], 5)
        return f"workspace create ohne pane_id, Arbeitsbereich {ws} geschlossen"
    return ws, new


def _ss_verified(binary: str, new: str, ok: bool, reason: str, info, closer,
                 log: bool = False) -> "tuple":
    """Nachpruefung nach dem Start (#719-1): `pane get <neu>` mit Exit 0 = vorhanden.

    `ok` False wird durchgereicht (Log schon geschrieben). Fehlt die Pane, wird der
    neue Eintrag (Arbeitsbereich, Tab bzw. Pane) vorsorglich geschlossen und der
    Start gilt als gescheitert.
    """
    if not ok:
        return ok, reason
    if SS_VERIFY_DELAY_S > 0:
        time.sleep(SS_VERIFY_DELAY_S)
    res = _pp_quick(binary, ["pane", "get", new], 5)
    if res is None or res[0] != 0:
        _pp_quick(binary, closer, 3)
        return _ss_done(False, f"neue Pane {new} nach dem Start nicht auffindbar")
    if isinstance(info, dict):
        info["pane"] = new
    return _ss_done(ok, reason) if log else (ok, reason)


def _env_args(env_arg: str) -> list:
    """`--env <Vermerk>` oder nichts (#886: Start ohne Uebergabe)."""
    return ["--env", env_arg] if env_arg else []


def _ss_workspace(binary: str, pane: str, cwd, label, env_arg: str) -> "tuple | None":
    """`workspace create` (#743); (Arbeitsbereich, neues Pane) oder None = Rueckfall Tab.

    Angelegt, aber unbrauchbar (kein/eigenes Pane): der neue Arbeitsbereich wird
    geschlossen, nie der eigene.
    """
    own = os.environ.get("HERDR_WORKSPACE_ID", "").strip()
    argv = ["workspace", "create", "--cwd", str(cwd)]
    text = _clean(label or "").strip()
    if text:
        argv += ["--label", text]
    res = _pp_call(binary, argv + _env_args(env_arg) + ["--no-focus"], 5)
    if res is None or res.returncode != 0:
        code = "Zeitlimit/Fehler" if res is None else f"Exit {res.returncode}"
        _pp_log(f"handoff: workspace create {code}, Rueckfall Tab")
        return None
    try:
        result = json.loads(res.stdout)["result"]
    except Exception:
        result = None
    ws = _ss_field(result, "workspace", "workspace_id")
    new = _ss_field(result, "root_pane", "pane_id")
    if ws is None or ws == own:
        why = "ohne workspace_id" if ws is None else "lieferte den eigenen Arbeitsbereich"
        _pp_log(f"handoff: workspace create {why}, Rueckfall Tab")
        return None
    if new is None or new == pane:
        closed = _pp_call(binary, ["workspace", "close", ws], 3)
        ok = closed is not None and closed.returncode == 0
        _pp_log(f"handoff: workspace create ohne brauchbare pane_id, Arbeitsbereich {ws} "
                f"{'geschlossen' if ok else 'nicht geschlossen'}, Rueckfall Tab")
        return None
    return ws, new


def _ss_field(result, key: str, field: str) -> "str | None":
    """`result[key][field]` als nicht-leerer String oder None. Pure."""
    part = result.get(key) if isinstance(result, dict) else None
    value = part.get(field) if isinstance(part, dict) else None
    return value if isinstance(value, str) and value.strip() else None


def _ss_run_workspace(binary: str, created: tuple, command: str) -> "tuple[bool, str]":
    """`pane run` im neuen Arbeitsbereich (#743); scheitert es: Arbeitsbereich schliessen,
    Abbruch ohne zweiten Startversuch."""
    ws, new = created
    run = _pp_call(binary, ["pane", "run", new, command], 5)
    if run is not None and run.returncode == 0:
        return _ss_done(True, f"Sitzung in {new} (Arbeitsbereich {ws}) gestartet")
    code = "Zeitlimit/Fehler" if run is None else f"Exit {run.returncode}"
    _pp_call(binary, ["workspace", "close", ws], 3)
    return _ss_done(False, f"pane run {code}, neuer Arbeitsbereich geschlossen")


def _ss_tab(binary: str, pane: str, cwd, label, env_arg: str) -> "tuple | None":
    """`tab create` (#694); (tab_id | None, neues Pane) oder None = Rueckfall auf den Split."""
    workspace = os.environ.get("HERDR_WORKSPACE_ID", "").strip()
    if not workspace:
        return None
    argv = ["tab", "create", "--workspace", workspace, "--cwd", str(cwd)]
    text = _clean(label or "").strip()
    if text:
        argv += ["--label", text]
    res = _pp_quick(binary, argv + _env_args(env_arg) + ["--no-focus"], 5)
    if res is None or res[0] != 0:
        code = "Zeitlimit/Fehler" if res is None else f"Exit {res[0]}"
        _pp_log(f"handoff: tab create {code}, Rueckfall Split")
        return None
    try:
        result = json.loads(res[1])["result"]
        new = result["root_pane"]["pane_id"]
        tab_id = (result.get("tab") or {}).get("tab_id")
    except Exception:
        new, tab_id = None, None
    if not isinstance(new, str) or not new or new == pane:
        _pp_log("handoff: tab create ohne brauchbare pane_id, Rueckfall Split")
        return None
    return (tab_id if isinstance(tab_id, str) and tab_id else None), new


def _ss_split(binary: str, pane: str, cwd, env_arg: str) -> "tuple":
    """Rueckfall `pane split` (#667) mit Env (#694); (neues Pane, "") oder (None, Grund)."""
    res = _pp_call(binary, ["pane", "split", pane, "--direction", "right",
                            "--cwd", str(cwd), "--no-focus"] + _env_args(env_arg), 5)
    if res is None or res.returncode != 0:
        code = "Zeitlimit/Fehler" if res is None else f"Exit {res.returncode}"
        return None, f"pane split {code}"
    try:
        new = json.loads(res.stdout)["result"]["pane"]["pane_id"]
    except Exception:
        new = None
    if not isinstance(new, str) or not new:
        return None, "pane split ohne pane_id"
    if new == pane:
        return None, "pane split lieferte das eigene Pane"
    return new, ""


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
    atomic_write_text(local, json.dumps(data, indent=2) + "\n", root=target)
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
    """Sperre per O_EXCL mit PID (Muster `_pp_take_lock`); gehalten, solange der Halter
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
    """Zustand per `pane get` (#706), wirft nie: "gone", "unreadable", "ended" (Pane ohne
    Claude), sonst der `agent_status` von herdr (idle, done, working, blocked, unknown)."""
    app = _app_modul(binary)
    if app is not None:
        return app.zustand(binary, pane)
    res = _pp_quick(binary, ["pane", "get", pane], 5, with_err=True)
    try:
        if res[0] != 0:
            return "gone" if "not_found" in res[1] + res[2] else "unreadable"
        info = json.loads(res[1])["result"]["pane"]
        status = str(info["agent_status"])
        return status if info.get("agent") or status in ("working", "blocked") else "ended"
    except Exception:
        return "unreadable"


def _hc_wait(binary: str, prev: str, left_ms: int, grace: float) -> bool:
    """Ein `agent wait` auf idle/done (hoechstens HC_WAIT_MS); bei Erfolg `grace` Sekunden
    Abstand zur Nachpruefung. False = Frist, blocked, kein Claude oder Fehler (#706)."""
    wait_ms = min(left_ms, HC_WAIT_MS)
    app = _app_modul(binary)
    if app is not None:
        return app.ruht_abwarten(binary, prev, wait_ms, grace)
    res = _pp_quick(binary, ["agent", "wait", prev, "--until", "idle", "--until", "done",
                             "--timeout", str(wait_ms)], wait_ms / 1000.0 + 5)
    ok = res is not None and res[0] == 0
    time.sleep(grace if ok else 0)
    return ok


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


def _hc_pane_info(binary: str, prev: str) -> dict:
    """`pane get <prev>` -> `result.pane` als dict, {} bei Fehler."""
    res = _pp_quick(binary, ["pane", "get", prev], 5)
    try:
        pane = json.loads(res[1])["result"]["pane"] if res[0] == 0 else None
    except Exception:
        pane = None
    return pane if isinstance(pane, dict) else {}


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
    if app is not None:
        text = app.bildschirm(binary, prev)
    else:
        res = _pp_quick(binary, ["pane", "read", prev, "--source", "recent-unwrapped"], 5)
        text = res[1] if res is not None and res[0] == 0 else None
    if text is None:
        return "Bildschirm nicht lesbar"
    mark = last_end_mark(text)
    return "" if mark == "⏳" else f"letzte Marke {mark!r} ohne Beleg"


def _hc_marker_for(prev: str) -> bool:
    """Belegt ein Uebergabe-Vermerk die Pane `prev`? (#716) Startumgebung der Nachfolgerin
    (#706, setzt nur eine Uebergabe), Workflow-States, auch archivierte (`handoff_same.pane`,
    `handed_over_panes`), und Auftraege (`handoff.pane`). Wirft nie."""
    if prev and os.environ.get(HANDOFF_ENV, "").strip() == prev:
        return True
    try:
        _hooks_on_path()
        import hook_utils
        claude = Path(hook_utils.find_project_root()) / ".claude"
        flows = claude / "workflows"
        for path in sorted(flows.glob("*.json")) + sorted(flows.glob("_archive/*.json")):
            data = None if path.is_symlink() else _read_json_object(path)
            note = (data or {}).get("handoff_same")
            panes = (data or {}).get("handed_over_panes")
            if ((isinstance(note, dict) and note.get("pane") == prev)
                    or (isinstance(panes, list) and prev in panes)):
                return True
        for path in [claude / "auftrag.json"] + sorted((claude / "auftrag").glob("*.json")):
            data = None if path.is_symlink() else _read_json_object(path)
            mark = (data or {}).get("handoff")
            if isinstance(mark, dict) and mark.get("pane") == prev:
                return True
    except Exception:
        return False
    return False


def _hc_close(binary: str, prev: str, me: "str | None") -> None:
    """Arbeitsbereich der Vorgaengerin per `pane get` (#743). Fremder Arbeitsbereich nur mit
    Vorgaengerin + ihren Plan-Panes: `workspace close`; gleicher Arbeitsbereich: ganzen Tab
    schliessen, wenn er nur diese enthaelt (#694). Sonst nur diese einzeln. Nie das eigene
    Pane, nie den eigenen Arbeitsbereich, nie fremde Panes. Neue App (#1116): nur das
    Terminal der Vorgaengerin beenden."""
    app = _app_modul(binary)
    if app is not None:
        ok = prev != me and app.beenden(binary, prev)
        _pp_log(f"handoff-cleanup: hc kill {prev} {'OK' if ok else 'fehlgeschlagen'}")
        if ok:
            _app_drop_auftrag(prev)
        return
    own = os.environ.get("HERDR_WORKSPACE_ID", "").strip()
    theirs = _hc_pane_info(binary, prev).get("workspace_id")
    theirs = theirs.strip() if isinstance(theirs, str) else ""
    foreign = bool(theirs) and theirs != own
    panes = _pp_list(binary, theirs if foreign else own)
    if panes is None:
        _pp_log("handoff-cleanup: pane list fehlgeschlagen, nichts geschlossen")
        return
    entry = next((p for p in panes if p.get("pane_id") == prev), None)
    if entry is None:
        _pp_log(f"handoff-cleanup: {prev} nicht im Workspace, nichts geschlossen")
        return
    tab = entry.get("tab_id")
    plans = [p["pane_id"] for p in panes
             if isinstance(p.get("pane_id"), str) and p["pane_id"] not in (prev, me)
             and _pp_tokens(p).get("owner") == prev and not p.get("agent")]
    if foreign:
        tab = None  # im fremden Arbeitsbereich nie den Tab, nur den ganzen Bereich
        everyone = [p.get("pane_id") for p in panes]
        if me not in everyone and all(pid == prev or pid in plans for pid in everyone):
            _hc_close_workspace(binary, theirs)
            return
    members = [p.get("pane_id") for p in panes if tab and p.get("tab_id") == tab]
    if (isinstance(tab, str) and tab and me not in members
            and all(pid == prev or pid in plans for pid in members)):
        res = _pp_quick(binary, ["tab", "close", tab], 5)
        ok = res is not None and res[0] == 0
        _pp_log(f"handoff-cleanup: tab close {tab} {'OK' if ok else 'fehlgeschlagen'}")
        return
    for pid in plans + [prev]:
        res = _pp_quick(binary, ["pane", "close", pid], 5)
        ok = res is not None and res[0] == 0
        _pp_log(f"handoff-cleanup: pane close {pid} {'OK' if ok else 'fehlgeschlagen'}")


def _hc_close_workspace(binary: str, ws: str) -> None:
    """`workspace close <ws>` (fremder Arbeitsbereich); nur bei Erfolg Auftragsdatei weg."""
    res = _pp_quick(binary, ["workspace", "close", ws], 5)
    ok = res is not None and res[0] == 0
    _pp_log(f"handoff-cleanup: workspace close {ws} {'OK' if ok else 'fehlgeschlagen'}")
    if ok:
        _hc_drop_auftrag(ws)


def _hc_drop_auftrag(ws: str) -> None:
    """`<Haupt-Repo>/.claude/auftrag/herdr-<ws>.json` loeschen, aber nur mit gueltigem
    Uebergabe-Vermerk `handoff`; die eigene Datei nie. Fail-open, Log-Zeile."""
    try:
        _hooks_on_path()
        import hook_utils
        key = f"herdr-{hook_utils._OWNER_KEY_RE.sub('_', ws)}"[:80]
        if key == hook_utils.auftrag_owner_key():
            return
        path = hook_utils.auftrag_path(None, key)
        if path.is_symlink() or not path.is_file():
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        mark = data.get("handoff") if isinstance(data, dict) else None
        if hook_utils._normalize_handoff(mark) is None:
            _pp_log(f"handoff-cleanup: {path.name} ohne Uebergabe-Vermerk, bleibt")
            return
        path.unlink()
        _pp_log(f"handoff-cleanup: Auftragsdatei {path.name} entfernt")
    except Exception as exc:
        _pp_log(f"handoff-cleanup: Auftragsdatei nicht entfernt (Fehler {type(exc).__name__})")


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
            _hc_close(binary, prev, me)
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
        binary, me = _app_target() or ((hc, None) if hc else None) or (
            _binary(), os.environ.get("HERDR_PANE_ID", "").strip() or None)
        if binary is None:
            return False, "kein herdr auf diesem Rechner (HERDR_BIN_PATH)"
        if prev == me:
            return False, f"{prev} ist die eigene Pane"
        deadline = time.monotonic() + timeout_ms / 1000.0
        state = _hc_state(binary, prev)
        # schon weg zaehlt ohne Beleg: das Aufraeumen loescht den Auftrag mit dem Vermerk
        if state != "gone" and not fertig and not _hc_marker_for(prev):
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
        return True, f"{prev} ist weg"
    except Exception as exc:
        return False, f"Fehler {type(exc).__name__}"


# --- Vorgaengerin raeumt sich nach einem Fernstart selbst auf (#766) ----------

HCS_PANE_RE = r"[A-Za-z0-9][A-Za-z0-9:._-]{0,63}"
HCS = "handoff-cleanup-self"


def start_self_cleanup(machine, successor) -> bool:
    """Nach Fernstart (#766): Runner `handoff-cleanup-self --machine <m> --successor <neu>`
    detached auf diesem Rechner starten; True = gestartet. Stumm, wirft nie."""
    try:
        if not isinstance(machine, str) or not re.fullmatch(MODEL_NAME_RE, machine):
            return False
        if not isinstance(successor, str) or not re.fullmatch(HCS_PANE_RE, successor):
            return False
        if _pane() is None or _binary() is None:
            return False
        subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), HCS,
             "--machine", machine, "--successor", successor],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            start_new_session=True, close_fds=True, cwd=str(_base_dir()))
        return True
    except BaseException:
        return False


def _hcs_parse(argv) -> "tuple | None":
    """`--machine M --successor P [--timeout-ms N] [--grace S] [--retry S]`; None = ungueltig."""
    args = [str(a) for a in argv]
    if len(args) % 2:
        return None
    opts = dict(zip(args[0::2], args[1::2]))
    if len(opts) != len(args) // 2 or not set(opts) <= {"--machine", "--successor",
                                                          "--timeout-ms", "--grace", "--retry"}:
        return None
    machine, successor = opts.get("--machine"), opts.get("--successor")
    if (machine is None or successor is None or not re.fullmatch(MODEL_NAME_RE, machine)
            or not re.fullmatch(HCS_PANE_RE, successor)):
        return None
    try:
        timeout_ms = max(1, int(opts.get("--timeout-ms", HC_TOTAL_MS)))
        grace = max(0.0, float(opts.get("--grace", HC_GRACE_S)))
        retry = max(0.0, float(opts.get("--retry", HC_RETRY_S)))
    except ValueError:
        return None
    return machine, successor, timeout_ms, grace, retry


def _hcs_confirmed(binary: str, machine: str, successor: str) -> bool:
    """`herdr --machine <m> pane get <neu>` mit Exit 0 = Nachfolgerin bestaetigt."""
    res = _pp_quick(binary, ["--machine", machine, "pane", "get", successor], 10)
    if res is not None and res[0] == 0:
        return True
    _pp_log(f"{HCS}: Nachfolgerin {successor} auf {machine} nicht bestaetigt, "
            "nichts geschlossen")
    return False


def _hcs_call(binary: str, argv: list) -> bool:
    _pp_log(f"{HCS}: {' '.join(argv)}")
    res = _pp_quick(binary, argv, 5)
    ok = res is not None and res[0] == 0
    _pp_log(f"{HCS}: {' '.join(argv)} {'OK' if ok else 'fehlgeschlagen'}")
    return ok


def _hcs_close(binary: str, me: str) -> None:
    """Eigenen Arbeitsbereich schliessen, wenn er nur mich und meine Plan-Panes enthaelt;
    sonst den eigenen Tab unter derselben Bedingung; sonst Plan-Panes und mich einzeln.
    Fremde Panes nie (#766)."""
    own = os.environ.get("HERDR_WORKSPACE_ID", "").strip()
    panes = _pp_list(binary, own)
    if panes is None:
        _pp_log(f"{HCS}: pane list fehlgeschlagen, nichts geschlossen")
        return
    entry = next((p for p in panes if p.get("pane_id") == me), None)
    if entry is None:
        _pp_log(f"{HCS}: {me} nicht im Arbeitsbereich, nichts geschlossen")
        return
    plans = [p["pane_id"] for p in panes
             if isinstance(p.get("pane_id"), str) and p["pane_id"] != me
             and _pp_tokens(p).get("owner") == me and not p.get("agent")]
    ours = set(plans) | {me}
    if all(p.get("pane_id") in ours for p in panes):
        if _hcs_call(binary, ["workspace", "close", own]):
            _hcs_drop_own_auftrag(own)
        return
    tab = entry.get("tab_id")
    members = [p.get("pane_id") for p in panes if p.get("tab_id") == tab]
    if isinstance(tab, str) and tab and all(pid in ours for pid in members):
        _hcs_call(binary, ["tab", "close", tab])
        return
    for pid in plans + [me]:
        _hcs_call(binary, ["pane", "close", pid])


def _hcs_drop_own_auftrag(ws: str) -> None:
    """Eigene Auftragsdatei `herdr-<ws>.json` entfernen, nur mit gueltigem Vermerk `handoff`."""
    try:
        _hooks_on_path()
        import hook_utils
        key = f"herdr-{hook_utils._OWNER_KEY_RE.sub('_', ws)}"[:80]
        path = hook_utils.auftrag_path(None, key)
        if path.is_symlink() or not path.is_file():
            return
        data = json.loads(path.read_text(encoding="utf-8"))
        mark = data.get("handoff") if isinstance(data, dict) else None
        if hook_utils._normalize_handoff(mark) is None:
            _pp_log(f"{HCS}: {path.name} ohne Uebergabe-Vermerk, bleibt")
            return
        path.unlink()
        _pp_log(f"{HCS}: Auftragsdatei {path.name} entfernt")
    except Exception as exc:
        _pp_log(f"{HCS}: Auftragsdatei nicht entfernt (Fehler {type(exc).__name__})")


def run_handoff_self_cleanup(argv) -> int:
    """CLI `handoff-cleanup-self --machine <m> --successor <neu> [--timeout-ms N]
    [--grace S] [--retry S]` (#766, #706); immer 0, stumm, Log `.claude/herdr_plan_pane.log`."""
    lock = None
    try:
        parsed = _hcs_parse(argv)
        if parsed is None:
            _pp_log(f"{HCS}: ABBRUCH: ungueltige Argumente")
            return 0
        machine, successor, timeout_ms, grace, retry = parsed
        me, binary = _pane(), _binary()
        if me is None or binary is None or successor == me:
            _pp_log(f"{HCS}: ABBRUCH: kein Herdr oder Nachfolgerin = eigenes Pane")
            return 0
        path = _hc_lock(me)
        if not _hc_take_lock(path):
            _pp_log(f"{HCS}: {me} läuft bereits")
            return 0
        lock = path
        if (_hc_watch(binary, me, None, timeout_ms, grace, retry)
                and _hcs_confirmed(binary, machine, successor)):
            _hcs_close(binary, me)
    except BaseException as exc:
        _pp_log(f"{HCS}: ABBRUCH: Fehler {type(exc).__name__}")
    finally:
        if lock is not None:
            try:
                lock.unlink()
            except Exception:
                pass
    return 0


def _pp_active_name() -> "str | None":
    """Name des aktiven Workflows oder None; wirft nie."""
    try:
        _hooks_on_path()
        import workflow
        found = workflow.read_active_workflow_fast()
        return str(found[0]) if found else None
    except (Exception, SystemExit):
        return None


PP_UEBERSICHT = "Übersicht"  # workflow-Token des Plan-Fensters steuernder Sitzungen (#765)


def _pp_has_open_auftrag() -> bool:
    """Eigener Auftrag mit mindestens einem offenen Issue (#765); wirft nie."""
    try:
        _hooks_on_path()
        import hook_utils
        return bool(hook_utils.auftrag_open_issues(hook_utils.read_auftrag()))
    except Exception:
        return False


def _pp_open(args) -> None:
    """Runner (#476/#496): Sweep im eigenen Workspace, dann behalten oder oeffnen.

    #765: ohne aktiven Workflow, aber mit eigenem offenem Auftrag gilt die Sitzung
    als steuernd: ihr Fenster zeigt die Übersicht (Token `workflow=Übersicht`).
    """
    binary = _binary()
    if binary is None:
        _pp_log("plan-pane: ABBRUCH: HERDR_BIN_PATH ungueltig")
        return
    active = _pp_active_name()
    if not active and _pp_has_open_auftrag():
        active = PP_UEBERSICHT
    version = plugin_version()
    proceed, kept = _pp_sweep(binary, args.pane, active, version)
    if not proceed:
        return
    if not active:
        _pp_log("plan-pane: kein aktiver Workflow, nichts zu oeffnen")
        return
    if kept is None:
        _pp_spawn_watcher(binary, args, active, version)
        return
    pid = kept["pane_id"]
    if kept.get("label") != PP_LABEL:  # R2 F002: eigenes Pane ohne Label -> Label nachziehen
        _pp_call(binary, ["pane", "rename", pid, PP_LABEL], 3)
    if _pp_tokens(kept).get("workflow") != _clean(active):
        _pp_call(binary, ["pane", "report-metadata", pid, "--source", SOURCE,
                          "--token", f"workflow={_clean(active)}"], 3)
    # #493: Watcher folgt per --target der Basis der neuen Session (cwd-Cache)
    _pp_set_entry(_pp_store() / PP_ID_FILE, args.pane, {"pane_id": pid, "cwd": args.cwd})
    _pp_log(f"plan-pane: {pid} behalten")


PP_CLOSE_BUDGET_S = 1.0  # SessionEnd-Hooks werden nach ~1,25 s abgebrochen
PP_CLOSE_LIST_TIMEOUT_S = 0.4  # `pane list` (#818: Konstante, Tests setzen sie hoch)
PP_CLOSE_OWNS_TIMEOUT_S = 0.3  # `pane process-info`


def run_plan_pane_close() -> int:
    """SessionEnd (#496): eigenes Plan-Pane synchron schliessen; schlank, immer 0.

    Kein `config_loader`/`workflow`-Import, Pruefung nur ueber Env und Binary.
    `reason == "clear"` -> nichts tun (der SessionStart `source=clear` uebernimmt).
    """
    try:
        start = time.monotonic()
        raw = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        if isinstance(payload, dict) and payload.get("reason") == "clear":
            return 0
        me = os.environ.get("HERDR_PANE_ID", "").strip()
        binary = _binary()
        if os.environ.get("HERDR_ENV") != "1" or not me or binary is None:
            return 0
        workspace = os.environ.get("HERDR_WORKSPACE_ID", "").strip()
        panes = _pp_list(binary, workspace, timeout=PP_CLOSE_LIST_TIMEOUT_S) or []
        # Agent-Panes nie (#496 R1 F001); eigene ohne Label mit (R2 F002)
        own = [p for p in panes if _pp_candidate(p, me) and _pp_tokens(p).get("owner") == me
               and isinstance(p.get("pane_id"), str)]
        if not own:
            return 0
        # R2 F001: nur die Session, die Vordergrund des Panes ist; nie ein Kind-Claude
        left = PP_CLOSE_BUDGET_S - (time.monotonic() - start)
        if left <= 0.1 or not _pp_owns_pane(binary, me, min(PP_CLOSE_OWNS_TIMEOUT_S, left - 0.05)):
            return 0
        for pane in own:
            left = PP_CLOSE_BUDGET_S - (time.monotonic() - start)
            if left <= 0.05:
                break
            _pp_quick(binary, ["pane", "close", pane["pane_id"]], left)
    except BaseException:
        pass
    return 0


def run_plan_pane(argv) -> int:
    """CLI `plan-pane`: Lock, Pane oeffnen bzw. wiederverwenden; immer 0."""
    lock = None
    try:
        parser = argparse.ArgumentParser(prog="herdr_bridge.py plan-pane")
        parser.add_argument("--pane", required=True)
        parser.add_argument("--cwd", required=True)
        parser.add_argument("--ratio", type=float, default=PP_DEFAULTS["ratio"])
        parser.add_argument("--delay", type=float, default=0.5)
        try:
            args = parser.parse_args(argv)
        except SystemExit:
            _pp_log("plan-pane: ABBRUCH: ungueltige Argumente")
            return 0
        path = _pp_pane_lock(args.pane)
        if not _pp_take_pane_lock(path):
            _pp_log("plan-pane: läuft bereits")
            return 0
        lock = path
        _pp_open(args)
    except Exception as exc:
        _pp_log(f"plan-pane: ABBRUCH: Fehler {type(exc).__name__}")
    finally:
        if lock is not None:
            _pp_release_lock(lock)
    return 0


if __name__ == "__main__":
    # Nur `plan-pane`, `plan-pane-close`, `handoff-cleanup` (#694) und
    # `handoff-cleanup-self` (#766); jeder andere
    # Modus (auch entfernte aus alten Registrierungen) endet still mit Exit 0 (#663)
    try:
        if len(sys.argv) > 1 and sys.argv[1] == "plan-pane":
            run_plan_pane(sys.argv[2:])
        elif len(sys.argv) > 1 and sys.argv[1] == "plan-pane-close":
            run_plan_pane_close()
        elif len(sys.argv) > 1 and sys.argv[1] == "handoff-cleanup":
            run_handoff_cleanup(sys.argv[2:])
        elif len(sys.argv) > 1 and sys.argv[1] == HCS:  # #766
            run_handoff_self_cleanup(sys.argv[2:])
    except BaseException:
        pass
    sys.exit(0)
