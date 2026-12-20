"""#1247: fertige Einzel-Sitzung bekommt den Schliess-Befehl (nur eigenes Terminal)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
import workflow  # noqa: E402


def test_done_ohne_nachfolger_mit_terminal_gibt_hc_kill():
    cmd = workflow.end_close_command({"kind": "done"}, None, {"HC_TERMINAL_ID": "t6v"})
    assert cmd == "hc kill t6v"
    assert "space.close" not in cmd


def test_kein_terminal_kein_befehl():
    assert workflow.end_close_command({"kind": "done"}, None, {}) is None


def test_mit_vorschlag_kein_befehl():
    assert workflow.end_close_command({"kind": "done"}, {"n": 5}, {"HC_TERMINAL_ID": "t6v"}) is None


def test_nicht_done_kein_befehl():
    assert workflow.end_close_command({"kind": "you"}, None, {"HC_TERMINAL_ID": "t6v"}) is None
