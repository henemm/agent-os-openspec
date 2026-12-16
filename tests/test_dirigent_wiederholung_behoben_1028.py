"""#1028: Geloeste Wiederholungs-Stoerung gilt als behoben.

Spec: docs/specs/fast/fix-1028-wiederholung-behoben.md (AC-1 bis AC-5).

Vertraege, die diese Tests festlegen:
- `gesperrt` am Eintrag in `wiederholungen.json` traegt den Zeitpunkt des letzten gesperrten
  Startversuchs. Die Stoerung `wiederholung` aus gesperrten Versuchen gilt nur, solange dieser
  weniger als 10 Minuten alt ist.
- Ohne Startversuch im aktuellen Lauf startet `dirigent_stoerung.behandeln` fuer die noch
  nicht verfallene Stoerung keine Fragesitzung und zaehlt keinen Anlauf.
- Die Startsperre selbst (#938, #960) bleibt unveraendert.

Jeder Lauf ist ein Aufruf von `dirigent_wiederholung.lauf` mit den Protokollzeilen dieses Laufs.
Welt und Attrappen aus tests/test_dirigent_epic_916.py; Testdaten erfunden.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_epic_916 import JETZT, MIN, REPO, Welt  # noqa: E402

N = 985
AKTION = {"art": "starten", "repo": REPO, "issue": N, "rechner": "iMac"}
KEY = f"starten|{REPO}#{N}"


def _welt(tmp_path, monkeypatch):
    return Welt(tmp_path, monkeypatch, status={N: "open"}, teile=())


def _lauf(w, t, ergebnis=None):
    """Ein Lauf; mit `ergebnis` steht ein Startversuch (ok/gesperrt) im Protokoll."""
    if ergebnis is not None:
        w.dd._log({"schluessel": "test"}, dict(AKTION), ergebnis, t)
    w.jetzt = t
    assert w.dw.lauf(t, REPO) is True


def _wiederholungen(w):
    return {k: v for k, v in w.stoerungen().items() if "wiederholung" in k}


def _gesperrt(w):
    """Zwei echte Starts, dann ein gesperrter: Stoerung mit genau einer Fragesitzung."""
    _lauf(w, JETZT, "ok")
    _lauf(w, JETZT + 10 * MIN, "ok")
    t0 = JETZT + 20 * MIN
    assert w.dw.start_gesperrt(AKTION, t0)
    _lauf(w, t0, "gesperrt")
    assert len(w.fragen()) == 1 and len(_wiederholungen(w)) == 1
    return t0, w.fragen()[0]["pane"]


# --- AC-1: 10 Minuten ohne Startversuch -> behoben --------------------------------------

def test_ac1_zehn_minuten_ohne_versuch_behoben(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    t0, pane = _gesperrt(w)
    for dt in (2, 4, 6, 8):
        _lauf(w, t0 + dt * MIN)
        assert len(_wiederholungen(w)) == 1, dt  # noch nicht verfallen
    w.panes[pane] = "idle"
    _lauf(w, t0 + 10 * MIN)
    assert not _wiederholungen(w)
    assert any(p == pane for p, _ in w.zu)  # Fragesitzung zu, wie bei jeder behobenen
    assert len(w.fragen()) == 1


# --- AC-2: geschlossene Fragesitzung, kein Versuch -> kein Folgeanlauf ------------------

def test_ac2_ohne_versuch_keine_neue_fragesitzung(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    t0, pane = _gesperrt(w)
    w.panes[pane] = "weg"
    _lauf(w, t0 + 2 * MIN)
    assert len(w.fragen()) == 1
    eintraege = list(_wiederholungen(w).values())
    assert len(eintraege) == 1 and int(eintraege[0].get("anlauf") or 1) == 1
    _lauf(w, t0 + 4 * MIN)
    assert len(w.fragen()) == 1
    assert int(list(_wiederholungen(w).values())[0].get("anlauf") or 1) == 1


# --- AC-3: weiterhin gesperrt -> Stoerung bleibt, Folgeanlaeufe wie bisher --------------

def test_ac3_weiter_gesperrt_stoerung_bleibt(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    t0, pane = _gesperrt(w)
    w.panes[pane] = "weg"
    _lauf(w, t0 + 2 * MIN, "gesperrt")
    assert len(w.fragen()) == 2  # Folgeanlauf
    assert int(list(_wiederholungen(w).values())[0].get("anlauf")) == 2
    for i in range(2, 20):
        t = t0 + i * 2 * MIN
        assert w.dw.start_gesperrt(AKTION, t)
        _lauf(w, t, "gesperrt")
        assert len(_wiederholungen(w)) == 1, i
    assert len(w.fragen()) == 2  # offene Fragesitzung: kein weiterer Start


# --- AC-4: behoben innerhalb der Sperrfrist, neuer gesperrter Versuch -------------------

def test_ac4_neuer_gesperrter_versuch_stoerung_gilt_wieder(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    t0, pane = _gesperrt(w)
    for dt in (2, 4, 6, 8):
        _lauf(w, t0 + dt * MIN)
    w.panes[pane] = "idle"
    _lauf(w, t0 + 10 * MIN)
    assert not _wiederholungen(w)
    t = t0 + 12 * MIN
    assert w.dw.start_gesperrt(AKTION, t)  # Sperre unveraendert
    _lauf(w, t, "gesperrt")
    assert len(_wiederholungen(w)) == 1
    assert len(w.fragen()) == 2


# --- AC-5: Altbestand `gesperrt: true` ---------------------------------------------------

def test_ac5_altbestand_gesperrt_true(tmp_path, monkeypatch):
    w = _welt(tmp_path, monkeypatch)
    w.dd._schreiben("wiederholungen.json", {KEY: {
        "aktion": dict(AKTION), "anzahl": 2, "beginn": JETZT - 15 * MIN,
        "zuletzt": JETZT - 5 * MIN, "gesperrt": True}})
    _lauf(w, JETZT)
    assert not w.fragen() and not _wiederholungen(w)
    assert w.dw.start_gesperrt(AKTION, JETZT + 2 * MIN)
    _lauf(w, JETZT + 2 * MIN, "gesperrt")
    assert len(w.fragen()) == 1 and len(_wiederholungen(w)) == 1
