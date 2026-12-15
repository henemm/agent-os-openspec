"""`--help`/`-h` hinter Unterbefehlen wirken nicht mehr (Issue #928).

Spec: docs/specs/fast/hilfe-ohne-wirkung-928.md (AC-1 bis AC-4).
Subprozess-Tests hermetisch in tmp_path.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
WF_NAME = "hilfe-wf-928"


def _commands():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return sorted(workflow.COMMANDS.keys())


@pytest.fixture
def proj(tmp_path):
    root = tmp_path / "proj"
    (root / ".git").mkdir(parents=True)
    wf_dir = root / ".claude" / "workflows"
    (wf_dir / "_archive").mkdir(parents=True)
    data = {"name": WF_NAME, "workflow_type": "feature",
            "current_phase": "phase4_approved", "spec_file": "docs/specs/x.md",
            "spec_approved": True, "test_artifacts": [], "phase_transitions": [],
            "phase_log": []}
    (wf_dir / f"{WF_NAME}.json").write_text(json.dumps(data))
    (wf_dir / ".active").symlink_to(f"{WF_NAME}.json")
    return root


def _run(root, *args):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_", "HERDR_", "GH_"))}
    env["CLAUDE_PROJECT_DIR"] = str(root)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env["HOME"] = str(root.parent / "_home")
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], cwd=root,
                          env=env, capture_output=True, text=True, timeout=60)


def _snapshot(root):
    base = root / ".claude" / "workflows"
    return {str(p.relative_to(base)): p.read_bytes()
            for p in sorted(base.rglob("*")) if p.is_file() and not p.is_symlink()}


@pytest.mark.parametrize("flag", ["--help", "-h"])
@pytest.mark.parametrize("cmd", _commands())
def test_ac1_ac4_hilfe_aendert_nichts(proj, cmd, flag):
    before = _snapshot(proj)
    r = _run(proj, cmd, flag)
    assert r.returncode == 0, r.stderr
    assert "Usage" in (r.stdout + r.stderr)
    assert _snapshot(proj) == before


@pytest.mark.parametrize("args", [("start", "--help"), ("start", "-h"), ("start", "-x")])
def test_ac2_start_legt_nichts_an(proj, args):
    before = _snapshot(proj)
    r = _run(proj, *args)
    if args[1] == "-x":
        assert r.returncode == 1
        assert "BLOCKED" in r.stderr
    else:
        assert r.returncode == 0
    assert _snapshot(proj) == before


@pytest.mark.parametrize("args", [("abandon", "--reason", "--help"), ("abandon", "-x"),
                                  ("abandon", "--reason", "-x")])
def test_ac3_abandon_bricht_nicht_ab(proj, args):
    before = _snapshot(proj)
    r = _run(proj, *args)
    if "--help" in args:
        # AC-1 hat Vorrang: main() zeigt nur Hilfe (Exit 0); entscheidend ist,
        # dass nichts abgebrochen wird.
        assert r.returncode == 0
        assert "Usage" in r.stdout
    else:
        assert r.returncode == 1
        assert "BLOCKED" in r.stderr
    assert _snapshot(proj) == before


def test_ac3_abandon_normalfall(proj):
    r = _run(proj, "abandon", "echte Begründung")
    assert r.returncode == 0, r.stderr
    archived = proj / ".claude" / "workflows" / "_archive" / f"{WF_NAME}.json"
    assert json.loads(archived.read_text())["abandon_reason"] == "echte Begründung"
