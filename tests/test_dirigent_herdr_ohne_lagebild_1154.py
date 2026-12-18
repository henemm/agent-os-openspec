"""Neuer Dirigent ohne aktuelles Lagebild des alten (#1154).

Spec: docs/specs/fast/dirigent-ohne-altes-lagebild.md. Fehlt `lagebild.json` oder ist es
15 Minuten oder aelter, gilt der alte Dirigent als nicht aktiv: `pruefen` sperrt dann nicht
mehr wegen des Lagebilds, und `dirigent_herdr_plaetze._alt_belegt` zaehlt 0. Die Testumgebung
stammt aus tests/test_dirigent_herdr_1150.py und tests/test_dirigent_herdr_1153.py.
"""
import importlib
import json
import time

from test_dirigent_herdr_1150 import EPIC, REPO, T0, lagebild, umgebung  # noqa: E402,F401
from test_dirigent_herdr_1153 import lagebild_schreiben  # noqa: E402


# --- AC-1: Lagebild fehlt -> fuehrbar ------------------------------------------------------

def test_ac1_lagebild_fehlt_pruefen_gibt_none(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    (dienst / "lagebild.json").unlink()
    assert dh.pruefen(REPO, EPIC, T0 + 60) is None


# --- AC-2: veraltetes Lagebild nennt das Epic -> fuehrbar ----------------------------------

def test_ac2_lagebild_16_minuten_alt_mit_epic_pruefen_gibt_none(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    lagebild(dienst, zeitpunkt=T0 - 16 * 60, vorhaben=[f"epic:{REPO}#{EPIC}"])
    assert dh.pruefen(REPO, EPIC, T0) is None


# --- AC-3: frisches Lagebild nennt das Epic -> verweigert (unveraendert) --------------------

def test_ac3_frisches_lagebild_mit_epic_verweigert(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    lagebild(dienst, zeitpunkt=T0, vorhaben=[f"epic:{REPO}#{EPIC}"])
    grund = dh.pruefen(REPO, EPIC, T0 + 60)
    assert isinstance(grund, str) and grund.strip()
    assert "\n" not in grund.strip()


# --- AC-4: auftraege.json nennt das Epic, Lagebild fehlt -> verweigert (unveraendert) -------

def test_ac4_auftraege_nennen_epic_ohne_lagebild_verweigert(umgebung):
    dh, hc, liste, dienst, _ = umgebung
    (dienst / "lagebild.json").unlink()
    (dienst / "auftraege.json").write_text(json.dumps(
        [{"schluessel": f"epic:{REPO}#{EPIC}", "art": "epic", "repo": REPO}]), encoding="utf-8")
    grund = dh.pruefen(REPO, EPIC, T0 + 60)
    assert isinstance(grund, str) and grund.strip()


# --- AC-5: _alt_belegt zaehlt nur aus frischem Lagebild ------------------------------------

ALT = [{"name": "iMac", "erreichbar": True, "plaetze": 4, "frei": 1}]


def test_ac5_alt_belegt_veraltet_null_frisch_wie_bisher(umgebung, monkeypatch):
    _, _, _, dienst, _ = umgebung
    dhp = importlib.import_module("dirigent_herdr_plaetze")
    monkeypatch.setattr(time, "time", lambda: T0)
    lagebild_schreiben(dienst, T0 - 60, ALT)
    assert dhp._alt_belegt("iMac") == 3, "frisch: plaetze - frei wie bisher"
    lagebild_schreiben(dienst, T0 - 16 * 60, ALT)
    assert dhp._alt_belegt("iMac") == 0, "veraltet (16 min): zaehlt 0"
    (dienst / "lagebild.json").unlink()
    assert dhp._alt_belegt("iMac") == 0, "fehlt: zaehlt 0"
