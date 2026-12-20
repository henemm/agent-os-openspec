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


# --- Nummer aus /00-intake #N (Leitstand-Auflage) ----------------------------------

@pytest.mark.parametrize("prompt,erwartet", [
    ("/00-intake #1247 Auftrag, siehe #1307", 1247),
    ("/agent-os-openspec:00-intake #12", 12),
    ("  /00-intake #5", 5),
    ("bitte /00-intake #9", None),
    ("/00-intake ohne Nummer #7", None),
    (None, None),
])
def test_intake_nummer(reg, prompt, erwartet):
    assert reg.intake_nummer(prompt) == erwartet


def _vorbereiten(reg, monkeypatch, tmp_path, geschlossen):
    import contextlib
    started = []
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home" / ".claude" / "openspec-selbst-schliessen").mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(reg, "_ziel", lambda: ("hc", "t9"))
    monkeypatch.setattr(reg, "_erzeugt", lambda b, t: reg.zeit)
    reg.zeit = "1000"
    monkeypatch.setattr(reg, "workflow_fertig", lambda: True)
    monkeypatch.setattr(reg, "issues_geschlossen", lambda n: geschlossen(n))
    monkeypatch.setattr(reg, "_starte_schliesser", lambda argv: started.append(argv))
    monkeypatch.setattr(reg, "_sperre", lambda t: contextlib.nullcontext())
    return started


def test_intake_prompt_dann_erledigt_schliesst_ohne_register_und_auftrag(reg, monkeypatch, tmp_path):
    started = _vorbereiten(reg, monkeypatch, tmp_path, lambda n: n == [1247])
    reg.handle({"hook_event_name": "UserPromptSubmit", "session_id": SID,
                "prompt": "/00-intake #1247 Auftrag mit #1307"})
    reg.handle({"hook_event_name": "Stop", "session_id": SID,
                "last_assistant_message": ERLEDIGT})
    assert len(started) == 1 and started[0][0] == "t9"


def test_intake_issue_offen_bleibt(reg, monkeypatch, tmp_path):
    started = _vorbereiten(reg, monkeypatch, tmp_path, lambda n: False)
    reg.handle({"hook_event_name": "UserPromptSubmit", "session_id": SID,
                "prompt": "/00-intake #1247"})
    reg.handle({"hook_event_name": "Stop", "session_id": SID,
                "last_assistant_message": ERLEDIGT})
    assert started == []


def test_neuer_intake_ersetzt_nummer(reg, monkeypatch, tmp_path):
    _vorbereiten(reg, monkeypatch, tmp_path, lambda n: True)
    reg.handle({"hook_event_name": "UserPromptSubmit", "prompt": "/00-intake #1"})
    reg.handle({"hook_event_name": "UserPromptSubmit", "prompt": "/00-intake #2"})
    assert reg._intake_lesen("hc", "t9") == [2]


def test_neu_vergebene_kennung_erbt_nummer_nicht(reg, monkeypatch, tmp_path):
    started = _vorbereiten(reg, monkeypatch, tmp_path, lambda n: True)
    reg.handle({"hook_event_name": "UserPromptSubmit", "prompt": "/00-intake #1247"})
    reg.zeit = "2000"  # gleiche Kennung t9, aber ein neues Terminal
    reg.handle({"hook_event_name": "Stop", "session_id": SID,
                "last_assistant_message": ERLEDIGT})
    assert started == []
    assert reg._intake_lesen("hc", "t9") == []


def test_clear_im_selben_terminal_behaelt_nummer(reg, monkeypatch, tmp_path):
    started = _vorbereiten(reg, monkeypatch, tmp_path, lambda n: True)
    reg.handle({"hook_event_name": "UserPromptSubmit", "prompt": "/00-intake #1247"})
    reg.handle({"hook_event_name": "UserPromptSubmit", "prompt": "/clear"})
    reg.handle({"hook_event_name": "Stop", "session_id": "neu",
                "last_assistant_message": ERLEDIGT})
    assert len(started) == 1


def test_intake_datei_wird_beim_entfernen_geloescht(reg, monkeypatch, tmp_path):
    _vorbereiten(reg, monkeypatch, tmp_path, lambda n: True)
    reg.handle({"hook_event_name": "UserPromptSubmit", "prompt": "/00-intake #1247"})
    assert reg._pfad("t9", "intake").exists()
    reg._intake_loeschen("t9")
    assert not reg._pfad("t9", "intake").exists()
