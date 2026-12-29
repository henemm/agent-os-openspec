"""Tests fuer Issue #424: "nichts bauen" bekommt einen sauberen Ausgang.

Befund: Nach einer Analyse mit der PO-Entscheidung "nichts bauen" bleibt der
Workflow in phase2_analyse. Die Fusszeilenpruefung verlangt `/20-analyse` und
lehnt `/99-reset` ab; `abandon` existiert, ist aber nirgends verlinkt.

Loesung laut Spec: `workflow.py no-build --reason "..."` (nur phase1/phase2,
Begruendung Pflicht, Feld per set-field gesperrt) -> next_step() nennt
`/99-reset`; `/99-reset` ruft fuer solche Workflows `abandon --reason` auf.

ACs laut docs/specs/infra/fix-405-424-workflow-ausgaenge.md (AC-6 bis AC-11).
Hermetische Subprozess-Tests nach Vorlage tests/test_write_log_phases_111.py
und tests/test_footer_gate_234.py (CLAUDE_PROJECT_DIR=tmp_path, `.git` als
Verzeichnis, echte Aufrufe von workflow.py und footer_gate.py).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import workflow  # noqa: E402

WF_NAME = "fix-424-nichts-bauen"
PROMPT_ID = "42424242-0000-1111-2222-333333333333"
REASON = "Analyse ergab: Verhalten ist gewollt, nichts zu bauen"


# --- Helpers ---------------------------------------------------------------

def _env(project: Path) -> dict:
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env.pop("OPENSPEC_FRAMEWORK", None)
    return env


def _run_workflow(project: Path, args: list) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "workflow.py")] + args,
        capture_output=True, text=True, env=_env(project), cwd=str(project),
    )


def _make_project(project: Path, phase: str = "phase2_analyse") -> Path:
    """Main-Repo (.git als Verzeichnis) mit aktivem Workflow ohne Spec."""
    project.mkdir(parents=True, exist_ok=True)
    (project / ".git").mkdir(exist_ok=True)
    wf_dir = project / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    data = {
        "name": WF_NAME,
        "workflow_type": "feature",
        "current_phase": phase,
        "context_file": "docs/context/fix-424.md",
        "spec_approved": False,
        "phase_transitions": [],
        "phase_log": [],
        "test_artifacts": [],
    }
    if phase == "phase3_spec":
        data["spec_file"] = "docs/specs/fix-424.md"
    wf_file = wf_dir / f"{WF_NAME}.json"
    wf_file.write_text(json.dumps(data))
    (project / ".claude" / "active_workflow").write_text(WF_NAME)
    return wf_file


def _state(project: Path) -> dict:
    return json.loads(
        (project / ".claude" / "workflows" / f"{WF_NAME}.json").read_text()
    )


# --- AC-6 ------------------------------------------------------------------


# --- #926 ------------------------------------------------------------------


# --- AC-8 ------------------------------------------------------------------


# --- AC-9 ------------------------------------------------------------------

def test_ohne_marker_bleibt_20_analyse(tmp_path):
    """AC-9: Ohne no-build bleibt der Schritt /20-analyse #424."""
    _make_project(tmp_path)

    assert workflow.expected_footer_command(_state(tmp_path)) == "/20-analyse #424"


# --- AC-10 -----------------------------------------------------------------

