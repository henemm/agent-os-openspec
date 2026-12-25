"""#1633: Rückfrage „Run anyway?“ des Auto-Modus gilt als Warten auf den PO.

Spec: docs/specs/fast/auto-modus-rueckfrage-wartet-1633.md (AC-1 bis AC-5)
Nachgebauter `hc`: `_hc` (JSON: ls, get) und `_hc_text` (Text: read, label).
"""
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

import leitstand_warten as lw  # noqa: E402

FRAGE = "Auto mode blocked this call.\n  Run anyway?\n  1. Yes  2. No\n"


def _fake(monkeypatch, schirm=FRAGE, status="done", turn="claude", alter_min=1):
    jetzt_ms = int(time.time() * 1000)
    log = []

    def hc(rechner, args):
        log.append(list(args))
        if args[0] == "ls":
            return {"terminals": [{"address": "t65", "agent": True, "labels": None,
                                   "cwd": "/home/hem/proj", "status": status, "where": "x"}]}
        return {"labels": {"openspec.projekt": "proj", "openspec.turn": turn,
                           "openspec.next": "/50-implement #1"},
                "status": {"state": status}, "status_ms": jetzt_ms - alter_min * 60_000}

    def hc_text(rechner, args):
        log.append(list(args))
        return schirm if args[0] == "read" else ""

    monkeypatch.setattr(lw, "_hc", hc)
    monkeypatch.setattr(lw, "_hc_text", hc_text, raising=False)
    monkeypatch.setenv("OPENSPEC_LEITSTAND_STILLSTAND", "600")
    for d in (lw._ROLLEN, lw._PROJEKTE, lw._RUHE):
        d.clear()
    return log


def _lesen():
    return {"server": lw.lesen("server", "proj", "tx")}


@pytest.mark.parametrize("status", ["done", "idle"])
def test_ac1_ac2_frage_sofort_gemeldet_und_label_du(monkeypatch, status):
    log = _fake(monkeypatch, status=status)
    _, zeilen = lw.abgleich({}, _lesen())
    assert len(zeilen) == 1 and "wartet auf Erlaubnis des PO" in zeilen[0], zeilen
    assert "steht still" not in zeilen[0]
    assert ["label", "t65", "openspec.turn=du"] in log, log


def test_ac3_nur_einmal(monkeypatch):
    _fake(monkeypatch)
    stand, zeilen = lw.abgleich({}, _lesen())
    assert len(zeilen) == 1
    stand, zeilen = lw.abgleich(stand, _lesen())
    assert zeilen == [], zeilen


def test_ac4_ohne_frage_altes_verhalten(monkeypatch):
    _fake(monkeypatch, schirm="alles ruhig\n", alter_min=1)
    _, zeilen = lw.abgleich({}, _lesen())
    assert zeilen == [], zeilen
    _fake(monkeypatch, schirm="alles ruhig\n", alter_min=11)
    _, zeilen = lw.abgleich({}, _lesen())
    assert len(zeilen) == 1 and "steht still" in zeilen[0], zeilen


def test_ac5_keine_tasten_und_kein_text(monkeypatch):
    log = _fake(monkeypatch)
    lw.abgleich({}, _lesen())
    befehle = {a[0] for a in log}
    assert befehle <= {"ls", "get", "read", "label"}, befehle
    assert not befehle & {"send", "keys", "attach"}, befehle


def test_f001_nur_sichtbarer_bildschirm(monkeypatch):
    """Adversary F001: `hc read` ohne --lines (nur sichtbarer Schirm, kein Verlauf)."""
    log = _fake(monkeypatch)

    def hc_text(rechner, args):
        log.append(list(args))
        if args == ["read", "t65"]:
            return FRAGE
        return "Verlauf ohne offene Frage\n" if "--lines" in args else ""

    monkeypatch.setattr(lw, "_hc_text", hc_text)
    _, zeilen = lw.abgleich({}, _lesen())
    assert len(zeilen) == 1 and "wartet auf Erlaubnis des PO" in zeilen[0], zeilen
    assert not any("--lines" in a for a in log), log
