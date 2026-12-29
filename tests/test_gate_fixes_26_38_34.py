"""Tests für Gate-Fixes #26, #38, #34 (Fast-Track fix-gate-bugs-26-38-34).

(#26 Rebase-Check ist mit #1712 entfernt.)
#34 — phase8_complete-Transition auch bei AMBIGUOUS + adversary_ambiguous_override erlaubt.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))


def _write_valid_dialog(root: Path, wf_name: str, verdict: str = "VERIFIED") -> None:
    """Gültiges, gestempeltes Dialog-Artefakt am Standardpfad — seit #253 zählt
    ein VERIFIED/AMBIGUOUS-Verdict bei Commit und Phase 8 nur damit."""
    from adversary_dialog import stamp_dialog_artifact
    examined = root / "src" / "examined.py"
    examined.parent.mkdir(parents=True, exist_ok=True)
    examined.write_text("VALUE = 1\n")
    art = root / "docs" / "artifacts" / wf_name / "adversary-dialog.md"
    art.parent.mkdir(parents=True, exist_ok=True)
    art.write_text(
        "# Adversary Dialog\n\n## Checkliste\n"
        f"- [x] AC-1: geprüft — Beweis: Test\n  Code reference: {examined}:1\n\n"
        "### Runde 1\n**Adversary:** Angriff\n**Implementierer:** Beweis\n\n"
        "### Runde 2\n**Adversary:** Angriff\n**Implementierer:** Beweis\n\n"
        f"VERDICT: {verdict}\n"
    )
    ok, msg = stamp_dialog_artifact(str(art))
    assert ok, msg


# --- #34: phase8_complete bei AMBIGUOUS + Override erlaubt ---

def _run_phase(env: dict, target: str, cwd: str) -> subprocess.CompletedProcess:
    full_env = dict(os.environ)
    full_env.update(env)
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "workflow.py"), "phase", target],
        capture_output=True, text=True, env=full_env, cwd=cwd,
    )


def _make_verdict_workflow(tmp_path: Path, verdict: str, with_override: bool) -> dict:
    wf_dir = tmp_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    log_dir = wf_dir / "_log"
    log_dir.mkdir(parents=True, exist_ok=True)
    data = {
        "name": "verdict-wf",
        "workflow_type": "feature",
        "current_phase": "phase7_validate",
        "context_file": "docs/context.md",
        "spec_file": "docs/specs/s.md",
        "spec_approved": True,
        "red_test_done": True,
        "adversary_verdict": verdict,
        "phase_transitions": [],
        "phase_log": [],
    }
    if with_override:
        data["adversary_ambiguous_override"] = {"reason": "test", "at": "2026-01-01T00:00:00"}
    (wf_dir / "verdict-wf.json").write_text(json.dumps(data))
    # #444 F004: Fixture-Spec existiert (Phase 8 liest sie fail-closed); Freigabe-Gates aus
    (tmp_path / "docs" / "specs").mkdir(parents=True, exist_ok=True)
    (tmp_path / "docs" / "specs" / "s.md").write_text("# Spec\n\n## Acceptance Criteria\n\n- **AC-1:** a\n")
    (tmp_path / ".claude" / "config.yaml").write_text(
        "adr_gate:\n  enabled: false\npo_briefing_gate:\n  enabled: false\n")
    # #253: gültiges Artefakt, damit allein das Verdict über den Übergang entscheidet
    _write_valid_dialog(tmp_path, "verdict-wf",
                        "AMBIGUOUS" if verdict.startswith("AMBIGUOUS") else "VERIFIED")
    return data


def _env(tmp_path):
    return {
        "CLAUDE_PROJECT_DIR": str(tmp_path),
        "OPENSPEC_ACTIVE_WORKFLOW": "verdict-wf",
    }


def test_34_ambiguous_with_override_transitions(tmp_path):
    """AMBIGUOUS + adversary_ambiguous_override → phase8_complete erlaubt (Exit 0)."""
    _make_verdict_workflow(tmp_path, "AMBIGUOUS: unklar", with_override=True)
    result = _run_phase(_env(tmp_path), "phase8_complete", cwd=str(tmp_path))
    assert result.returncode == 0, result.stderr


def test_34_ambiguous_without_override_blocks(tmp_path):
    """Gegenprobe: AMBIGUOUS ohne Override → Block mit 'Adversary verdict'."""
    _make_verdict_workflow(tmp_path, "AMBIGUOUS: unklar", with_override=False)
    result = _run_phase(_env(tmp_path), "phase8_complete", cwd=str(tmp_path))
    assert result.returncode != 0
    assert "Adversary verdict" in result.stderr


def test_34_broken_with_override_still_blocks(tmp_path):
    """Gegenprobe: BROKEN + Override → weiterhin Block (Override gilt nur für AMBIGUOUS)."""
    _make_verdict_workflow(tmp_path, "BROKEN: kaputt", with_override=True)
    result = _run_phase(_env(tmp_path), "phase8_complete", cwd=str(tmp_path))
    assert result.returncode != 0
    assert "Adversary verdict" in result.stderr


def test_34_verified_still_transitions(tmp_path):
    """Invariante: VERIFIED-Pfad unverändert → phase8_complete erlaubt."""
    _make_verdict_workflow(tmp_path, "VERIFIED", with_override=False)
    result = _run_phase(_env(tmp_path), "phase8_complete", cwd=str(tmp_path))
    assert result.returncode == 0, result.stderr
