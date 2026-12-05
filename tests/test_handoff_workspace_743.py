"""Übergabe des nächsten Auftrags-Issues als eigener Arbeitsbereich in der herdr-Seitenleiste
(Issue #743, Epic #734).

Spec: docs/specs/feat-743-uebergabe-seitenleiste.md (AC-1 bis AC-18; AC-15 liegt in
tests/test_handoff_tab_694.py).

Schnittstellen, gegen die diese Tests prüfen (Spec, Implementation Details):
- `workflow.py handoff --start` im Weg herdr: zuerst `workspace create --cwd <root>
  --label <label> --env OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane> --no-focus` (Reihenfolge der
  Optionen egal), neues Pane aus `result.root_pane.pane_id`, Arbeitsbereich aus
  `result.workspace.workspace_id`; dann `pane run <neu> "exec claude <prompt>"`. Rückfall Tab
  (Log `handoff: workspace create …, Rueckfall Tab`), dann Split. Scheitert `pane run` im neuen
  Arbeitsbereich: `workspace close <neu>`, `STARTED=no`.
- `handoff --same --start` bleibt beim Tab im eigenen Arbeitsbereich.
- Runner `herdr_bridge.py handoff-cleanup <prev>`: Arbeitsbereich der Vorgängerin per
  `pane get <prev>` (`result.pane.workspace_id`); fremd und leer (nur Vorgängerin + Plan-Panes
  mit `owner=<prev>`) -> `workspace close`; danach `<root>/.claude/auftrag/herdr-<alt>.json`
  löschen, wenn sie einen Übergabe-Vermerk `handoff` trägt. `_hc_settled` prüft wiederholt
  nach, bis idle/done bleibt oder `--timeout-ms` abläuft.

Kein Netz: `herdr` ist ein Fake-Binary, das jeden Aufruf als JSON-Zeile in `FAKE_HERDR_LOG`
protokolliert und per Env gesteuert wird (Muster tests/test_handoff_tab_694.py).
"""

import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    COMMANDS_DIR, NEW_PANE, PANE, REPO_ROOT, SKILLS_DIR, WF,
    _auftrag_any, _calls, _env, _handoff, _kv, _of, _parse, _project,
)
from test_handoff_tab_694 import (  # noqa: E402
    ALERT, DONE, ENV_KEY, PLAN, PREV, PREV_TAB, SHELL, WAIT, WS, YOU, _briefs, _opt,
)
from test_feat_696_handoff_same import _full_env, _same, _wf_project  # noqa: E402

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


# --- AC-1 -------------------------------------------------------------------

def test_workspace_create_with_label_env_no_focus(tmp_path):
    """AC-1: workspace create mit cwd, Label, Env, --no-focus; dann pane run; kein Tab/Split."""
    proj = _project(tmp_path / "p")
    _briefs(proj, {548: "Seitenleiste statt Tab"})
    herdr = _fake(tmp_path / "p")
    res = _handoff(proj, "--start", env=_start_env(proj, herdr))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "HANDOFF") == "herdr", res.stdout
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert prompt, res.stdout

    calls = _calls(proj)
    creates, runs = _of(calls, "workspace create"), _of(calls, "pane run")
    assert len(creates) == 1, calls
    assert _of(calls, "tab create") == [] and _of(calls, "pane split") == [], calls
    assert len(runs) == 1, calls
    ws = creates[0]
    assert os.path.realpath(_opt(ws, "--cwd")) == os.path.realpath(proj), ws
    assert _opt(ws, "--label") == "#548 Seitenleiste statt Tab", ws
    assert _opt(ws, "--env") == f"{ENV_KEY}={PANE}", ws
    assert "--no-focus" in ws, ws
    assert calls.index(ws) < calls.index(runs[0]), calls
    run = runs[0]
    assert run[:3] == ["pane", "run", NEW_PANE], run
    assert run[3].startswith("exec claude "), run
    assert shlex.split(run[3]) == ["exec", "claude", prompt], run
    assert _of(calls, "workspace close") == [], calls


# --- AC-2 -------------------------------------------------------------------

_WS_FAILURES = {
    "exit": dict(FAKE_WS_EXIT="1"),
    "garbage": dict(FAKE_WS_OUT="kein json"),
    "no_pane": dict(FAKE_WS_OUT=json.dumps(
        {"result": {"workspace": {"workspace_id": NEW_WS}, "tab": {"tab_id": NEW_WS_TAB}}})),
    "own_pane": dict(FAKE_WS_OUT=json.dumps(
        {"result": {"workspace": {"workspace_id": NEW_WS}, "tab": {"tab_id": NEW_WS_TAB},
                    "root_pane": {"pane_id": PANE}}})),
    "own_ws": dict(FAKE_WS_OUT=json.dumps(
        {"result": {"workspace": {"workspace_id": WS}, "tab": {"tab_id": OWN_TAB},
                    "root_pane": {"pane_id": NEW_PANE}}})),
    "hang": dict(FAKE_WS_SLEEP="20"),
}


@pytest.mark.parametrize("case", sorted(_WS_FAILURES))
def test_workspace_failure_falls_back_to_tab_with_log(tmp_path, case):
    """AC-2: workspace create unbrauchbar -> Log-Zeile `Rueckfall Tab`, tab create, pane run."""
    proj = _project(tmp_path / case)
    herdr = _fake(tmp_path / case)
    res = _handoff(proj, "--start", env=_start_env(proj, herdr, **_WS_FAILURES[case]))
    assert res.returncode == 0, (case, res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (case, res.stdout, res.stderr)

    calls = _calls(proj)
    assert len(_of(calls, "workspace create")) == 1, (case, calls)
    tabs, runs = _of(calls, "tab create"), _of(calls, "pane run")
    assert len(tabs) == 1, (case, calls)
    assert _opt(tabs[0], "--workspace") == WS, (case, tabs)
    assert calls.index(_of(calls, "workspace create")[0]) < calls.index(tabs[0]), (case, calls)
    assert runs and runs[-1][:3] == ["pane", "run", NEW_PANE], (case, calls)
    assert calls.index(tabs[0]) < calls.index(runs[-1]), (case, calls)
    _never_own(calls, case)

    log = [l for l in _log_lines(proj) if "handoff: workspace create" in l]
    assert any("Rueckfall Tab" in l for l in log), (case, _log_lines(proj))

    if case == "own_pane":  # angelegt, aber unbrauchbar -> neuen Arbeitsbereich schließen
        assert _of(calls, "workspace close") == [["workspace", "close", NEW_WS]], calls
    if case == "own_ws":  # der eigene Arbeitsbereich wird nie geschlossen
        assert _of(calls, "workspace close") == [], calls


# --- AC-3 -------------------------------------------------------------------

def test_chain_workspace_tab_split(tmp_path):
    """AC-3: workspace create und tab create scheitern -> pane split mit Env, pane run."""
    proj = _project(tmp_path / "p")
    herdr = _fake(tmp_path / "p")
    res = _handoff(proj, "--start",
                   env=_start_env(proj, herdr, FAKE_WS_EXIT="1", FAKE_TAB_EXIT="1"))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)

    calls = _calls(proj)
    creates, tabs = _of(calls, "workspace create"), _of(calls, "tab create")
    splits, runs = _of(calls, "pane split"), _of(calls, "pane run")
    assert len(creates) == 1 and len(tabs) == 1 and len(splits) == 1, calls
    split = splits[0]
    assert split[:3] == ["pane", "split", PANE], split
    assert _opt(split, "--direction") == "right", split
    assert os.path.realpath(_opt(split, "--cwd")) == os.path.realpath(proj), split
    assert "--no-focus" in split, split
    assert _opt(split, "--env") == f"{ENV_KEY}={PANE}", split
    assert runs and runs[-1][:3] == ["pane", "run", NEW_PANE], calls
    order = [calls.index(creates[0]), calls.index(tabs[0]), calls.index(split),
             calls.index(runs[-1])]
    assert order == sorted(order), calls
    _never_own(calls)


# --- AC-4 -------------------------------------------------------------------

def test_pane_run_failure_closes_new_workspace(tmp_path):
    """AC-4: pane run im neuen Arbeitsbereich scheitert -> workspace close <neu>, STARTED=no."""
    proj = _project(tmp_path / "p")
    herdr = _fake(tmp_path / "p")
    res = _handoff(proj, "--start", env=_start_env(proj, herdr, FAKE_RUN_EXIT="1"))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "no", (res.stdout, res.stderr)
    reason = _kv(lines, "REASON")
    assert reason and reason.strip(), res.stdout

    calls = _calls(proj)
    assert len(_of(calls, "workspace create")) == 1, calls
    runs = _of(calls, "pane run")
    assert len(runs) == 1 and runs[0][2] == NEW_PANE, calls
    closes = _of(calls, "workspace close")
    assert closes == [["workspace", "close", NEW_WS]], calls
    assert calls.index(runs[0]) < calls.index(closes[0]), calls
    assert _of(calls, "tab create") == [] and _of(calls, "pane split") == [], calls
    assert "handoff" not in _auftrag_any(proj, WS), "kein handoff-Vermerk"


# --- AC-5 -------------------------------------------------------------------

def test_never_targets_own_pane_or_workspace(tmp_path):
    """AC-5: neues Pane = eigenes Pane bzw. neuer Arbeitsbereich = eigener -> nie Ziel."""
    ws_own_pane = json.dumps({"result": {"workspace": {"workspace_id": NEW_WS},
                                         "root_pane": {"pane_id": PANE}}})
    ws_own_ws = json.dumps({"result": {"workspace": {"workspace_id": WS},
                                       "root_pane": {"pane_id": NEW_PANE}}})
    tab_own = json.dumps({"result": {"tab": {"tab_id": OWN_TAB}, "root_pane": {"pane_id": PANE}}})
    split_own = json.dumps({"result": {"pane": {"pane_id": PANE}}})
    cases = {
        "ws_own_pane": dict(FAKE_WS_OUT=ws_own_pane),
        "ws_own_ws": dict(FAKE_WS_OUT=ws_own_ws),
        "all_own": dict(FAKE_WS_OUT=ws_own_pane, FAKE_TAB_OUT=tab_own, FAKE_SPLIT_OUT=split_own),
    }
    for name, extra in cases.items():
        proj = _project(tmp_path / name)
        herdr = _fake(tmp_path / name)
        res = _handoff(proj, "--start", env=_start_env(proj, herdr, **extra))
        assert res.returncode == 0, (name, res.stdout, res.stderr)
        calls = _calls(proj)
        assert len(_of(calls, "workspace create")) == 1, (name, calls)
        _never_own(calls, name)
        assert all(c[2] not in (PANE, OWN_TAB) for c in _of(calls, "tab close")), (name, calls)
        lines, _ = _parse(res.stdout)
        if name == "all_own":
            assert _kv(lines, "STARTED") == "no", (name, res.stdout)
            assert _of(calls, "pane run") == [], (name, calls)
        else:
            assert _kv(lines, "STARTED") == "yes", (name, res.stdout)


# --- AC-6 -------------------------------------------------------------------

def test_same_start_uses_tab_not_workspace(tmp_path):
    """AC-6: --same --start -> kein workspace create, tab create im eigenen Arbeitsbereich;
    nach dem Aufräumen der Vorgängerin steht im Arbeitsbereich wieder genau ein Tab."""
    proj = _wf_project(tmp_path / "p")
    _briefs(proj, {547: "Phasenwechsel"})
    herdr = _fake(tmp_path / "p")
    res = _same(proj, "--start", env=_full_env(proj, herdr))
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    calls = _calls(proj)
    assert _of(calls, "workspace create") == [], calls
    tabs = _of(calls, "tab create")
    assert len(tabs) == 1 and _opt(tabs[0], "--workspace") == WS, calls
    assert _opt(tabs[0], "--env") == f"{ENV_KEY}={PANE}", tabs
    runs = _of(calls, "pane run")
    assert runs and runs[-1][:3] == ["pane", "run", NEW_PANE], calls

    # Nachfolgerin (NEW_PANE, Übergangs-Tab NEW_TAB) räumt die Vorgängerin (PANE) auf.
    old_tab = "w9:t1"
    world = [_entry(PANE, old_tab, WS, agent="claude"),
             _entry(PLAN, old_tab, WS, owner=PANE, label="Workflow"),
             _entry(NEW_PANE, NEW_TAB, WS, agent="claude")]
    env = _runner_env(proj, herdr, HERDR_PANE_ID=NEW_PANE, FAKE_PREV_WS=WS,
                      FAKE_PREV_TAB=old_tab, FAKE_PANES_BY_WS=_by_ws(**{WS: world}))
    before = len(_calls(proj))
    _assert_silent_ok(_runner(proj, env, prev=PANE))
    cleanup = _calls(proj)[before:]
    assert _of(cleanup, "workspace close") == [], cleanup
    closed_tabs = [c[2] for c in _of(cleanup, "tab close")]
    assert closed_tabs == [old_tab], cleanup
    remaining = {p["tab_id"] for p in world} - set(closed_tabs)
    assert remaining == {NEW_TAB}, remaining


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
    keine Auftragsdatei löschen."""
    cases = {
        "timeout": (dict(FAKE_WAIT_EXIT="1"), ("--timeout-ms", "300")),
        "still_working": (dict(FAKE_PREV_STATUS="working"), ("--timeout-ms", "600")),
        "blocked": (dict(FAKE_PREV_STATUS="blocked"), ("--timeout-ms", "600")),
        "marker_you": (dict(FAKE_SCREEN=f"x\n{YOU}\n"), ()),
        "marker_done": (dict(FAKE_SCREEN=f"x\n{DONE}\n"), ()),
        "marker_alert": (dict(FAKE_SCREEN=f"{WAIT}\n{ALERT}\n"), ()),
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
    """AC-12: ohne herdr, Cloud, inline -> kein herdr-Aufruf, Ausgabe wie 4.34.0;
    start_session ohne workspace-Argument ruft kein workspace create."""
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

    # Default workspace=False: direkter Aufruf ohne Argument -> Tab-Weg, kein workspace create
    proj = _project(tmp_path / "default")
    herdr = _fake(tmp_path / "default")
    env = _start_env(proj, herdr)
    code = ("import sys; sys.path.insert(0, %r); import herdr_bridge; "
            "print(herdr_bridge.start_session('hallo', %r, '#548'))"
            % (str(_hooks(proj)), str(proj)))
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env=env, cwd=str(proj), timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "True" in res.stdout, res.stdout
    calls = _calls(proj)
    assert _of(calls, "workspace create") == [], calls
    assert len(_of(calls, "tab create")) == 1, calls


# --- AC-13 ------------------------------------------------------------------

def test_start_prompt_still_contains_queue_add(tmp_path):
    """AC-13: Startauftrag der Nachfolgerin enthält queue add und alle #667/#694-Bausteine."""
    proj = _project(tmp_path / "p")
    herdr = _fake(tmp_path / "p")
    res = _handoff(proj, "--start", env=_start_env(proj, herdr))
    assert res.returncode == 0, (res.stdout, res.stderr)
    _, prompt = _parse(res.stdout)
    assert prompt, res.stdout
    for needle in ("#548", "00-intake", "queue add", "--autark", "PO-Punkten",
                   "AskUserQuestion", "frisch", "#667", "CONTEXT_TOKENS", "workflow.py context",
                   "#547", "Abschlusskommentar", "einem Satz"):
        assert needle in prompt, (needle, prompt)
    runs = _of(_calls(proj), "pane run")
    assert runs and shlex.split(runs[-1][3]) == ["exec", "claude", prompt], runs


# --- AC-14 ------------------------------------------------------------------

def _herdr_bullet(text: str) -> str:
    start = text.find("- `herdr`:")
    assert start >= 0, "Abschnitt zum Weg herdr fehlt"
    end = text.find("- `inline`", start)
    return text[start:end if end > 0 else start + 600]


def _start_line_block(text: str) -> str:
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if "handoff --start" in l), None)
    assert idx is not None, "Zeile zu handoff --start fehlt"
    return "\n".join(lines[idx:idx + 3])


def _assert_sidebar_text(segment: str, where: str) -> None:
    for needle in ("Seitenleiste", "Arbeitsbereich", "Tab", "Split"):
        assert needle in segment, (where, needle, segment)
    for bad in ("neuer Tab)", "im neuen Tab"):
        assert bad not in segment, (where, bad, segment)


def test_command_texts_say_workspace_and_skills_in_sync():
    """AC-14: Befehlstexte und Skills sprechen vom eigenen Eintrag in der Seitenleiste
    (Arbeitsbereich), Rückfall Tab, dann Split; sync_skills.py --check ohne Drift."""
    for path in (COMMANDS_DIR / "60-validate.md", SKILLS_DIR / "60-validate" / "SKILL.md"):
        _assert_sidebar_text(_herdr_bullet(path.read_text(encoding="utf-8")), str(path))
    for path in (COMMANDS_DIR / "80-workflow.md", SKILLS_DIR / "80-workflow" / "SKILL.md"):
        _assert_sidebar_text(_start_line_block(path.read_text(encoding="utf-8")), str(path))
    doc = (REPO_ROOT / "docs" / "befehle" / "80-workflow.md").read_text(encoding="utf-8")
    start = doc.find("### Übergabe an eine frische Sitzung")
    assert start >= 0, "Abschnitt Übergabe fehlt in docs/befehle/80-workflow.md"
    end = doc.find("`handoff --same", start)
    _assert_sidebar_text(doc[start:end if end > 0 else len(doc)], "docs/befehle/80-workflow.md")

    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, cwd=str(REPO_ROOT),
                         timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)


# --- AC-16 ------------------------------------------------------------------

def test_version_4_35_0_consistent():
    """AC-16: plugin.json, CLAUDE.md-Versionszeile und CHANGELOG auf 4.35.0; config.yaml
    unverändert."""
    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
    assert plugin.get("version") == "4.35.0", plugin.get("version")
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "**Version**: 4.35.0" in claude_md, "CLAUDE.md-Versionszeile"
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [4.35.0]" in changelog, "CHANGELOG-Eintrag 4.35.0 fehlt"

    def git(*args):
        return subprocess.run(["git", *args], capture_output=True, text=True,
                              cwd=str(REPO_ROOT), timeout=30)

    base = "HEAD"
    if git("rev-parse", "--verify", "-q", "origin/main").returncode == 0:
        mb = git("merge-base", "HEAD", "origin/main")
        if mb.returncode == 0 and mb.stdout.strip():
            base = mb.stdout.strip()
    diff = git("diff", "--name-only", base, "--", "config.yaml")
    assert diff.returncode == 0, diff.stderr
    assert diff.stdout.strip() == "", ("config.yaml geändert", diff.stdout)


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

def test_plan_pane_splits_own_pane_in_new_workspace(tmp_path):
    """AC-18: Plan-Fenster der neuen Sitzung entsteht per Split ihres eigenen Panes im neuen
    Arbeitsbereich; das der Vorgängerin verschwindet mit deren Arbeitsbereich (AC-7)."""
    me = f"{NEW_WS}:p1"
    proj = _project(tmp_path / "plan")
    herdr = _fake(tmp_path / "plan")
    world = _by_ws(**{
        NEW_WS: [_entry(me, NEW_WS_TAB, NEW_WS, agent="claude")],
        PREV_WS: [_entry(PREV, PREV_WS_TAB, PREV_WS, agent="claude"),
                  _entry(PLAN, PREV_WS_TAB, PREV_WS, owner=PREV, label="Workflow")],
    })
    env = _env(proj, herdr=herdr, HERDR_PANE_ID=me, HERDR_WORKSPACE_ID=NEW_WS,
               CLAUDE_PID="4242", FAKE_FG_PID="4242", FAKE_PANES_BY_WS=world,
               FAKE_SPLIT_ID=f"{NEW_WS}:p2")
    res = subprocess.run(
        [sys.executable, str(_hooks(proj) / "herdr_bridge.py"), "plan-pane", "--pane", me,
         "--cwd", str(proj), "--ratio", "0.75", "--delay", "0"],
        capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)
    calls = _calls(proj)
    splits = _of(calls, "pane split")
    assert len(splits) == 1, (calls, _log_lines(proj))
    assert splits[0][2] == me, splits
    lists = _of(calls, "pane list")
    assert lists and all(_opt(c, "--workspace") == NEW_WS for c in lists), calls
    assert all(c[2] not in (PREV, PLAN) for c in _of(calls, "pane split")), calls
    assert _of(calls, "pane close") == [] and _of(calls, "workspace close") == [], calls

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
