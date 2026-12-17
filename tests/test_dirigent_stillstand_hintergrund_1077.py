#!/usr/bin/env python3
"""#1077: Stillstand trotz laufender Auslieferung nach phase8_complete.

Spec: docs/specs/fast/fix-1077-stillstand-hintergrund.md (AC-1 bis AC-6).
Alle Faelle laufen ueber die oeffentliche Funktion `dirigent_po.stillstand`;
die Ablage `po.json` liegt in `tmp_path` (OPENSPEC_DIRIGENT_DIR). Nur erfundene Daten.
"""

import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import dirigent  # noqa: E402
import dirigent_po  # noqa: E402

MIN = 60
JETZT = 1_900_000_000.0
AUFTRAG = {"schluessel": "beispiel-repo#4711"}
SOLL = [{"n": 4711, "status": "open"}]


@pytest.fixture(autouse=True)
def _ablage_isoliert(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(tmp_path / "dirigent-daten"))


def _sitzung(**felder) -> dict:
    s = {"issue": 4711, "rechner": "Testrechner", "pane": "w1:p1",
         "phase": dirigent.PHASE8, "zustand": "laeuft", "agent_status": "done"}
    s.update(felder)
    return s


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def _meldungen(sitzung: dict, start: float = JETZT, nach_min: int = 16) -> list:
    """Erster Takt startet die Stillstand-Uhr, zweiter Takt `nach_min` Minuten spaeter."""
    ist = {"sitzungen": [sitzung]}
    erste, ok1 = dirigent_po.stillstand(AUFTRAG, SOLL, ist, [], start)
    assert ok1 and erste == []
    zweite, ok2 = dirigent_po.stillstand(AUFTRAG, SOLL, ist, [], start + nach_min * MIN)
    assert ok2
    return zweite


def _ist_stillstand(meldungen: list) -> bool:
    return any(m.get("art") == "stillstand" for m in meldungen)


# --- AC-1: Hintergrundbefehl in phase8 ------------------------------------------

@pytest.mark.parametrize("status", ["done", "idle"])
def test_ac1_phase8_hintergrund_kein_stillstand(status):
    s = _sitzung(agent_status=status, hintergrund="npm run release-beispiel",
                 seit=JETZT - 10 * MIN)
    assert not _ist_stillstand(_meldungen(s))


def test_ac1_phase8_hintergrund_ohne_seit_kein_stillstand():
    s = _sitzung(agent_status="idle", hintergrund="sleep 600")  # seit fehlt: gerade beobachtet
    assert not _ist_stillstand(_meldungen(s))


def test_ac1_phase8_hintergrund_knapp_unter_obergrenze_kein_stillstand():
    # beim zweiten Takt (16 min spaeter) noch unter 180 min ab `seit`
    s = _sitzung(agent_status="done", hintergrund="make deploy-beispiel",
                 seit=JETZT - (dirigent.OBERGRENZE_S - 20 * MIN))
    assert not _ist_stillstand(_meldungen(s))


def test_ac1_phase8_wartet_auf_dich_mit_hintergrund_kein_stillstand():
    s = _sitzung(zustand="wartet_auf_dich", agent_status="idle",
                 hintergrund="npm run release-beispiel", seit=JETZT - 5 * MIN)
    assert not _ist_stillstand(_meldungen(s))


# --- AC-2: Wartevermerk oder working in phase8 ----------------------------------

def test_ac2_phase8_wartevermerk_kein_stillstand():
    s = _sitzung(agent_status="done", wartet="CI-Lauf der Beispiel-Pipeline",
                 seit=JETZT - 30 * MIN)
    assert not _ist_stillstand(_meldungen(s))


def test_ac2_phase8_working_kein_stillstand():
    s = _sitzung(agent_status="working", seit=JETZT - 30 * MIN)
    assert not _ist_stillstand(_meldungen(s))


# --- AC-3: kuenftige Frist in phase8 --------------------------------------------

def test_ac3_phase8_kuenftige_frist_ueber_obergrenze_kein_stillstand():
    s = _sitzung(agent_status="idle", seit=JETZT - 300 * MIN,
                 wartet_bis=_iso(JETZT + 60 * MIN))
    assert not _ist_stillstand(_meldungen(s))


# --- AC-4: ohne Merkmale wie bisher -----------------------------------------------

@pytest.mark.parametrize("status", ["done", "idle"])
def test_ac4_phase8_ohne_merkmale_stillstand(status):
    s = _sitzung(agent_status=status, seit=JETZT - 10 * MIN)
    assert _ist_stillstand(_meldungen(s))


def test_ac4_phase8_ohne_merkmale_vor_15_min_kein_stillstand():
    s = _sitzung(agent_status="done", seit=JETZT - 10 * MIN)
    assert not _ist_stillstand(_meldungen(s, nach_min=14))


def test_ac4_phase8_abgelaufene_frist_stillstand():
    s = _sitzung(agent_status="idle", seit=JETZT - 30 * MIN,
                 wartet_bis=_iso(JETZT - 5 * MIN))
    assert _ist_stillstand(_meldungen(s))


# --- AC-5: Obergrenze ueberschritten --------------------------------------------

def test_ac5_phase8_hintergrund_ueber_obergrenze_stillstand():
    s = _sitzung(agent_status="done", hintergrund="npm run release-beispiel",
                 seit=JETZT - dirigent.OBERGRENZE_S - 1 * MIN)
    assert _ist_stillstand(_meldungen(s))


def test_ac5_phase8_wartevermerk_ueber_obergrenze_stillstand():
    s = _sitzung(agent_status="done", wartet="CI-Lauf der Beispiel-Pipeline",
                 seit=JETZT - dirigent.OBERGRENZE_S - 1 * MIN)
    assert _ist_stillstand(_meldungen(s))


# --- AC-6: vor phase8 unveraendert still ----------------------------------------

@pytest.mark.parametrize("status", ["done", "idle"])
def test_ac6_vor_phase8_hintergrund_kein_stillstand(status):
    s = _sitzung(phase="phase6_implement", agent_status=status,
                 hintergrund="pytest -n 4", seit=JETZT - 30 * MIN)
    assert not _ist_stillstand(_meldungen(s))
