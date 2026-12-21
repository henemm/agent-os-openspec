"""Regressionstest #708: TAP-Direktive '# TODO'/'# SKIP' an ok/not-ok-Zeile
ist Runner-Rahmen, kein Platzhalter. Echte Platzhalter bleiben erkannt."""

import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import tdd_enforcement  # noqa: E402


def test_todo_directive_on_not_ok_line_is_not_placeholder():
    line = ("    not ok 3 - email_unbestaetigt_briefing_nicht_bedienbar (route) "
            "# TODO Fehler \\#3365: noch offen\n")
    assert tdd_enforcement._find_placeholder(line + "# fail 1\n") is None


def test_skip_directive_on_ok_line_is_not_placeholder():
    assert tdd_enforcement._find_placeholder("ok 2 - name # SKIP wegen os\n") is None
    assert tdd_enforcement._find_placeholder("ok 2 - name # skip\n") is None


def test_todo_in_test_name_still_found():
    hit = tdd_enforcement._find_placeholder("not ok 1 - TODO schreiben # TODO x\n")
    assert hit is not None and hit[0] == 1


def test_placeholder_markers_still_found():
    assert tdd_enforcement._find_placeholder("<test_output>\n") is not None
    assert tdd_enforcement._find_placeholder("FIXME: later\n") is not None


def test_todo_directive_on_non_test_line_still_found():
    assert tdd_enforcement._find_placeholder("running suite # TODO fill in\n") is not None
