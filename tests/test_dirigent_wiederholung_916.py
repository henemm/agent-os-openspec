"""#916: Wiederholung ohne Wirkung (Regel ohne Modell).

Spec: docs/specs/fast/dirigent-epic-abnahme-916.md (AC-12 bis AC-14).

Vertraege, die diese Tests festlegen:
- Neues Modul `core/hooks/dirigent_wiederholung.py`; Ablage `wiederholungen.json` im
  Datenordner des Dienstes. Der Dienst ruft am Ende jedes Laufs `dirigent_wiederholung.lauf(...)`
  auf (Ausnahmen dort verhindern keine anderen Aktionen).
- Rein: `dirigent_wiederholung.schluessel(aktion: dict, ergebnis: str) -> str | None`:
  gleiche Aktion (Art und Ziel: Issue, Rechner oder Pane) = gleicher Schluessel; veraenderliche
  Angaben (Minuten, Fehlertext) zaehlen nicht; None = wird nicht gezaehlt.
- Stoerung `wiederholung` als Fragesitzung ueber `dirigent_stoerung` (#897): genau eine je
  Aktion, behoben mit dem Verfall der Zaehlung (60 Minuten ohne die Aktion).

Welt und Attrappen aus tests/test_dirigent_epic_916.py; jeder Ablauf ueber mehrere `run`-Laeufe.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_epic_916 import JETZT, MIN, Welt, _protokoll, _sitzung  # noqa: E402


def _wiederholungen(w):
    return [k for k in w.stoerungen() if "wiederholung" in k]


def _zwei_auftraege(tmp_path, monkeypatch):
    """Zwei Ketten, je eine arbeitende Sitzung, Server ausgefallen."""
    w = Welt(tmp_path, monkeypatch, status={981: "open", 982: "open", 991: "open",
                                            992: "open"}, teile=())
    w.kette(981, 982)
    w.kette(991, 992)
    w.erreichbar = {"Server": False}
    w.ist_fn = lambda jetzt: [_sitzung(981, "iMac", "pA", seit=jetzt),
                              _sitzung(991, "iMac", "pB", seit=jetzt)]
    return w


# --- AC-12: Wiederholung mit Verfall; Ausfallmeldung zaehlt nicht (#983) ----------------

def test_ac12_ausfallmeldung_355_mal_keine_stoerung(tmp_path, monkeypatch):
    # #983: `melden_rechner` zaehlt nicht mehr (der PO bekommt die Ausfall-Nachricht)
    w = _zwei_auftraege(tmp_path, monkeypatch)
    for i in range(355):
        assert w.lauf(JETZT + i * 5 * MIN) == 0, i
    assert not w.fragen()
    assert not _wiederholungen(w)
    zeilen = [z for z in _protokoll(w.ordner) if z["aktion"].get("art") == "melden_rechner"]
    assert zeilen[-1]["zeit"] == JETZT + 354 * 5 * MIN  # Aktion wird nicht unterdrueckt


def _anstoss_zeile(w, t):
    """Eine gezaehlte Aktion (`anstossen`, Schwelle 10) in der Protokollzeit des Laufs."""
    w.dd._log({"schluessel": "test"}, {"art": "anstossen", "issue": 981, "rechner": "iMac",
                                       "pane": "pA", "befehl": "/50-implement"}, "ok", t)


def test_ac12_verfall_behebt_stoerung_und_zaehlung_beginnt_neu(tmp_path, monkeypatch):
    # #983: vorher mit `melden_rechner`; jetzt mit einer gezaehlten Aktion je Lauf
    w = _zwei_auftraege(tmp_path, monkeypatch)
    w.erreichbar = {}
    for i in range(10):
        if i == 9:
            assert not w.fragen() and not _wiederholungen(w)
        _anstoss_zeile(w, JETZT + i * 5 * MIN)
        assert w.lauf(JETZT + i * 5 * MIN) == 0
    fragen = w.fragen()
    assert len(fragen) == 1, "ab dem 10. Lauf"
    assert len(_wiederholungen(w)) == 1
    assert "anstossen" in fragen[0]["prompt"]
    t = JETZT + 9 * 5 * MIN
    for dt in range(10, 90, 10):  # #970: arbeitend, sonst Folgesitzung nach 30 min Ruhe
        assert w.lauf(t + dt * MIN) == 0
    w.panes[fragen[0]["pane"]] = "idle"
    assert w.lauf(t + 90 * MIN) == 0
    assert (fragen[0]["pane"], "iMac") in w.zu  # behoben -> Fragesitzung zu
    assert not _wiederholungen(w)
    t2 = t + 100 * MIN
    for i in range(9):
        _anstoss_zeile(w, t2 + i * 5 * MIN)
        assert w.lauf(t2 + i * 5 * MIN) == 0
    assert len(w.fragen()) == 1  # Zaehlung beginnt neu
    _anstoss_zeile(w, t2 + 9 * 5 * MIN)
    assert w.lauf(t2 + 9 * 5 * MIN) == 0
    assert len(w.fragen()) == 2


# --- AC-13: regulaer Wiederkehrendes zaehlt nicht ----------------------------------------

def test_ac13_melden_wartet_und_steht_keine_stoerung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={981: "open", 982: "open", 991: "open",
                                            992: "open"}, teile=())
    w.kette(981, 982)
    w.kette(991, 992)
    w.ist_fn = lambda jetzt: [
        _sitzung(981, "iMac", "pA", zustand="wartet_auf_dich", seit=jetzt),
        _sitzung(991, "iMac", "pB", seit=jetzt - 40 * MIN)]
    for i in range(40):
        assert w.lauf(JETZT + i * 5 * MIN) == 0
    arten = [z for z in w.protokoll_text() if "melden_wartet" in z or "melden_steht" in z]
    assert len(arten) >= 40
    assert not w.fragen() and not _wiederholungen(w)


def test_ac13_schluessel_rein():
    import dirigent_wiederholung as dw
    s = dw.schluessel
    assert s({"art": "melden_rechner", "rechner": "Server"}, "ok") is None  # #983
    st = s({"art": "starten", "issue": 5, "rechner": "iMac"}, "ok")
    assert st is not None and st != s({"art": "starten", "issue": 6, "rechner": "iMac"}, "ok")
    assert s({"art": "schliessen", "issue": 5, "rechner": "iMac", "pane": "p1"}, "ok")
    an = s({"art": "anstossen", "issue": 5, "rechner": "iMac", "pane": "p1",
            "befehl": "/50-implement"}, "ok")
    assert an is not None and an != s({"art": "anstossen", "issue": 5, "rechner": "iMac",
                                       "pane": "p2", "befehl": "/50-implement"}, "ok")
    for aktion in ({"art": "melden_wartet", "issue": 5, "rechner": "iMac"},
                   {"art": "melden_steht", "issue": 5, "rechner": "iMac", "minuten": 31},
                   {"art": "melden_haenger", "issue": 5, "rechner": "iMac", "minuten": 61},
                   {"art": "fragesitzung", "stoerung": "k|melden_haenger|5"},
                   {"art": "fragesitzung_schliessen", "stoerung": "k", "grund": "Pane weg"},
                   {"art": "seitenleiste"}):
        assert s(aktion, "ok") is None, aktion
    assert s({"art": "fehler", "text": "Soll/Ist nicht ermittelt"},
             "fehler: RuntimeError: gh kaputt") is None
    f1 = s({"art": "seitenleiste"}, "fehler: Exit 3: erste Meldung")
    f2 = s({"art": "seitenleiste"}, "fehler: Exit 4: andere Meldung")
    assert f1 is not None and f1 == f2


# --- AC-14: Starten desselben Issues ---------------------------------------------------

def test_ac14_drittes_starten_unter_60_min_stoerung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={985: "open", 986: "open"}, teile=())
    w.kette(985, 986)
    for i in range(2):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    assert len(w.umsetzungen(985)) == 2 and not w.fragen()
    assert w.lauf(JETZT + 20 * MIN) == 0
    assert len(w.umsetzungen(985)) == 2  # #938: dritter Start gesperrt
    assert len(w.fragen()) == 1 and len(_wiederholungen(w)) == 1
    assert w.lauf(JETZT + 30 * MIN) == 0
    assert len(w.umsetzungen(985)) == 2  # #938: bleibt gesperrt
    assert len(w.fragen()) == 1


def test_ac14_ueber_60_min_auseinander_zaehlung_neu(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={985: "open", 986: "open"}, teile=())
    w.kette(985, 986)
    for i in range(5):
        assert w.lauf(JETZT + i * 70 * MIN) == 0
    assert len(w.umsetzungen(985)) == 5
    assert not w.fragen() and not _wiederholungen(w)


def test_ausnahme_der_wiederholung_verhindert_keine_aktion(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={985: "open", 986: "open"}, teile=())

    def kaputt(*a, **k):
        raise RuntimeError("kaputt")
    monkeypatch.setattr(w.dw, "lauf", kaputt)
    w.kette(985, 986)
    w.lauf(JETZT)
    assert w.umsetzungen(985)
