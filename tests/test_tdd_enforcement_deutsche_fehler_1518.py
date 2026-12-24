"""Regressionstest #1518: deutsche Fehlerzeilen (FEHLER <Fall>, 'N Fehler')
gelten als rote Evidenz; '0 Fehler' und Fliesstext nicht."""

import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import tdd_enforcement  # noqa: E402

RE = tdd_enforcement._FAILURE_RE


def test_fehler_zeile_ist_evidenz():
    assert RE.search("ok fall_a\nFEHLER fall_b: erwartet 3\n")


def test_schlusszeile_n_fehler_ist_evidenz():
    assert RE.search("Tests Sammellauf: 12 ok, 5 Fehler\n")
    assert RE.search("1 Fehler\n")


def test_null_fehler_ist_keine_evidenz():
    assert not RE.search("Tests Sammellauf: 17 ok, 0 Fehler\n")
    assert not RE.search("alles ok, kein Fehler gefunden\n")
