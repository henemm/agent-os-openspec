"""Übergabe des nächsten Auftrags-Issues als eigener Arbeitsbereich in der herdr-Seitenleiste
(Issue #743, Epic #734).

Spec: docs/specs/feat-743-uebergabe-seitenleiste.md (AC-1 bis AC-18; AC-15 liegt in
tests/test_handoff_tab_694.py).

Schnittstellen, gegen die diese Tests prüfen (Spec, Implementation Details):
- `workflow.py handoff --start` startet seit #1385 nur noch über die neue Herdr-App
  (Stub aus tests/test_herdr_app_uebergabe_1116.py); die Tests zum entfernten Startweg des
  alten herdr (workspace create, Rückfall Tab, dann Split) sind mit ihm entfallen.
- Runner `herdr_bridge.py handoff-cleanup <prev>`: Arbeitsbereich der Vorgängerin per
  `pane get <prev>` (`result.pane.workspace_id`); fremd und leer (nur Vorgängerin + Plan-Panes
  mit `owner=<prev>`) -> `workspace close`; danach `<root>/.claude/auftrag/herdr-<alt>.json`
  löschen, wenn sie einen Übergabe-Vermerk `handoff` trägt. `_hc_settled` prüft wiederholt
  nach, bis idle/done bleibt oder `--timeout-ms` abläuft.

Kein Netz: `herdr` ist ein Fake-Binary, das jeden Aufruf als JSON-Zeile in `FAKE_HERDR_LOG`
protokolliert und per Env gesteuert wird (Muster tests/test_handoff_tab_694.py).
"""

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    COMMANDS_DIR, NEW_PANE, PANE, REPO_ROOT, SKILLS_DIR, WF,
    _calls, _env, _handoff, _kv, _of, _parse, _project,
)
from test_handoff_tab_694 import (  # noqa: E402
    ALERT, DONE, PLAN, PREV, PREV_TAB, SHELL, WAIT, WS, YOU,
)

NEW_WS = "w10"
NEW_WS_TAB = "w10:t1"
PREV_WS = "w5"
PREV_WS_TAB = "w5:t1"
NEW_TAB = "w9:t2"
OWN_TAB = "w9:t3"
OTHER = "pane-other-session"
VALID_MARK = {"issue": 548, "mode": "herdr", "at": "2026-12-05T10:00:00Z"}

FAKE_HERDR = """#!{py}
import json, os, sys, time
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
kind = args[:2]
def code(name):
    return int(os.environ.get(name, "0"))
if kind == ["workspace", "create"]:
    time.sleep(float(os.environ.get("FAKE_WS_SLEEP", "0")))
    out = os.environ.get("FAKE_WS_OUT") or json.dumps({{"result": {{
        "type": "workspace_created",
        "workspace": {{"workspace_id": "{new_ws}", "label": "x"}},
        "tab": {{"tab_id": "{new_ws_tab}"}},
        "root_pane": {{"pane_id": "{new}", "workspace_id": "{new_ws}"}}}}}})
    print(out)
    sys.exit(code("FAKE_WS_EXIT"))
if kind == ["workspace", "close"]:
    print(json.dumps({{"result": {{"type": "ok"}}}}))
    sys.exit(code("FAKE_WSCLOSE_EXIT"))
if kind == ["tab", "create"]:
    out = os.environ.get("FAKE_TAB_OUT") or json.dumps(
        {{"result": {{"tab": {{"tab_id": "{new_tab}"}}, "root_pane": {{"pane_id": "{new}"}}}}}})
    print(out)
    sys.exit(code("FAKE_TAB_EXIT"))
if kind == ["pane", "split"]:
    out = os.environ.get("FAKE_SPLIT_OUT") or json.dumps(
        {{"result": {{"pane": {{"pane_id": os.environ.get("FAKE_SPLIT_ID", "{new}")}}}}}})
    print(out)
    sys.exit(code("FAKE_SPLIT_EXIT"))
if kind == ["pane", "run"]:
    sys.exit(code("FAKE_RUN_EXIT"))
if kind == ["agent", "wait"]:
    sys.exit(code("FAKE_WAIT_EXIT"))
if kind == ["pane", "get"]:
    pid = args[2] if len(args) > 2 else ""
    status = os.environ.get("FAKE_PREV_STATUS", "idle")
    seq = os.environ.get("FAKE_STATUS_SEQ", "")
    if seq:
        items = [s for s in seq.split(",") if s]
        cpath = os.environ["FAKE_GET_COUNT"]
        try:
            n = int(open(cpath).read())
        except Exception:
            n = 0
        with open(cpath, "w") as fh:
            fh.write(str(n + 1))
        status = items[n] if n < len(items) else items[-1]
    pane = {{"pane_id": pid, "tab_id": os.environ.get("FAKE_PREV_TAB", "{prev_tab}"),
            "agent": "claude", "agent_status": status}}
    ws = os.environ.get("FAKE_PREV_WS", "{ws}")
    if ws != "-":
        pane["workspace_id"] = ws
    print(json.dumps({{"result": {{"pane": pane}}}}))
    sys.exit(0)
if kind == ["pane", "read"]:
    sys.stdout.write(os.environ.get("FAKE_SCREEN", ""))
    sys.exit(0)
if kind == ["pane", "list"]:
    ws = args[args.index("--workspace") + 1] if "--workspace" in args else None
    by_ws = json.loads(os.environ.get("FAKE_PANES_BY_WS") or "{{}}")
    panes = by_ws.get(ws, []) if ws is not None else [p for v in by_ws.values() for p in v]
    print(json.dumps({{"result": {{"panes": panes}}}}))
    sys.exit(0)
if kind == ["pane", "process-info"]:
    pid = args[args.index("--pane") + 1] if "--pane" in args else ""
    fg = int(os.environ.get("FAKE_FG_PID", "0"))
    print(json.dumps({{"result": {{"process_info": {{
        "pane_id": pid, "foreground_processes": [{{"pid": fg, "name": "claude"}}]}}}}}}))
    sys.exit(0)
sys.exit(0)
"""


# --- Helpers ---------------------------------------------------------------

def _fake(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    exe = root / "herdr-fake-743"
    exe.write_text(FAKE_HERDR.format(py=sys.executable, new=NEW_PANE, new_ws=NEW_WS,
                                     new_ws_tab=NEW_WS_TAB, new_tab=NEW_TAB,
                                     prev_tab=PREV_TAB, ws=WS))
    exe.chmod(0o755)
    return exe


def _hooks(proj: Path) -> Path:
    return proj / ".claude" / "hooks"


def _start_env(proj: Path, herdr: Path, **extra) -> dict:
    extra.setdefault("HERDR_WORKSPACE_ID", WS)
    return _env(proj, claude=True, herdr=herdr, **extra)


def _entry(pid: str, tab: str, ws: str, *, owner: str = "", label: str = "",
           agent: str = "") -> dict:
    entry = {"pane_id": pid, "tab_id": tab, "workspace_id": ws, "label": label,
             "tokens": {"owner": owner, "workflow": WF, "version": "4.34.0"} if owner else {}}
    if agent:
        entry["agent"] = agent
    return entry


def _by_ws(**spaces) -> str:
    return json.dumps(spaces)


def _foreign_world(*extra) -> str:
    """Vorgängerin + ihr Plan-Pane allein in PREV_WS; Nachfolgerin (PANE) in WS."""
    return _by_ws(**{
        PREV_WS: [_entry(PREV, PREV_WS_TAB, PREV_WS, agent="claude"),
                  _entry(PLAN, PREV_WS_TAB, PREV_WS, owner=PREV, label="Workflow"),
                  *extra],
        WS: [_entry(PANE, OWN_TAB, WS, agent="claude")],
    })


def _same_ws_world() -> str:
    """#694-Lage: Vorgängerin + Plan-Pane im Tab PREV_TAB, Nachfolgerin in OWN_TAB, alles WS."""
    return _by_ws(**{WS: [_entry(PREV, PREV_TAB, WS, agent="claude"),
                          _entry(PLAN, PREV_TAB, WS, owner=PREV, label="Workflow"),
                          _entry(PANE, OWN_TAB, WS, agent="claude")]})


def _runner_env(proj: Path, herdr: Path, **extra) -> dict:
    env = _env(proj, herdr=herdr, HERDR_WORKSPACE_ID=WS)
    env["FAKE_PREV_WS"] = PREV_WS
    env["FAKE_PANES_BY_WS"] = _foreign_world()
    env["FAKE_SCREEN"] = f"Fertig.\n\n{WAIT}\n"
    env["FAKE_GET_COUNT"] = str(proj.parent / "get.count")
    env.update(extra)
    return env


def _runner(proj: Path, env: dict, *extra: str, prev: str = PREV, timeout: float = 60):
    return subprocess.run(
        [sys.executable, str(_hooks(proj) / "herdr_bridge.py"), "handoff-cleanup", prev,
         "--grace", "0", *extra],
        capture_output=True, text=True, env=env, cwd=str(proj), timeout=timeout)


def _closes(proj: Path) -> list:
    calls = _calls(proj)
    return _of(calls, "tab close") + _of(calls, "pane close") + _of(calls, "workspace close")


def _assert_silent_ok(res, label="") -> None:
    assert res.returncode == 0, (label, res.returncode, res.stdout, res.stderr)
    assert res.stdout == "" and res.stderr == "", (label, res.stdout, res.stderr)


def _log_lines(proj: Path) -> list:
    path = proj / ".claude" / "herdr_plan_pane.log"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def _auftrag_ws_file(proj: Path, ws: str) -> Path:
    return proj / ".claude" / "auftrag" / f"herdr-{ws}.json"


def _write_auftrag_ws(proj: Path, ws: str, mark) -> Path:
    path = _auftrag_ws_file(proj, ws)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"issues": [{"n": 547, "status": "done"}, {"n": 548, "status": "open"}],
            "autark": True, "note": "", "created": "2026-12-05T10:00:00Z",
            "updated": "2026-12-05T10:00:00Z"}
    if mark is not None:
        data["handoff"] = mark
    path.write_text(json.dumps(data))
    return path


def _never_own(calls: list, label="") -> None:
    assert all(c[2] != PANE for c in _of(calls, "pane run")), (label, calls)
    assert all(c[2] != PANE for c in _of(calls, "pane close")), (label, calls)
    assert all(c[2] != WS for c in _of(calls, "workspace close")), (label, calls)


# --- AC-7 -------------------------------------------------------------------

def test_cleanup_closes_foreign_empty_workspace(tmp_path):
    """AC-7: Vorgängerin allein (+ Plan-Pane) in fremdem Arbeitsbereich -> workspace close."""
    for status in ("idle", "done"):
        proj = _project(tmp_path / status)
        herdr = _fake(tmp_path / status)
        res = _runner(proj, _runner_env(proj, herdr, FAKE_PREV_STATUS=status))
        _assert_silent_ok(res, status)
        calls = _calls(proj)
        assert [c[2] for c in _of(calls, "pane get")][:1] == [PREV], (status, calls)
        assert _of(calls, "workspace close") == [["workspace", "close", PREV_WS]], (status, calls)
        assert _of(calls, "pane close") == [] and _of(calls, "tab close") == [], (status, calls)
        _never_own(calls, status)


# --- AC-8 -------------------------------------------------------------------

def test_cleanup_keeps_workspace_with_other_sessions(tmp_path):
    """AC-8: fremder Arbeitsbereich mit weiterem Pane -> kein workspace close, nur Vorgängerin
    und ihre Plan-Panes einzeln per pane close."""
    cases = {
        "shell": _entry(SHELL, PREV_WS_TAB, PREV_WS),
        "other_session": _entry(OTHER, "w5:t2", PREV_WS, agent="claude"),
        "foreign_plan": _entry("pane-otherplan", PREV_WS_TAB, PREV_WS, owner="pane-x",
                               label="Workflow"),
    }
    for name, extra in cases.items():
        proj = _project(tmp_path / name)
        herdr = _fake(tmp_path / name)
        res = _runner(proj, _runner_env(proj, herdr, FAKE_PANES_BY_WS=_foreign_world(extra)))
        _assert_silent_ok(res, name)
        calls = _calls(proj)
        assert _of(calls, "workspace close") == [], (name, calls)
        assert _of(calls, "tab close") == [], (name, calls)
        closed = sorted(c[2] for c in _of(calls, "pane close"))
        assert closed == sorted([PREV, PLAN]), (name, calls)


# --- AC-9 -------------------------------------------------------------------

def test_cleanup_same_workspace_unchanged(tmp_path):
    """AC-9: gleicher Arbeitsbereich oder pane get ohne workspace_id -> Verhalten wie #694."""
    shared = _by_ws(**{WS: [_entry(PREV, PREV_TAB, WS, agent="claude"),
                            _entry(PLAN, PREV_TAB, WS, owner=PREV, label="Workflow"),
                            _entry(SHELL, PREV_TAB, WS),
                            _entry(PANE, OWN_TAB, WS, agent="claude")]})
    cases = {
        "same_ws_pure_tab": (dict(FAKE_PREV_WS=WS, FAKE_PANES_BY_WS=_same_ws_world()), "tab"),
        "no_ws_pure_tab": (dict(FAKE_PREV_WS="-", FAKE_PANES_BY_WS=_same_ws_world()), "tab"),
        "same_ws_shared_tab": (dict(FAKE_PREV_WS=WS, FAKE_PANES_BY_WS=shared), "panes"),
    }
    for name, (extra, expect) in cases.items():
        proj = _project(tmp_path / name)
        herdr = _fake(tmp_path / name)
        res = _runner(proj, _runner_env(proj, herdr, **extra))
        _assert_silent_ok(res, name)
        calls = _calls(proj)
        assert _of(calls, "workspace close") == [], (name, calls)
        if expect == "tab":
            assert _of(calls, "tab close") == [["tab", "close", PREV_TAB]], (name, calls)
            assert _of(calls, "pane close") == [], (name, calls)
        else:
            assert _of(calls, "tab close") == [], (name, calls)
            assert sorted(c[2] for c in _of(calls, "pane close")) == sorted([PREV, PLAN]), \
                (name, calls)
        _never_own(calls, name)


# --- AC-10 ------------------------------------------------------------------

def test_auftrag_file_removed_only_with_handoff_marker(tmp_path):
    """AC-10: nach erfolgreichem workspace close Auftragsdatei des alten Arbeitsbereichs nur
    mit gültigem `handoff`-Vermerk löschen; sonst unangetastet, Exit 0."""
    cases = {
        "valid": (VALID_MARK, {}, "deleted"),
        "no_mark": (None, {}, "kept"),
        "invalid_mark": ("kaputt", {}, "kept"),
        "no_file": ("-", {}, "absent"),
        "close_failed": (VALID_MARK, dict(FAKE_WSCLOSE_EXIT="1"), "kept"),
    }
    for name, (mark, extra, expect) in cases.items():
        proj = _project(tmp_path / name)
        herdr = _fake(tmp_path / name)
        own = _write_auftrag_ws(proj, WS, VALID_MARK)
        own_before = own.read_bytes()
        target = _auftrag_ws_file(proj, PREV_WS)
        if mark != "-":
            _write_auftrag_ws(proj, PREV_WS, mark)
        before = target.read_bytes() if target.exists() else None

        res = _runner(proj, _runner_env(proj, herdr, **extra))
        _assert_silent_ok(res, name)
        calls = _calls(proj)
        assert _of(calls, "workspace close") == [["workspace", "close", PREV_WS]], (name, calls)
        if expect == "deleted":
            assert not target.exists(), (name, "Auftragsdatei mit Vermerk muss weg")
        elif expect == "kept":
            assert target.exists() and target.read_bytes() == before, name
        else:
            assert not target.exists(), name
        assert own.exists() and own.read_bytes() == own_before, (name, "eigene Datei unberührt")


# --- AC-11 ------------------------------------------------------------------

def test_cleanup_preconditions_unchanged(tmp_path):
    """AC-11: Vorbedingungen verletzt -> auch im fremden Arbeitsbereich nichts schließen,
    keine Auftragsdatei löschen. #706: Marken ohne Beleg beenden die Beobachtung nicht,
    deshalb auch dort eine kurze Frist."""
    short = ("--timeout-ms", "900", "--retry", "0.05")
    cases = {
        "timeout": (dict(FAKE_WAIT_EXIT="1"), ("--timeout-ms", "300")),
        "still_working": (dict(FAKE_PREV_STATUS="working"), ("--timeout-ms", "600")),
        "blocked": (dict(FAKE_PREV_STATUS="blocked"), ("--timeout-ms", "600")),
        "marker_you": (dict(FAKE_SCREEN=f"x\n{YOU}\n"), short),
        "marker_done": (dict(FAKE_SCREEN=f"x\n{DONE}\n"), short),
        "marker_alert": (dict(FAKE_SCREEN=f"{WAIT}\n{ALERT}\n"), short),
    }
    for name, (extra, args) in cases.items():
        proj = _project(tmp_path / name)
        herdr = _fake(tmp_path / name)
        target = _write_auftrag_ws(proj, PREV_WS, VALID_MARK)
        before = target.read_bytes()
        t0 = time.monotonic()
        res = _runner(proj, _runner_env(proj, herdr, **extra), *args)
        _assert_silent_ok(res, name)
        assert time.monotonic() - t0 < 30, (name, "Frist nicht eingehalten")
        assert _closes(proj) == [], (name, _calls(proj))
        assert target.exists() and target.read_bytes() == before, name


# --- AC-12 ------------------------------------------------------------------

def test_without_herdr_cloud_inline_unchanged(tmp_path):
    """AC-12: ohne herdr, Cloud, inline -> kein herdr-Aufruf, Ausgabe wie 4.34.0."""
    variants = {
        "no_herdr": (dict(claude=True), "inline"),
        "inline_no_claude": (dict(claude=False), "inline"),
        "cloud": (dict(remote=True, claude=True), "cloud"),
    }
    for name, (kw, route) in variants.items():
        proj = _project(tmp_path / name)
        herdr = _fake(tmp_path / name)
        env = _env(proj, herdr=None if name == "no_herdr" else herdr, HERDR_WORKSPACE_ID=WS,
                   **kw)
        if name == "no_herdr":
            env["FAKE_HERDR_LOG"] = str(proj.parent / "herdr.log")
            env["HERDR_BIN_PATH"] = str(herdr)
        res = _handoff(proj, "--start", env=env)
        assert res.returncode == 0, (name, res.stdout, res.stderr)
        lines, prompt = _parse(res.stdout)
        expected = [f"HANDOFF={route}", "NEXT=548"]
        if route == "cloud":
            expected.append("REPO_URL=none")
        expected += ["STARTED=no", f"REASON=Weg {route}"]
        assert lines == expected, (name, res.stdout)
        assert prompt and "#548" in prompt, (name, res.stdout)
        assert _calls(proj) == [], (name, _calls(proj))


# --- AC-13 ------------------------------------------------------------------

def test_start_prompt_still_contains_queue_add(tmp_path):
    """AC-13 (#1385: Start ueber die neue Herdr-App): Startauftrag der Nachfolgerin enthaelt
    queue add und alle #667/#694-Bausteine und steht unveraendert im Startbefehl."""
    from test_herdr_app_uebergabe_1116 import App  # noqa: PLC0415
    app = App(tmp_path / "p", phase="phase8_complete")
    res = _handoff(app.proj, "--start", env=app.umwelt())
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert prompt, res.stdout
    for needle in ("#548", "00-intake", "queue add", "--autark", "PO-Punkten",
                   "AskUserQuestion", "frisch", "#667", "CONTEXT_TOKENS", "workflow.py context",
                   "#547", "Abschlusskommentar", "einem Satz"):
        assert needle in prompt, (needle, prompt)
    starts = app.calls("herdr-app")
    assert len(starts) == 1, app.calls()
    argv = json.loads(starts[0][3])["argv"]
    assert argv[argv.index("claude"):] == ["claude", prompt], argv


# --- AC-14 ------------------------------------------------------------------

def test_command_texts_say_workspace_and_skills_in_sync():
    """AC-14, #825 reduziert auf Schnittstellen: die Befehlstexte nennen `handoff --start`
    bzw. `handoff --same`; sync_skills.py --check ohne Drift. Das Arbeitsbereich-Verhalten
    (Seitenleiste, Rückfall Tab, dann Split) belegen die herdr-Fake-Tests dieser Datei."""
    for path in (COMMANDS_DIR / "60-validate.md", SKILLS_DIR / "60-validate" / "SKILL.md"):
        assert "handoff --start" in path.read_text(encoding="utf-8"), str(path)
    for path in (COMMANDS_DIR / "80-workflow.md", SKILLS_DIR / "80-workflow" / "SKILL.md"):
        text = path.read_text(encoding="utf-8")
        for needle in ("handoff --start", "handoff --same"):
            assert needle in text, (str(path), needle)
    doc = (REPO_ROOT / "docs" / "befehle" / "80-workflow.md").read_text(encoding="utf-8")
    assert "handoff --same" in doc, "docs/befehle/80-workflow.md nennt `handoff --same` nicht"

    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, cwd=str(REPO_ROOT),
                         timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)


# --- AC-16 ------------------------------------------------------------------

def test_changelog_mentions_743():
    """AC-16: CHANGELOG nennt #743 (#817: ohne Versionsabschnitt; Versionen prueft
    zentral tests/test_readme_version_195.py)."""
    from _changelog import assert_changelog_mentions  # #817: lokal, Datei sonst unberuehrt
    assert_changelog_mentions(743)


# --- AC-17 ------------------------------------------------------------------

def test_cleanup_rechecks_until_settled_or_deadline(tmp_path):
    """AC-17: pane get erst working, dann idle -> wiederholt nachprüfen und schließen;
    dauerhaft working bis zur Frist -> nichts schließen, Log-Zeile, Exit 0."""
    cases = {
        "same_ws": (dict(FAKE_PREV_WS=WS, FAKE_PANES_BY_WS=_same_ws_world()),
                    ["tab", "close", PREV_TAB], "tab close"),
        "foreign_ws": (dict(), ["workspace", "close", PREV_WS], "workspace close"),
    }
    for name, (extra, expected, kind) in cases.items():
        proj = _project(tmp_path / name)
        herdr = _fake(tmp_path / name)
        env = _runner_env(proj, herdr, FAKE_STATUS_SEQ="working,idle", **extra)
        res = _runner(proj, env, "--timeout-ms", "20000")
        _assert_silent_ok(res, name)
        calls = _calls(proj)
        assert len(_of(calls, "agent wait")) >= 2, (name, "keine wiederholte Prüfung", calls)
        assert len(_of(calls, "pane get")) >= 2, (name, calls)
        assert _of(calls, kind) == [expected], (name, calls)
        _never_own(calls, name)

    # dauerhaft working: Frist (verkürzt) läuft ab, nichts geschlossen
    proj = _project(tmp_path / "deadline")
    herdr = _fake(tmp_path / "deadline")
    t0 = time.monotonic()
    res = _runner(proj, _runner_env(proj, herdr, FAKE_PREV_STATUS="working"),
                  "--timeout-ms", "800")
    elapsed = time.monotonic() - t0
    _assert_silent_ok(res, "deadline")
    assert elapsed < 30, elapsed
    assert _closes(proj) == [], _calls(proj)
    assert any("handoff-cleanup" in l and PREV in l for l in _log_lines(proj)), _log_lines(proj)


# --- AC-18 ------------------------------------------------------------------

def test_plan_pane_of_predecessor_goes_with_its_workspace(tmp_path):
    """AC-18 (#1383: der Plan-Pane-Split der neuen Sitzung ist entfernt): ein noch offenes
    Plan-Fenster der Vorgängerin verschwindet mit deren Arbeitsbereich (AC-7)."""
    me = f"{NEW_WS}:p1"
    world = _by_ws(**{
        NEW_WS: [_entry(me, NEW_WS_TAB, NEW_WS, agent="claude")],
        PREV_WS: [_entry(PREV, PREV_WS_TAB, PREV_WS, agent="claude"),
                  _entry(PLAN, PREV_WS_TAB, PREV_WS, owner=PREV, label="Workflow")],
    })

    # Aufräumen durch die Nachfolgerin: Plan-Fenster der Vorgängerin geht mit ihrem Arbeitsbereich
    proj = _project(tmp_path / "cleanup")
    herdr = _fake(tmp_path / "cleanup")
    env = _runner_env(proj, herdr, HERDR_PANE_ID=me, HERDR_WORKSPACE_ID=NEW_WS,
                      FAKE_PANES_BY_WS=world)
    _assert_silent_ok(_runner(proj, env))
    calls = _calls(proj)
    assert _of(calls, "workspace close") == [["workspace", "close", PREV_WS]], calls
    assert all(c[2] != PLAN for c in _of(calls, "pane close")), calls
    assert all(c[2] != NEW_WS for c in _of(calls, "workspace close")), calls
