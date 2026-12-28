"""#1720: Umleitung in ~/.claude/openspec-kontext/ (Stand-Datei vor /clear) ist erlaubt,
andere Ziele unter ~/.claude/ bleiben blockiert."""
import json
import os
import subprocess
import sys
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "core" / "hooks" / "secret_egress_guard.py"


def _run(tmp_path: Path, command: str) -> subprocess.CompletedProcess:
    project = tmp_path / "project"
    project.mkdir(exist_ok=True)
    home = tmp_path / "home"
    (home / ".claude" / "openspec-kontext").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.pop("CLAUDE_TOOL_INPUT", None)
    env.pop("CLAUDE_TOOL_NAME", None)
    env.update(HOME=str(home), CLAUDE_PROJECT_DIR=str(project), OPENSPEC_ACTIVE_WORKFLOW="")
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                          capture_output=True, text=True, env=env, cwd=str(project))


def test_append_stand_datei_allowed(tmp_path):
    f = tmp_path / "home" / ".claude" / "openspec-kontext" / "t1nn.stand.md"
    r = _run(tmp_path, f"cat >> {f} <<'X'\nstand\nX")
    assert r.returncode == 0, r.stderr


def test_other_file_under_claude_blocked(tmp_path):
    f = tmp_path / "home" / ".claude" / "settings.json"
    r = _run(tmp_path, f"echo x > {f}")
    assert r.returncode == 2, r.stderr


def test_traversal_out_of_kontext_blocked(tmp_path):
    f = tmp_path / "home" / ".claude" / "openspec-kontext" / ".." / "settings.json"
    r = _run(tmp_path, f"echo x > {f}")
    assert r.returncode == 2, r.stderr
