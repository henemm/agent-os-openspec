"""Issue #803: `workflow.py spec-check` ersetzt den Haiku-Agenten spec-validator.

Spec: docs/specs/fast/fix-803-spec-check.md

Die Strukturprüfung liegt längst als `check_spec_content` vor (dieselbe Regel
wie Freigabe- und CI-Spec-Gate). `/30-write-spec` Step 3 ruft sie jetzt über
den Unterbefehl `spec-check` auf, statt einen Agenten die Spec neu lesen zu lassen.

Testaufbau: echtes tmp-Projekt, Aufrufe als Subprozess (Muster:
tests/test_spec_content_gate_521.py). Der Platzhalter wird zur Laufzeit
zusammengesetzt (`PH`), damit diese Datei selbst keinen Marker trägt.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"

WF = "fix-803-demo"
REL_SPEC = "docs/specs/demo.md"
PH = "TO" + "DO:"

AC_OK = (
    "- **AC-1:** Given ein angemeldeter Nutzer / When er auf Senden klickt / "
    "Then erscheint eine Bestaetigung.\n"
)
TEST_PLAN = "## Test Plan\n\n- `pytest tests/test_feature.py`\n\n"


def _spec(*, test_plan: bool = True, purpose: str = "Etwas Nuetzliches fuer Nutzer.") -> str:
    return (
        "---\nentity_id: demo\ntype: feature\nstatus: draft\n---\n\n"
        "# Demo\n\n"
        f"## Purpose\n\n{purpose}\n\n"
        "## Scope\n\n- **Affected Files:** `src/app.py`\n\n"
        "## Definition of Done\n\n- [ ] Der Nutzer sieht nach dem Klick sein Ergebnis\n\n"
        f"## Acceptance Criteria\n\n{AC_OK}\n"
        + (TEST_PLAN if test_plan else "")
        + "## Architektur-Entscheidung (ADR)\n\n"
        "- **ADR-Nr.:** keine\n"
        "- **Rationale:** Reine Ergaenzung ohne Architektur-Relevanz.\n\n"
        "## Changelog\n\n- 2026-12-08: Initial\n"
    )


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    return env


def _cli(args, proj: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                          capture_output=True, text=True, env=_env(proj),
                          cwd=str(proj), timeout=60)


def _project(tmp_path: Path, spec: str) -> Path:
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    path = proj / REL_SPEC
    path.parent.mkdir(parents=True)
    path.write_text(spec)
    (proj / ".claude" / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF, "workflow_type": "feature", "current_phase": "phase3_spec",
        "spec_file": REL_SPEC, "spec_approved": False, "phase_transitions": [],
        "phase_log": [], "approvals": [],
    }))
    (proj / ".claude" / "active_workflow").write_text(WF)
    return proj


def test_complete_spec_ok(tmp_path):
    proj = _project(tmp_path, _spec())
    res = _cli(["spec-check", REL_SPEC], proj)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "SPEC_CHECK=ok" in res.stdout


def test_missing_test_plan_fails(tmp_path):
    proj = _project(tmp_path, _spec(test_plan=False))
    res = _cli(["spec-check", REL_SPEC], proj)
    assert res.returncode == 1, (res.stdout, res.stderr)
    assert "SPEC_CHECK=fail" in res.stdout
    assert any(line.startswith("- ") and "Test Plan" in line
               for line in res.stdout.splitlines()), res.stdout


def test_placeholder_fails(tmp_path):
    proj = _project(tmp_path, _spec(purpose="Etwas. " + PH + " Zielgruppe klaeren."))
    res = _cli(["spec-check", REL_SPEC], proj)
    assert res.returncode == 1, (res.stdout, res.stderr)
    assert "SPEC_CHECK=fail" in res.stdout
    assert any(line.startswith("- ") for line in res.stdout.splitlines()), res.stdout


def test_missing_file_fails(tmp_path):
    proj = _project(tmp_path, _spec())
    res = _cli(["spec-check", "docs/specs/gibt-es-nicht.md"], proj)
    assert res.returncode == 1, (res.stdout, res.stderr)
    assert "SPEC_CHECK=fail" in res.stdout


def test_without_argument_uses_active_spec_file(tmp_path):
    proj = _project(tmp_path, _spec(test_plan=False))
    res = _cli(["spec-check"], proj)
    assert res.returncode == 1, (res.stdout, res.stderr)
    assert "SPEC_CHECK=fail" in res.stdout
    assert "Test Plan" in res.stdout
    (proj / REL_SPEC).write_text(_spec())
    res = _cli(["spec-check"], proj)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "SPEC_CHECK=ok" in res.stdout


def test_command_text_uses_spec_check_not_agent():
    for rel in ("core/commands/30-write-spec.md", "skills/30-write-spec/SKILL.md"):
        text = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert 'subagent_type="spec-validator"' not in text, rel
        assert "spec-check" in text, rel
