"""Issue #335: Testdateien neben dem Code (Go `*_test.go` u. a.) sind kein
Produktivcode — TDD-RED darf sie anlegen.

Go legt Tests per Konvention ins selbe Package wie den Code; die Pfadpruefung kannte
nur Test-ORDNER und blockte `notified_test.go` in phase5_tdd_red. Die Muster
sind bewusst eng: `test_helpers.go` ohne `_test`-Suffix bleibt Produktivcode.
"""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

from hook_utils import is_gated_code_path, is_colocated_test_file  # noqa: E402
from config_loader import DEFAULT_TEST_PATH_PATTERNS  # noqa: E402

TESTS = ["notified_test.go", "cmd/app/main_test.go",
         "src/app.test.ts", "src/app.spec.tsx", "web/a.test.mjs", "web/b.spec.js",
         # #1519: Python-Tests neben dem Code
         "test_parser.py", "personal/test_x.py", "pkg/x_test.py", "src/ab_test.py"]
# #1519: Python-Testnamen gelten, ausser in Hook-Ordnern: test_lock_guard.py ist ein echter Hook.
CODE = ["notified.go", "test_helpers.go", "testing.go", "contest.py", "latest.py",
        "src/test.ts", "src/app.ts", "src/testing/app.go", "Latest.java", "MyTest.swift",
        "testing.py", "modules/ios-swiftui/hooks/test_lock_guard.py",
        "core/hooks/x_test.py", "x_test.go/main.go"]


@pytest.mark.parametrize("path", TESTS)
def test_test_files_are_not_gated_code(path):
    assert is_colocated_test_file(path)
    assert is_gated_code_path(path, config={}) is False


@pytest.mark.parametrize("path", CODE)
def test_production_files_stay_gated(path):
    assert not is_colocated_test_file(path), path
    assert is_gated_code_path(path, config={}) is True, path


def test_project_pattern_list_does_not_drop_test_files():
    """Eine eigene always_allowed_patterns-Liste ersetzt die Defaults —
    Testdateien bleiben trotzdem frei (Workaround aus dem Issue ueberfluessig)."""
    cfg = {"strict_code_gate": {"always_allowed_patterns": [r"\.md$"]}}
    assert is_gated_code_path("notified_test.go", config=cfg) is False


def test_loc_gate_counts_go_tests_as_tests():
    import re
    assert any(re.search(p, "pkg/notified_test.go") for p in DEFAULT_TEST_PATH_PATTERNS)
