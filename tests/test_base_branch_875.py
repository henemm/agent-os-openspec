"""#875: Basiszweig eines Workflows.

Nach dem Rückbau (#1712) bleibt nur der Helfer `hook_utils.workflow_base_ref`;
Prüfbasis des Adversary-Dialogs und `start --base`/`set-base` sind entfernt.
"""

import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

from hook_utils import workflow_base_ref  # noqa: E402

BASIS = "origin/feature-x"


def test_old_state_without_field_defaults_to_origin_main():
    """AC-11: workflow_base_ref(wf) ohne Feld -> origin/main, ohne Migration."""
    alt = {"name": "alt", "current_phase": "phase2_analyse", "workflow_type": "feature"}
    copy = dict(alt)
    assert workflow_base_ref(alt) == "origin/main"
    assert alt == copy, "AC-11: workflow_base_ref darf den State nicht migrieren"
    assert workflow_base_ref({}) == "origin/main"
    assert workflow_base_ref({**alt, "base_branch": BASIS}) == BASIS
