"""TDD RED — Issue #1464: Datei-Stempel gilt, wenn Ausgabe gültig und Code-Stand passt.

Spec: docs/specs/fast/fix-1464-stempel-datei-modus.md (AC-1 bis AC-5).
"""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import workflow  # noqa: E402

CMD = "pytest -q"
CODE = "c0de" * 16


@pytest.fixture
def env(tmp_path, monkeypatch):
    import adversary_dialog
    import hook_utils
    out = tmp_path / "out.txt"
    out.write_text("3 passed in 0.1s\n")
    monkeypatch.setattr(hook_utils, "find_worktree_root", lambda *a, **k: str(tmp_path))
    monkeypatch.setattr(workflow, "find_project_root", lambda *a, **k: str(tmp_path))
    monkeypatch.setattr(adversary_dialog, "change_set_hash", lambda wf: CODE)
    return out


def _stamp(out: Path, **over) -> dict:
    stamp = {"source": "file", "output_path": str(out), "valid": True,
             "output_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
             "code_sha256": CODE}
    stamp.update(over)
    return stamp


def test_ac1_valid_file_stamp_is_ok(env):
    assert workflow._stamp_reason(_stamp(env), CMD, {}) is None


def test_ac2_code_changed_is_stale(env, monkeypatch):
    import adversary_dialog
    monkeypatch.setattr(adversary_dialog, "change_set_hash", lambda wf: "other")
    reason = workflow._stamp_reason(_stamp(env), CMD, {})
    assert reason and "Code" in reason


def test_ac3_stamp_without_valid_stays_stale(env):
    stamp = _stamp(env)
    del stamp["valid"]
    assert "Datei-Modus zählt nicht" in workflow._stamp_reason(stamp, CMD, {})


def test_ac4_require_run_rejects_file_stamp(env, monkeypatch):
    monkeypatch.setattr(workflow, "_qa_gate_section", lambda: {"require_run": True})
    assert "Datei-Modus zählt nicht" in workflow._stamp_reason(_stamp(env), CMD, {})


def test_ac5_file_mode_writes_valid_and_code_sha(tmp_path):
    root = tmp_path / "proj"
    (root / ".git").mkdir(parents=True)
    (root / ".claude" / "workflows").mkdir(parents=True)
    (root / ".claude" / "active_workflow").write_text("wf\n")
    state = root / ".claude" / "workflows" / "wf.json"
    state.write_text(json.dumps({"name": "wf", "workflow_type": "feature",
                                 "current_phase": "phase6_implement",
                                 "test_artifacts": [], "phase_log": []}))
    out = root / "out.txt"
    out.write_text("============================= test session starts ==============================\n"
                   "collected 3 items\n\ntests/test_x.py ...                                 [100%]\n\n"
                   "============================== 3 passed in 0.1s ===============================\n")
    e ={k: v for k, v in os.environ.items()
         if k not in ("OPENSPEC_ACTIVE_WORKFLOW", "PYTHONPATH") and not k.startswith("GIT_")}
    e["CLAUDE_PROJECT_DIR"] = str(root)
    subprocess.run([sys.executable, str(HOOKS_DIR / "qa_gate.py"), str(out),
                    "--infra", "--no-visual", "x"],
                   capture_output=True, text=True, cwd=str(root), env=e,
                   stdin=subprocess.DEVNULL, timeout=60)
    stamp = json.loads(state.read_text()).get("qa_run_stamp")
    assert stamp and stamp.get("source") == "file"
    assert stamp.get("valid") is True
    assert "code_sha256" in stamp
