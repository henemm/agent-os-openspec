"""Tests for spec: Selbst-erklärende Gate-Block-Meldungen (selfexplaining-gates).

Covers AC-1 .. AC-7 from docs/specs/selfexplaining-gates.md.

The hook modules live under core/hooks/ (not .claude/hooks/) in this meta-repo.
"""

import json
import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import hook_utils  # noqa: E402
# #840: override_token bindet find_project_root beim Import. Wird es erst in einem Test
# importiert, in dem find_project_root gepatcht ist, bleibt der Patch im Modul-Cache
# haengen und vergiftet spaetere Dateien. Darum vor allen Patches importieren.
import override_token  # noqa: E402,F401


# --------------------------------------------------------------------------
# AC-4 + AC-7: quellen-bewusste Auflösung
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# AC-6: Kein .active-Lesepfad mehr in den drei Hooks
# --------------------------------------------------------------------------

@pytest.mark.parametrize("hook_name", [
    "bash_gate.py", "post_bash.py", "phase_listener.py",
])
def test_ac6_no_active_symlink_read_paths(hook_name):
    """Keiner der drei Hooks liest den .active-Symlink mehr."""
    source = (HOOKS_DIR / hook_name).read_text()
    # The literal symlink name used as a path component must be gone.
    assert '".active"' not in source, f"{hook_name} still references .active path literal"
    # os.readlink on a .active link must be gone.
    assert "readlink" not in source, f"{hook_name} still calls readlink (symlink read path)"


def test_ac6_phase_listener_docstring_no_symlink_claim():
    """phase_listener-Docstring behauptet nicht mehr '.active symlink (default)'."""
    source = (HOOKS_DIR / "phase_listener.py").read_text()
    assert ".active symlink" not in source
