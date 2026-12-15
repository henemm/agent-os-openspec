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
    HOOKS_DIR, REPO_ROOT, REASON, WF_NAME, _env, _make_project, _run_footer_gate,
    _run_workflow, _state, workflow,
)

LATE_PHASES = ("phase6_implement", "phase6b_adversary", "phase7_validate")
ALL_PHASES = (
    "phase1_context", "phase2_analyse", "phase3_spec", "phase4_approved",
    "phase5_tdd_red",
) + LATE_PHASES


@pytest.mark.parametrize("phase", LATE_PHASES)
def test_no_build_ab_phase6_ausgang(tmp_path, phase):
    """AC-1: no-build in phase6/6b/7 -> Exit 0, Marker gesetzt, Schritt /99-reset."""
    _make_project(tmp_path, phase)
    result = _run_workflow(tmp_path, ["no-build", "--reason", REASON])
    assert result.returncode == 0, f"{phase}: {result.stderr.strip()!r}"
    data = _state(tmp_path)
    assert data.get("no_build_reason") == REASON
    assert workflow.next_step(data) == "/99-reset"


@pytest.mark.parametrize("phase", ("phase8_complete", "phase0_idle"))
def test_no_build_ab_phase8_gesperrt(tmp_path, phase):
    """AC-2: ab phase8_complete / in phase0_idle bleibt no-build gesperrt."""
    _make_project(tmp_path, phase)
    result = _run_workflow(tmp_path, ["no-build", "--reason", "x"])
    assert result.returncode == 1, f"{phase}: Exit {result.returncode}"
    assert "no_build_reason" not in _state(tmp_path)


@pytest.mark.parametrize("phase", ALL_PHASES)
def test_fusszeile_nennt_99_reset_alle_phasen(tmp_path, phase):
    """AC-3: nach no-build nennt die Fusszeile /99-reset in jeder Phase 1..7."""
    _make_project(tmp_path, phase)
    assert _run_workflow(tmp_path, ["no-build", "--reason", REASON]).returncode == 0
    assert workflow.expected_footer_command(_state(tmp_path)) == "/99-reset #424"
    gate = _run_footer_gate(tmp_path, "/99-reset #424")
    assert gate.returncode == 0, f"{phase}: {gate.stderr.strip()}"


@pytest.mark.parametrize("phase", ALL_PHASES)
def test_abandon_archiviert_alle_phasen(tmp_path, phase):
    """AC-4: no-build + abandon archiviert in jeder Phase 1..7 mit Grund."""
    wf_file = _make_project(tmp_path, phase)
    assert _run_workflow(tmp_path, ["no-build", "--reason", REASON]).returncode == 0
    result = _run_workflow(tmp_path, ["abandon", "--reason", REASON])
    assert result.returncode == 0, f"{phase}: {result.stderr.strip()}"
    archived = tmp_path / ".claude" / "workflows" / "_archive" / f"{WF_NAME}.json"
    data = json.loads(archived.read_text())
    assert data.get("status") == "abandoned"
    assert data.get("abandon_reason") == REASON
    assert not wf_file.exists()


def test_skill_gate_laesst_99_reset_durch(tmp_path):
    """AC-5: skill_gate sperrt den Skill-Aufruf 99-reset nicht (auch Plugin-Praefix)."""
    for name in ("99-reset", "agent-os-openspec:99-reset"):
        payload = {"tool_name": "Skill", "tool_input": {"skill": name, "args": "#926"}}
        res = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "skill_gate.py")],
            input=json.dumps(payload), capture_output=True, text=True,
            env=_env(tmp_path), cwd=str(tmp_path),
        )
        assert res.returncode == 0, f"{name}: {res.stderr.strip()}"


def test_doku_widerspruchsfrei():
    """AC-6: kein "nur bis phase5" mehr bei abandon/no-build; Befehls-Doku nennt no-build."""
    for rel in ("core/commands/80-workflow.md", "docs/befehle/80-workflow.md",
                "core/hooks/workflow.py", "README.md"):
        text = (REPO_ROOT / rel).read_text()
        assert not re.search(r"nur bis phase5|phase1 to phase5 only|nie ab phase6",
                             text), rel
    for name in ("10-context", "20-analyse", "30-write-spec"):
        assert "no-build" in (REPO_ROOT / f"docs/befehle/{name}.md").read_text(), name
    assert "no-build" in (REPO_ROOT / "docs/befehle/fusszeile.md").read_text()
