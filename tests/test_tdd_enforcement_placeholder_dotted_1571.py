"""Regressionstest fuer Issue #1571.

`tdd_enforcement._PLACEHOLDER_RE` traf mit \\b auch punktgetrennte Kennungen wie
`app.detail.placeholder` in echter XCUITest-Ausgabe (Punkt gilt als Wortgrenze).
Ein per Punkt/Bindestrich an einen Bezeichner gebundenes Wort zaehlt nicht;
ein freistehendes Wort und ein Wort am Satzende ("TODO.") weiterhin.

Stilvorlage: tests/test_tdd_enforcement_placeholder_wordboundary_89.py.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import tdd_enforcement  # noqa: E402


def _artifact(tmp_path, content: str) -> dict:
    p = tmp_path / "red-output.log"
    p.write_text(content)
    return {
        "type": "test_output",
        "path": str(p),
        "description": "UI-Test fehlgeschlagen: Element nicht gefunden",
    }


XCUITEST_LINE = (
    '    t =    26.30s Waiting 5.0s for "app.detail.placeholder" Any to exist\n'
)
TAIL = "Test Case '-[UITests.DetailTests testX]' failed (31.2 seconds).\nAssertionError\n"


class TestDottedIdentifierNotPlaceholder:
    def test_xcuitest_line_with_dotted_placeholder_is_valid(self, tmp_path):
        art = _artifact(tmp_path, XCUITEST_LINE + TAIL)
        assert tdd_enforcement._validate_artifact(art, tmp_path) is None

    def test_placeholder_dot_label_is_valid(self, tmp_path):
        art = _artifact(tmp_path, 'Waiting for "placeholder.label" to exist\n' + TAIL)
        assert tdd_enforcement._validate_artifact(art, tmp_path) is None

    def test_hyphen_bound_is_valid(self, tmp_path):
        art = _artifact(tmp_path, "element my-todo-item missing\n" + TAIL)
        assert tdd_enforcement._validate_artifact(art, tmp_path) is None


class TestStandaloneStillFound:
    def test_standalone_todo(self):
        assert tdd_enforcement._PLACEHOLDER_RE.search("TODO fix this")

    def test_todo_at_sentence_end(self):
        assert tdd_enforcement._PLACEHOLDER_RE.search("Output is TODO.")

    def test_standalone_artifact_blocked(self, tmp_path):
        art = _artifact(tmp_path, "TODO.\nAssertionError: dummy\n" * 5)
        err = tdd_enforcement._validate_artifact(art, tmp_path)
        assert err is not None and "Platzhalter" in err
