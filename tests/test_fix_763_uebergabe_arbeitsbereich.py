"""Phasen-Uebergabe als eigener Arbeitsbereich, kein doppelter Start (Issue #763).

Spec: docs/specs/fast/fix-763-uebergabe-arbeitsbereich.md

- Seit #1385 startet `workflow.py handoff --same --start` nur noch ueber die neue Herdr-App;
  die Tests zum entfernten Startweg des alten herdr (workspace create, Rueckfall Tab, Split,
  Aufraeumen ueber drei Uebergaben) sind mit ihm entfallen.
- Zweiter Aufruf fuer dieselbe Phase -> `already`, kein zweiter Start.
- Doppelstart-Schutz: kommt der Bash-Aufruf von `workflow.py chain` bzw.
  `workflow.py handoff ... --start` aus einem Teilagenten (Hook-Eingabe traegt `agent_id`),
  blockt die Bash-Pruefung ihn (Exit 2, Meldung mit `STARTED=no`, `REASON=Teilagent`);
  ohne `agent_id` bleibt alles wie bisher (fail-open).

Kein Netz: `hc`/`herdr-app` sind der Stub aus tests/test_herdr_app_uebergabe_1116.py.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import HOOKS_DIR, _handoff, _kv, _parse  # noqa: E402

BASH_GATE = HOOKS_DIR / "bash_gate.py"


# --- already ----------------------------------------------------------------

def test_second_same_start_is_already_without_second_workspace(tmp_path):
    """Zweiter Aufruf derselben Phase aus derselben Sitzung -> already, nur ein Start
    (#1385: Start ueber die neue Herdr-App)."""
    from test_herdr_app_uebergabe_1116 import _same_app  # noqa: PLC0415
    app = _same_app(tmp_path)
    env = app.umwelt()
    first = _handoff(app.proj, "--same", "--start", env=env)
    assert _kv(_parse(first.stdout)[0], "STARTED") == "yes", (first.stdout, first.stderr)
    second = _handoff(app.proj, "--same", "--start", env=env)
    assert _kv(_parse(second.stdout)[0], "STARTED") == "already", second.stdout
    assert len(app.starts()) == 1, app.calls()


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
    env = _env(proj, CLAUDE_CODE_SESSION_ID="s-neu", CLAUDE_PID=str(os.getpid()))
    res = _cli(proj, "queue", env=env)
    assert _kv(res.stdout, "QUEUE") == "548", res.stdout


def test_live_herdr_copy_stays_untouched(tmp_path):
    """AC-5: Kopie mit lebendem Besitzer wird nicht uebernommen und nicht veraendert."""
    from test_auftrag_551 import _cli, _env, _kv, _plain_project  # noqa: PLC0415
    proj = _plain_project(tmp_path / "p")
    path = _herdr_copy(proj, "w-alt", str(os.getpid()))  # lebt
    before = path.read_text()
    env = _env(proj, CLAUDE_CODE_SESSION_ID="s-neu", CLAUDE_PID=str(os.getppid()))
    res = _cli(proj, "queue", env=env)
    assert _kv(res.stdout, "QUEUE") == "none", res.stdout
    assert path.read_text() == before
