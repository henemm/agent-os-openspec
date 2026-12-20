"""#1247: Sitzung ohne Auftrag, aber mit Issue-Claim aus /00-intake #N, schliesst sich selbst.

Ursache: `herdr_selbst_schliessen.sitzungs_issues()` las nur den Auftrag; `/00-intake #N`
traegt das Issue aber nur ins Sitzungsregister (`session-locks`) ein.
"""
import json
import sys
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

SID = "sess-1247"
ERLEDIGT = "Fertig.\n\n✅ Erledigt: Issue geschlossen"


@pytest.fixture
def reg(tmp_path, monkeypatch):
    import herdr_selbst_schliessen as mod
    import hook_utils
    import session_singleton_guard as ssg
    locks = tmp_path / "locks"
    locks.mkdir()
    monkeypatch.setattr(ssg, "_locks_dir", lambda: locks)
    monkeypatch.setattr(hook_utils, "read_auftrag", lambda *a, **k: None)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    mod.locks = locks
    return mod


def _claim(locks, issue, sid=SID):
    (locks / f"{sid}.json").write_text(json.dumps({"session_id": sid, "issue": issue}))


def test_claim_ohne_auftrag_liefert_issues(reg):
    _claim(reg.locks, "1247")
    assert reg.sitzungs_issues(SID) == [1247]


def test_claim_mehrere_issues(reg):
    _claim(reg.locks, "1247,1248")
    assert sorted(reg.sitzungs_issues(SID)) == [1247, 1248]


def test_ohne_claim_und_auftrag_leer(reg):
    assert reg.sitzungs_issues(SID) == []
    assert reg.sitzungs_issues("") == []


def test_fremde_sitzung_zaehlt_nicht(reg):
    _claim(reg.locks, "1247", sid="andere")
    assert reg.sitzungs_issues(SID) == []


def test_handle_startet_schliesser_mit_claim(reg, monkeypatch, tmp_path):
    started = []
    monkeypatch.setattr(reg, "_ziel", lambda: ("hc", "t9"))
    monkeypatch.setattr(reg, "_sperre", lambda t: __import__("contextlib").nullcontext())
    monkeypatch.setattr(reg, "_setze", lambda t: "m1")
    monkeypatch.setattr(reg, "workflow_fertig", lambda: True)
    monkeypatch.setattr(reg, "issues_geschlossen", lambda n: n == [1247])
    monkeypatch.setattr(reg, "_starte_schliesser", lambda argv: started.append(argv))
    _claim(reg.locks, "1247")
    reg.handle({"hook_event_name": "Stop", "session_id": SID,
                "last_assistant_message": ERLEDIGT})
    assert started == [["t9", "m1", "hc"]]


def test_handle_offenes_issue_bleibt(reg, monkeypatch):
    started = []
    monkeypatch.setattr(reg, "_ziel", lambda: ("hc", "t9"))
    monkeypatch.setattr(reg, "_sperre", lambda t: __import__("contextlib").nullcontext())
    monkeypatch.setattr(reg, "_setze", lambda t: "m1")
    monkeypatch.setattr(reg, "workflow_fertig", lambda: True)
    monkeypatch.setattr(reg, "issues_geschlossen", lambda n: False)
    monkeypatch.setattr(reg, "_starte_schliesser", lambda argv: started.append(argv))
    _claim(reg.locks, "1247")
    reg.handle({"hook_event_name": "Stop", "session_id": SID,
                "last_assistant_message": ERLEDIGT})
    assert started == []
