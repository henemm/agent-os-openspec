"""#1623: Beginnt ein neuer Zug, steht `openspec.turn` nicht mehr auf dem alten `wartet`.

Der Prompt-Hook setzt das Label auf `claude`; das Ende eines Zugs setzt es weiter
ueber herdr_bridge (nicht hier). Eine wirklich wartende Sitzung bleibt nicht bauend (#1563).
Ohne echtes hc: subprocess.run ist ein Stub.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_herdr_needs_you_1176 import hnu  # noqa: E402,F401
import leitstand_warten  # noqa: E402


def _aufrufe(hnu, monkeypatch):
    calls = []
    monkeypatch.setattr(hnu.subprocess, "run", lambda argv, **kw: calls.append(list(argv)))
    return calls


def test_prompt_setzt_turn_claude(hnu, monkeypatch):
    calls = _aufrufe(hnu, monkeypatch)
    hnu.handle({"hook_event_name": "UserPromptSubmit"})
    assert ["/stub/hc", "label", "t9", "openspec.turn=claude"] in calls


def test_stop_und_sessionend_setzen_turn_nicht(hnu, monkeypatch):
    calls = _aufrufe(hnu, monkeypatch)
    hnu.handle({"hook_event_name": "Stop", "last_assistant_message": "fertig"})
    hnu.handle({"hook_event_name": "SessionEnd"})
    assert not any("openspec.turn=claude" in a for c in calls for a in c)


def test_working_nach_wiederaufnahme_zaehlt_bauend():
    assert leitstand_warten.ist_bauend("working", "claude") is True


def test_wartende_sitzung_bleibt_nicht_bauend():
    assert leitstand_warten.ist_bauend("working", "wartet") is False
    assert leitstand_warten.ist_bauend("idle", "claude") is False
