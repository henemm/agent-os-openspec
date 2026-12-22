"""Tests fuer Issue #1465: Freigabe nach Ruecksprung auf phase3_spec uebernehmen.

Ist der eingefrorene Spec-Teil (`frozen_spec_sha256`) unveraendert, gilt die alte
PO-Freigabe weiter; sonst bleibt es bei der neuen Freigabe. Hermetische
Subprozess-Tests nach Vorbild tests/test_rueckspruung_405.py.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

WF_NAME = "fix-1465-uebernahme"
REL_SPEC = "docs/specs/fix-1465.md"
REL_BRIEFING = "docs/briefings/fix-1465.md"

SPEC_BODY = (
    "# Spec fix-1465\n\n"
    "## Purpose\n\nFreigabe wird uebernommen.\n\n"
    "## Scope\n\n- Eine Datei im Modul.\n\n"
    "## Definition of Done\n\n- Fertig, wenn Uebernahme wirkt.\n\n"
    "## Acceptance Criteria\n\n"
    "- **AC-1:** Given ein Ruecksprung / When auto-approve / Then Phase 4.\n\n"
    "## Test Plan\n\n- pytest tests/test_a.py\n\n"
    "## Architektur-Entscheidung (ADR)\n\n"
    "- **ADR-Nr.:** keine\n"
    "- **Rationale:** Bestehendes Muster, keine neue Architektur.\n"
)
SPEC_MOVABLE_CHANGED = SPEC_BODY.replace("tests/test_a.py", "tests/test_b.py")
SPEC_FROZEN_CHANGED = SPEC_BODY.replace("Then Phase 4.", "Then Phase 4 und Protokoll.")

BRIEFING = (
    "# PO-Briefing: fix-1465\n\n"
    "## Was gebaut wird\n\nEine bereits gegebene Freigabe wird nach einem Ruecksprung uebernommen, wenn sich nichts Freigabepflichtiges geaendert hat.\n\n"
    "## Definition of Done\n\nFertig ist es, wenn nach einem Ruecksprung ohne inhaltliche Aenderung keine zweite Frage an den PO kommt.\n\n"
    "## Wie geprüft wird\n\nAutomatische Tests springen zurueck auf die Spec, aendern sie und rufen die Freigabe auf.\n\n"
    "## Kritische Anmerkungen\n\n- Keine kritischen Anmerkungen, der Umfang ist klein und gut abgegrenzt.\n"
)


def _env(project: Path, mode: str) -> dict:
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env.pop("OPENSPEC_FRAMEWORK", None)
    env["OPENSPEC_AUTONOMY"] = mode
    return env


def _wf(project: Path, args: list, mode: str = "auto"):
    return subprocess.run([sys.executable, str(HOOKS_DIR / "workflow.py")] + args,
                          capture_output=True, text=True, env=_env(project, mode),
                          cwd=str(project))


def _write(project: Path, rel: str, content: str) -> None:
    path = project / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


def _make_project(project: Path, phase: str, approved: bool = True) -> None:
    project.mkdir(parents=True, exist_ok=True)
    (project / ".git").mkdir(exist_ok=True)
    wf_dir = project / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    _write(project, "docs/context/fix-1465.md", "# Kontext\n")
    _write(project, REL_SPEC, SPEC_BODY)
    _write(project, REL_BRIEFING, BRIEFING)
    (wf_dir / f"{WF_NAME}.json").write_text(json.dumps({
        "name": WF_NAME, "workflow_type": "feature", "current_phase": phase,
        "context_file": "docs/context/fix-1465.md", "spec_file": REL_SPEC,
        "spec_approved": approved, "green_approved": approved, "red_test_done": True,
        "phase_transitions": [], "phase_log": [], "test_artifacts": [],
    }))
    reg = _wf(project, ["set-briefing", REL_BRIEFING])
    assert reg.returncode == 0, reg.stderr


def _state(project: Path) -> dict:
    return json.loads((project / ".claude" / "workflows" / f"{WF_NAME}.json").read_text())


def _back_and_edit(project: Path, new_spec: str, start: str = "phase6b_adversary") -> None:
    r = _wf(project, ["phase", "phase3_spec"])
    assert r.returncode == 0, r.stderr
    _write(project, REL_SPEC, new_spec)


def test_ac1_bewegliche_aenderung_uebernimmt_freigabe(tmp_path):
    _make_project(tmp_path, "phase6b_adversary")
    _back_and_edit(tmp_path, SPEC_MOVABLE_CHANGED)
    r = _wf(tmp_path, ["auto-approve"])
    assert "AUTO_APPROVE=done" in r.stdout, r.stdout + r.stderr
    data = _state(tmp_path)
    assert data["current_phase"] == "phase4_approved" and data["spec_approved"] is True


def test_ac2_eingefrorene_aenderung_verlangt_neue_freigabe(tmp_path):
    _make_project(tmp_path, "phase6b_adversary")
    _back_and_edit(tmp_path, SPEC_FROZEN_CHANGED)
    r = _wf(tmp_path, ["auto-approve"])
    assert "AUTO_APPROVE=human" in r.stdout, r.stdout
    data = _state(tmp_path)
    assert data["spec_approved"] is False and data["current_phase"] == "phase3_spec"


def test_ac3_protokoll_und_briefing_wieder_registriert(tmp_path):
    _make_project(tmp_path, "phase6b_adversary")
    _back_and_edit(tmp_path, SPEC_MOVABLE_CHANGED)
    _wf(tmp_path, ["auto-approve"])
    data = _state(tmp_path)
    last = data["approvals"][-1]
    assert last["gate"] == "spec" and "übernommen" in last["reason"]
    assert isinstance(data.get("po_briefing"), dict)
    r = _wf(tmp_path, ["phase", "phase6_implement"])
    assert r.returncode == 0, r.stderr


def test_ac4_manual_uebernimmt_ohne_zweite_frage_ohne_freigabe_nicht(tmp_path):
    _make_project(tmp_path, "phase6b_adversary")
    _back_and_edit(tmp_path, SPEC_MOVABLE_CHANGED)
    r = _wf(tmp_path, ["auto-approve"], mode="manual")
    assert "AUTO_APPROVE=done" in r.stdout, r.stdout + r.stderr
    other = tmp_path / "ohne"
    _make_project(other, "phase3_spec", approved=False)
    r2 = _wf(other, ["auto-approve"], mode="manual")
    assert "AUTO_APPROVE=human" in r2.stdout, r2.stdout
