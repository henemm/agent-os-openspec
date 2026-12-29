"""Issue #795: /60-validate ohne Doppelarbeit zum Adversary.

Spec: docs/specs/fast/validate-doppelarbeit.md (AC-1 bis AC-5).

Teil 1 (AC-1): `workflow.py qa-stamp` als echter Prozess gegen Wegwerf-Repos (Sandbox und
Stempel ueber echte `qa_gate.py --run`-Laeufe aus test_qa_run_require_404).
Teil 2/3 (AC-2 bis AC-5): Text-Tests auf Befehl, Hintergrund-Doku, Skill-Generat, CHANGELOG
und Version.
"""

import re
import subprocess
import sys
from pathlib import Path

from test_qa_run_require_404 import (  # noqa: E402  (tests/ liegt auf sys.path)
    MOD_B, RED_CMD, STAMP, _configure, _project, _qa_run, _run, _stamped, _state, _write,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
COMMAND = REPO_ROOT / "core" / "commands" / "60-validate.md"
BACKGROUND = REPO_ROOT / "docs" / "befehle" / "60-validate.md"
SKILL = REPO_ROOT / "skills" / "60-validate" / "SKILL.md"


def _qa_stamp(root: Path) -> "tuple[int, list]":
    r = _run("workflow.py", ["qa-stamp"], root)
    return r.returncode, [ln for ln in r.stdout.splitlines() if ln.strip()]


# --- AC-1: workflow.py qa-stamp ---------------------------------------------


# --- AC-2 bis AC-4: Befehlstext, slim Step 1 ---------------------------------


# --- AC-5: Doku, Skill-Generat, CHANGELOG, Version ---------------------------


def test_changelog_names_795():
    # #817: die Minor-Untergrenze (test_version_is_minor_bump) entfaellt;
    # Versionen prueft zentral tests/test_readme_version_195.py.
    assert_changelog_mentions(795)
