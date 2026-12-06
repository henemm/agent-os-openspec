"""Phasen-Uebergabe als eigener Arbeitsbereich, kein doppelter Start (Issue #763).

Spec: docs/specs/fast/fix-763-uebergabe-arbeitsbereich.md

- `workflow.py handoff --same --start` startet die frische Sitzung per `workspace create`
  (eigener Eintrag in der herdr-Seitenleiste), Rueckfall Tab, dann Split.
- Drei Uebergaben hintereinander mit Aufraeumen -> am Ende genau ein Arbeitsbereich mit
  einem Tab und einer Sitzung.
- Zweiter Aufruf fuer dieselbe Phase -> `already`, kein zweiter `workspace create`.
- Doppelstart-Schutz: kommt der Bash-Aufruf von `workflow.py chain` bzw.
  `workflow.py handoff ... --start` aus einem Teilagenten (Hook-Eingabe traegt `agent_id`),
  blockt die Bash-Pruefung ihn (Exit 2, Meldung mit `STARTED=no`, `REASON=Teilagent`);
  ohne `agent_id` bleibt alles wie bisher (fail-open).

Kein Netz: `herdr` ist das Fake-Binary aus tests/test_handoff_workspace_743.py.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import HOOKS_DIR, NEW_PANE, PANE, _calls, _kv, _of, _parse  # noqa: E402
from test_handoff_tab_694 import ENV_KEY, PLAN, WS, _briefs, _opt  # noqa: E402
from test_feat_696_handoff_same import _full_env, _same, _wf_project  # noqa: E402
from test_handoff_workspace_743 import (  # noqa: E402
    _assert_silent_ok, _by_ws, _entry, _fake, _log_lines, _runner, _runner_env,
)

BASH_GATE = HOOKS_DIR / "bash_gate.py"


def _ws_out(ws: str, pane: str) -> str:
    return json.dumps({"result": {"type": "workspace_created",
                                  "workspace": {"workspace_id": ws, "label": "x"},
                                  "tab": {"tab_id": f"{ws}:t1"},
                                  "root_pane": {"pane_id": pane, "workspace_id": ws}}})


# --- Drei Uebergaben -> ein Arbeitsbereich ---------------------------------

def test_three_same_handoffs_leave_one_workspace(tmp_path):
    """Drei `handoff --same --start` -> je ein workspace create, kein tab create; nach drei
    Aufraeum-Laeufen bleibt genau ein Arbeitsbereich mit einem Tab und einer Sitzung."""
    proj = _wf_project(tmp_path / "p")
    _briefs(proj, {547: "Phasenwechsel"})
    herdr = _fake(tmp_path / "p")

    panes = [PANE, "pane-s1", "pane-s2", "pane-s3"]
    spaces = [WS, "w21", "w22", "w23"]
    world = {WS: [_entry(PANE, f"{WS}:t1", WS, agent="claude"),
                  _entry(PLAN, f"{WS}:t1", WS, owner=PANE, label="Workflow")]}

    for i in range(3):
        me, my_ws, new, new_ws = panes[i], spaces[i], panes[i + 1], spaces[i + 1]
        before = len(_calls(proj))
        env = _full_env(proj, herdr, HERDR_PANE_ID=me, HERDR_WORKSPACE_ID=my_ws,
                        FAKE_WS_OUT=_ws_out(new_ws, new))
        res = _same(proj, "--start", env=env)
        assert res.returncode == 0, (i, res.stdout, res.stderr)
        assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (i, res.stdout, res.stderr)
        step = _calls(proj)[before:]
        creates = _of(step, "workspace create")
        assert len(creates) == 1, (i, step)
        assert _opt(creates[0], "--label") == "#547 Phasenwechsel", creates
        assert _opt(creates[0], "--env") == f"{ENV_KEY}={me}", creates
        assert _of(step, "tab create") == [] and _of(step, "pane split") == [], (i, step)
        runs = _of(step, "pane run")
        assert runs and runs[-1][:3] == ["pane", "run", new], (i, step)
        world[new_ws] = [_entry(new, f"{new_ws}:t1", new_ws, agent="claude")]

        # Nachfolgerin raeumt die Vorgaengerin auf.
        before = len(_calls(proj))
        renv = _runner_env(proj, herdr, HERDR_PANE_ID=new, HERDR_WORKSPACE_ID=new_ws,
                           FAKE_PREV_WS=my_ws, FAKE_PREV_TAB=f"{my_ws}:t1",
                           FAKE_PANES_BY_WS=_by_ws(**world))
        _assert_silent_ok(_runner(proj, renv, prev=me), i)
        cleanup = _calls(proj)[before:]
        closed = [c[2] for c in _of(cleanup, "workspace close")]
        assert closed == [my_ws], (i, cleanup)
        assert new_ws not in closed, (i, cleanup)
        for ws in closed:
            world.pop(ws, None)

    assert list(world) == [spaces[3]], world
    only = world[spaces[3]]
    assert len({p["tab_id"] for p in only}) == 1, only
    assert [p["pane_id"] for p in only if p.get("agent")] == [panes[3]], only


# --- Rueckfall ----------------------------------------------------------------

def test_same_start_workspace_failure_falls_back(tmp_path):
    """workspace create scheitert -> Tab (Log `Rueckfall Tab`); scheitert auch der Tab -> Split."""
    proj = _wf_project(tmp_path / "tab")
    herdr = _fake(tmp_path / "tab")
    res = _same(proj, "--start", env=_full_env(proj, herdr, FAKE_WS_EXIT="1"))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)
    calls = _calls(proj)
    tabs = _of(calls, "tab create")
    assert len(_of(calls, "workspace create")) == 1 and len(tabs) == 1, calls
    assert _opt(tabs[0], "--workspace") == WS, tabs
    assert calls.index(_of(calls, "workspace create")[0]) < calls.index(tabs[0]), calls
    assert any("handoff: workspace create" in l and "Rueckfall Tab" in l
               for l in _log_lines(proj)), _log_lines(proj)

    proj = _wf_project(tmp_path / "split")
    herdr = _fake(tmp_path / "split")
    res = _same(proj, "--start",
                env=_full_env(proj, herdr, FAKE_WS_EXIT="1", FAKE_TAB_EXIT="1"))
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)
    calls = _calls(proj)
    assert len(_of(calls, "workspace create")) == 1, calls
    assert len(_of(calls, "tab create")) == 1 and len(_of(calls, "pane split")) == 1, calls
    assert _of(calls, "pane run")[-1][:3] == ["pane", "run", NEW_PANE], calls


# --- already ----------------------------------------------------------------

def test_second_same_start_is_already_without_second_workspace(tmp_path):
    """Zweiter Aufruf derselben Phase aus derselben Sitzung -> already, nur ein workspace create."""
    proj = _wf_project(tmp_path / "p")
    herdr = _fake(tmp_path / "p")
    env = _full_env(proj, herdr)
    first = _same(proj, "--start", env=env)
    assert _kv(_parse(first.stdout)[0], "STARTED") == "yes", (first.stdout, first.stderr)
    second = _same(proj, "--start", env=env)
    assert _kv(_parse(second.stdout)[0], "STARTED") == "already", second.stdout
    calls = _calls(proj)
    assert len(_of(calls, "workspace create")) == 1, calls
    assert _of(calls, "tab create") == [], calls


# --- Teilagent ----------------------------------------------------------------

def _gate(command: str, project_dir: Path, agent_id: "str | None"):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("OPENSPEC_") and k != "CLAUDE_TOOL_INPUT"}
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    payload = {"session_id": "s-763", "hook_event_name": "PreToolUse", "tool_name": "Bash",
               "tool_input": {"command": command}, "cwd": str(project_dir)}
    if agent_id is not None:
        payload["agent_id"] = agent_id
        payload["agent_type"] = "developer-agent"
    return subprocess.run([sys.executable, str(BASH_GATE)], input=json.dumps(payload),
                          cwd=str(project_dir), env=env, capture_output=True, text=True,
                          timeout=60)


def _sandbox(tmp_path: Path) -> Path:
    (tmp_path / ".claude").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".git").mkdir(exist_ok=True)
    return tmp_path


STARTING = [
    "python3 .claude/hooks/workflow.py chain /50-implement",
    "python3 /x/core/hooks/workflow.py handoff --same --start",
    "python3 core/hooks/workflow.py handoff --start",
    "cd /tmp && python3 .claude/hooks/workflow.py chain /60-validate",
]


@pytest.mark.parametrize("command", STARTING)
def test_subagent_chain_or_handoff_start_starts_nothing(tmp_path, command):
    """Teilagent (agent_id) -> chain/handoff --start wird geblockt: STARTED=no, REASON=Teilagent."""
    res = _gate(command, _sandbox(tmp_path), agent_id="agent-abc")
    assert res.returncode == 2, (res.returncode, res.stdout, res.stderr)
    assert "Teilagent" in res.stderr, res.stderr
    assert "Teilagenten starten keine Sitzungen" in res.stderr, res.stderr


@pytest.mark.parametrize("command", STARTING)
def test_main_session_chain_or_handoff_unchanged(tmp_path, command):
    """Ohne agent_id (Hauptsitzung oder aeltere Claude-Code-Version): nicht geblockt."""
    res = _gate(command, _sandbox(tmp_path), agent_id=None)
    assert "Teilagent" not in res.stderr, res.stderr
    assert res.returncode == 0, (res.returncode, res.stdout, res.stderr)


@pytest.mark.parametrize("command", [
    "python3 .claude/hooks/workflow.py status",
    "python3 .claude/hooks/workflow.py handoff --same",
    "grep -n chain core/hooks/workflow.py",
])
def test_subagent_other_workflow_calls_allowed(tmp_path, command):
    """Teilagent: Auskunft ohne Start bleibt erlaubt."""
    res = _gate(command, _sandbox(tmp_path), agent_id="agent-abc")
    assert "Teilagent" not in res.stderr, res.stderr
    assert res.returncode == 0, (res.returncode, res.stdout, res.stderr)


# --- AC-5: Auftrag wandert mit in den neuen Arbeitsbereich -------------------

def _herdr_copy(proj: Path, ws: str, pid: str) -> Path:
    from test_sitzungs_backlog_613_610 import _session_dir  # noqa: PLC0415
    folder = _session_dir(proj)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"herdr-{ws}.json"
    path.write_text(json.dumps({
        "issues": [{"n": 547, "status": "done"}, {"n": 548, "status": "open"}],
        "autark": True, "note": "", "created": "x", "updated": "x",
        "owner": {"key": f"herdr-{ws}", "pid": pid, "boot": ""}}))
    return path


def test_orphaned_herdr_copy_is_adopted_by_new_workspace(tmp_path):
    """AC-5: Besitzer-Prozess der alten herdr-Kopie tot -> neue Sitzung uebernimmt sie."""
    from test_auftrag_551 import _cli, _env, _kv, _plain_project  # noqa: PLC0415
    proj = _plain_project(tmp_path / "p")
    _herdr_copy(proj, "w-alt", "999999999")  # Prozess beendet
    env = _env(proj, HERDR_WORKSPACE_ID="w-neu", CLAUDE_PID=str(os.getpid()))
    res = _cli(proj, "queue", env=env)
    assert _kv(res.stdout, "QUEUE") == "548", res.stdout


def test_live_herdr_copy_stays_untouched(tmp_path):
    """AC-5: Kopie mit lebendem Besitzer wird nicht uebernommen und nicht veraendert."""
    from test_auftrag_551 import _cli, _env, _kv, _plain_project  # noqa: PLC0415
    proj = _plain_project(tmp_path / "p")
    path = _herdr_copy(proj, "w-alt", str(os.getpid()))  # lebt
    before = path.read_text()
    env = _env(proj, HERDR_WORKSPACE_ID="w-neu", CLAUDE_PID=str(os.getppid()))
    res = _cli(proj, "queue", env=env)
    assert _kv(res.stdout, "QUEUE") == "none", res.stdout
    assert path.read_text() == before
