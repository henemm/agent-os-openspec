"""Issue #1349 / #878: qa_gate wertet deutsche Zusammenfassungen und Vitest aus."""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import pytest  # noqa: E402
from qa_gate import _judge_run, validate_test_output  # noqa: E402

PAD = "Lauf gestartet\n" * 10


def _check(tmp_path, text):
    p = tmp_path / "out.txt"
    p.write_text(PAD + text)
    return validate_test_output(str(p))


@pytest.mark.parametrize("text", [
    "Selbsttest: 14 ok, 0 Fehler\n",
    "41 Prüfungen bestanden, 0 fehlgeschlagen\n",
])
def test_deutsch_gruen(tmp_path, text):
    valid, msg = _check(tmp_path, text)
    assert valid, msg


@pytest.mark.parametrize("text", [
    "41 Prüfungen bestanden, 2 fehlgeschlagen\n",
    "Selbsttest: 14 ok, 3 Fehler\n",
    "Selbsttest: 14 ok, 0 Fehler\n41 Prüfungen bestanden, 2 fehlgeschlagen\n",
])
def test_deutsch_rot(tmp_path, text):
    valid, _ = _check(tmp_path, text)
    assert not valid


def test_deutsch_ohne_fehlerzahl_nicht_gruen(tmp_path):
    valid, _ = _check(tmp_path, "14 ok\n")
    assert not valid


VITEST_OK = (" Test Files  52 passed | 1 skipped (53)\n"
             "      Tests  208 passed | 1 skipped (209)\n")


def test_vitest_gruen(tmp_path):
    valid, msg = _check(tmp_path, VITEST_OK)
    assert valid, msg


@pytest.mark.parametrize("text", [
    " Test Files  1 failed | 2 passed (3)\n      Tests  5 passed (5)\n",
    " Test Files  3 passed (3)\n      Tests  2 failed | 6 passed (8)\n",
])
def test_vitest_rot(tmp_path, text):
    valid, _ = _check(tmp_path, text)
    assert not valid


def test_run_exit_ungleich_null_bleibt_rot(tmp_path):
    p = tmp_path / "out.txt"
    p.write_text(PAD + "41 Prüfungen bestanden, 0 fehlgeschlagen\n")
    verdict, _ = _judge_run(1, False, 60, p)
    assert verdict == "BROKEN"
    verdict, _ = _judge_run(0, False, 60, p)
    assert verdict == "VERIFIED"


def test_text_ohne_ergebnis_bleibt_unerkannt(tmp_path):
    valid, _ = _check(tmp_path, "nichts Besonderes ok\n")
    assert not valid


@pytest.mark.parametrize("text", [
    "41 Prüfungen bestanden, 0 fehlgeschlagen\nexit 1\n",
    "Selbsttest: 14 ok, 0 Fehler\nexit 2\n",
    " Test Files  3 passed (3)\n      Tests  8 passed (8)\nexit 1\n",
    "=== 3 passed in 0.1s ===\nexit 1\n",
])
def test_exit_zeile_ungleich_null_rot(tmp_path, text):
    valid, _ = _check(tmp_path, text)
    assert not valid


def test_exit_null_allein_nicht_gruen(tmp_path):
    valid, _ = _check(tmp_path, "exit 0\n")
    assert not valid
    valid, msg = _check(tmp_path, "Selbsttest: 14 ok, 0 Fehler\nexit 0\n")
    assert valid, msg


@pytest.mark.parametrize("extra", [
    "Fehler: 3", "Fehlgeschlagen: 2", "2 Tests fehlgeschlagen", "2 Prüfungen fehlerhaft",
    "3 nicht ok", "2 nicht bestanden", "FAILED: 2", "5 Fehlermeldungen",
    "Traceback (most recent call last):", "exit status 1", "[exit 1]", "Exit-Code: 1",
    "done, exit 1", "exit -1", "Beendet mit Exit 1",
    " Errors  2 errors", "Unhandled Errors",
])
def test_gegenprobe_nie_gruen_neben_gruener_zeile(tmp_path, extra):
    valid, _ = _check(tmp_path, f"{extra}\nSelbsttest: 14 ok, 0 Fehler\n")
    assert not valid
    valid, _ = _check(tmp_path, f"Selbsttest: 14 ok, 0 Fehler\n{extra}\n")
    assert not valid


def test_freitext_ohne_testwort_nicht_gruen(tmp_path):
    valid, _ = _check(tmp_path, "Alles ok hier. 3 ok Dinge, 0 Fehler beim Laden\n")
    assert not valid


@pytest.mark.parametrize("extra", ["Fehler 3", "exit_code=1", "rc=1", "returncode: 2"])
def test_haertung_weitere_rotformen(tmp_path, extra):
    valid, _ = _check(tmp_path, f"{extra}\nSelbsttest: 14 ok, 0 Fehler\n")
    assert not valid


@pytest.mark.parametrize("text", [
    "12 bestanden, 0 fehlgeschlagen\n",
    "12 bestanden, 0 fehlgeschlagen, 1 übersprungen\n",
    "Ergebnis: 3 bestanden, 0 fehlgeschlagen\n",
])
def test_bestanden_null_fehlgeschlagen_ohne_testwort_gruen(tmp_path, text):
    """#1496: Zaehler 0 vor 'fehlgeschlagen' ist kein Fehlschlag."""
    valid, msg = _check(tmp_path, text)
    assert valid, msg


def test_bestanden_mit_fehlschlag_ohne_testwort_rot(tmp_path):
    valid, _ = _check(tmp_path, "12 bestanden, 2 fehlgeschlagen\n")
    assert not valid
