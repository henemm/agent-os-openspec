"""Rückbau #1712, Teil 4h: Hooks lösen keinen aktiven Workflow mehr auf.

- hook_utils bietet resolve_active_workflow/get_active_workflow_name nicht mehr an.
- post_bash schreibt bei einer pytest-Ausgabe kein last_test_run in den Workflow-State.
- Die Override-Phrase legt das Token unter "__global__" an, auch wenn ein
  Workflow als aktiv markiert ist.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"
WF = "demo-workflow"


def _project(tmp_path: Path) -> Path:
    claude = tmp_path / ".claude"
    (claude / "workflows").mkdir(parents=True)
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps(
        {"name": WF, "phase": "phase6_implement"}))
    (claude / "active_workflow").write_text(WF)
    return tmp_path


def _env(project: Path) -> dict:
    env = dict(os.environ)
    for key in ("CLAUDE_TOOL_INPUT", "OPENSPEC_FRAMEWORK"):
        env.pop(key, None)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    return env


def _run(hook: str, project: Path, payload: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOKS / hook)], input=json.dumps(payload),
        capture_output=True, text=True, env=_env(project), cwd=str(project),
        timeout=60,
    )


def test_hook_utils_ohne_workflow_aufloesung():
    sys.path.insert(0, str(HOOKS))
    try:
        import hook_utils
    finally:
        sys.path.remove(str(HOOKS))
    for name in ("resolve_active_workflow", "get_active_workflow_name"):
        assert not hasattr(hook_utils, name), name


def test_post_bash_schreibt_kein_last_test_run(tmp_path):
    project = _project(tmp_path)
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": "python -m pytest tests"},
        "tool_response": {"stdout": "===== 12 passed in 0.50s =====", "stderr": ""},
    }
    res = _run("post_bash.py", project, payload)
    assert res.returncode == 0, res.stderr
    state = json.loads((project / ".claude" / "workflows" / f"{WF}.json").read_text())
    assert "last_test_run" not in state


def test_override_legt_global_an_trotz_aktivem_workflow(tmp_path):
    project = _project(tmp_path)
    res = _run("phase_listener.py", project, {"prompt": "override"})
    assert res.returncode == 0, res.stderr
    tokens = json.loads(
        (project / ".claude" / "user_override_token.json").read_text())["tokens"]
    assert list(tokens) == ["__global__"]
