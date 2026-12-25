"""Issue #1595: „nicht“ am Zeilenende plus TAP-`ok` in der Folgezeile ist kein Rot."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

from qa_gate import _evaluate_summary  # noqa: E402

TAP = (
    "TAP version 13\n"
    "# Subtest: Overrides ueberschreiben ihn nicht\n"
    "    ok 1 - bleibt erhalten\n"
    "ok 1 - Overrides ueberschreiben ihn nicht\n"
    "1..1\n# tests 102\n# pass 102\n# fail 0\n"
)


def test_nicht_am_zeilenende_ist_kein_rot():
    res = _evaluate_summary(TAP)
    assert res is None or res[0] is True


def test_nicht_ok_in_einer_zeile_bleibt_rot():
    assert _evaluate_summary("Pruefung nicht ok\n")[0] is False
    assert _evaluate_summary("Tests nicht bestanden\n")[0] is False
