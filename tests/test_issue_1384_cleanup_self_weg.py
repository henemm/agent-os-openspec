"""Issue #1384: altes Selbst-Schließen (`handoff-cleanup-self`) ist entfernt.

Spec: docs/specs/fast/handoff-cleanup-self-entfernen.md (AC-1 bis AC-3).
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS))


def test_bridge_has_no_self_cleanup_symbols():
    """AC-1: Symbole der alten Selbst-Aufräumung fehlen in herdr_bridge."""
    import herdr_bridge
    for name in ("start_self_cleanup", "run_handoff_self_cleanup", "HCS", "HCS_PANE_RE"):
        assert not hasattr(herdr_bridge, name), name
    assert "handoff-cleanup-self" not in (HOOKS / "herdr_bridge.py").read_text(encoding="utf-8").split("if __name__")[1]


def test_bridge_cli_old_mode_is_silent_noop():
    """AC-1: der alte Modus endet still mit Exit 0."""
    res = subprocess.run([sys.executable, str(HOOKS / "herdr_bridge.py"), "handoff-cleanup-self",
                          "--machine", "iMac", "--successor", "w1:p1"],
                         capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL)
    assert res.returncode == 0 and res.stdout == "" and res.stderr == ""


def test_workflow_has_no_self_cleanup():
    """AC-2: `_handoff_self_cleanup` und `CLEANUP=` fehlen in workflow.py."""
    import workflow
    assert not hasattr(workflow, "_handoff_self_cleanup")
    assert "CLEANUP=" not in (HOOKS / "workflow.py").read_text(encoding="utf-8")


def test_try_remote_non_macbook_falls_back_local(tmp_path, monkeypatch):
    """AC-3: anderer Ort als MacBook -> (False, ""), start_session_remote nie aufgerufen."""
    import workflow, herdr_bridge
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(workflow, "_handoff_ort_cfg", lambda: {
        "starter": "x", "projekt": "p", "maschine": "iMac", "quelle": "q"})
    monkeypatch.setattr(workflow, "_handoff_ort_query", lambda s, p: ("iMac", "/tmp"))
    called = []
    monkeypatch.setattr(herdr_bridge, "start_session_remote",
                        lambda *a, **k: called.append(1) or (True, ""), raising=False)
    assert workflow._handoff_try_remote(tmp_path, 1, {}) == (False, "")
    assert not called
