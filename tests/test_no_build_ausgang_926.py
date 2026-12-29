"""Tests fuer Issue #926 (Teil 2): Ausgang "nichts bauen" in allen Phasen vor phase8.

ACs laut docs/specs/feat-926-no-build-ausgang.md. Hilfsfunktionen aus
tests/test_no_build_exit_424.py (hermetische Subprozess-Tests).
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_no_build_exit_424 import (  # noqa: E402
    HOOKS_DIR, REPO_ROOT, REASON, WF_NAME, _env, _make_project,
    _run_workflow, _state, workflow,
)

LATE_PHASES = ("phase6_implement", "phase6b_adversary", "phase7_validate")
ALL_PHASES = (
    "phase1_context", "phase2_analyse", "phase3_spec", "phase4_approved",
    "phase5_tdd_red",
) + LATE_PHASES


@pytest.mark.parametrize("phase", ("phase8_complete", "phase0_idle"))
def test_no_build_ab_phase8_gesperrt(tmp_path, phase):
    """AC-2: ab phase8_complete / in phase0_idle bleibt no-build gesperrt."""
    _make_project(tmp_path, phase)
    result = _run_workflow(tmp_path, ["no-build", "--reason", "x"])
    assert result.returncode == 1, f"{phase}: Exit {result.returncode}"
    assert "no_build_reason" not in _state(tmp_path)


def test_doku_widerspruchsfrei():
    """AC-6: kein "nur bis phase5" mehr bei abandon/no-build; Fusszeilen-Doku nennt no-build."""
    for rel in ("core/commands/80-workflow.md", "docs/befehle/80-workflow.md",
                "core/hooks/workflow.py", "README.md"):
        text = (REPO_ROOT / rel).read_text()
        assert not re.search(r"nur bis phase5|phase1 to phase5 only|nie ab phase6",
                             text), rel
    assert "no-build" in (REPO_ROOT / "docs/befehle/fusszeile.md").read_text()
