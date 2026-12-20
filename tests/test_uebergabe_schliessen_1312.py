"""#1312: `handoff --same --start` nennt je Weg, ob und was die Vorgaengerin schliesst."""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
workflow = importlib.import_module("workflow")


def test_selbe_sitzung_schliesst_nichts(capsys):
    workflow._print_same_start("yes", "", "/60-validate #1", selbst=True)
    out = capsys.readouterr().out
    assert "SCHLIESSEN=nichts" in out and "weder `hc kill`" in out


def test_neues_terminal_nur_eigenes_terminal(capsys):
    workflow._print_same_start("yes", "", "/60-validate #1")
    out = capsys.readouterr().out
    assert "hc kill $HC_TERMINAL_ID" in out and "nie den ganzen Bereich schließen" in out


def test_ohne_start_keine_schliessen_zeile(capsys):
    workflow._print_same_start("no", "kein Herdr", "/x")
    assert "SCHLIESSEN" not in capsys.readouterr().out
