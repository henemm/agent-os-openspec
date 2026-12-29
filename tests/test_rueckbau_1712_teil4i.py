"""Rückbau #1712, Teil 4i: kein Umzugsskript für den alten Phasen-Zustand mehr."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_migrate_state_entfernt():
    assert not (ROOT / "core" / "hooks" / "migrate_state.py").exists()


def test_setup_nennt_keine_workflow_befehle_mehr():
    text = (ROOT / "setup.py").read_text(encoding="utf-8")
    assert "migrate_state.py" not in text
    assert "workflow.py start <name>" not in text
