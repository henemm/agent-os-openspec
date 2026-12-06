"""Einstellung `autonomy.handoff_ort` in der eingecheckten config.yaml (Issue #770).

Spec: docs/specs/fast/feat-770-handoff-ort-server.md (AC-1, AC-2).
"""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS))


def _wf():
    import workflow
    return workflow


def test_checked_in_config_has_complete_handoff_ort(monkeypatch):
    """AC-1: `_handoff_ort_cfg()` liest aus der eingecheckten config.yaml einen vollständigen Block."""
    wf = _wf()
    monkeypatch.setattr(wf, "find_project_root", lambda: ROOT)
    cfg = wf._handoff_ort_cfg()
    assert cfg is not None, "autonomy.handoff_ort fehlt oder ist unvollständig"
    assert cfg["starter"].endswith("/henemm-infra/scripts/sitzung-starten.sh")
    assert cfg["projekt"] == "agent-os-openspec"
    assert cfg["maschine"] == "iMac"


def test_missing_starter_falls_back_to_local(tmp_path, monkeypatch):
    """AC-2: fehlender Starter-Pfad -> (False, "") statt Abbruch."""
    wf = _wf()
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(wf, "_handoff_ort_cfg", lambda: {
        "starter": str(tmp_path / "fehlt.sh"), "projekt": "agent-os-openspec", "maschine": "iMac"})
    assert wf._handoff_try_remote(tmp_path, 1, {}) == (False, "")
