"""#979: Wartende Abnahmesitzung ist nicht ergebnislos.

Spec: docs/specs/fast/dirigent-abnahme-wartet-979.md (AC-1 bis AC-7).

Vertraege, die diese Tests festlegen:
- Ruhende Abnahme-/Epic-Abnahmesitzung mit Hintergrundlauf
  (`lage_uebersicht.hintergrund_laeuft(pane, machine) -> bool`, aus #967) gilt innerhalb von
  `dirigent.OBERGRENZE_S` (180 min, ab erster Erkennung in der Ruhephase) nicht als
  ergebnislos; die 30-Minuten-Frist beginnt erst nach dem Ende des Hintergrundlaufs.
- Eine gemeldete Stoerung pausiert, solange die Sitzung arbeitet: keine neue Fragesitzung,
  Zaehler bleibt; erneute 30 min Ruhe -> naechster Anlauf nach #970.

Alles ueber Attrappen (Welten aus #915/#916): kein echtes herdr, kein gh, Datenordner in
tmp_path, nur erfundene Daten. `hintergrund_laeuft` und `OBERGRENZE_S` werden mit
`raising=False` gesetzt, damit die Tests am Verhalten scheitern, nicht am fehlenden Attribut.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_abnahme_915 import Welt as AbnahmeWelt, _bis_laeuft  # noqa: E402
from test_dirigent_epic_916 import EPIC, Welt as EpicWelt, _epic_laeuft  # noqa: E402

MIN = 60
OBERGRENZE_S = 180 * 60


def _hintergrund(monkeypatch) -> set:
    """Attrappe fuer `lage_uebersicht.hintergrund_laeuft`: Panes in der Menge haben einen
    laufenden Hintergrundauftrag."""
    import dirigent
    import lage_uebersicht
    menge: set = set()

    def laeuft(pane, machine=None, *a, **k):
        return pane in menge
    monkeypatch.setattr(lage_uebersicht, "hintergrund_laeuft", laeuft, raising=False)
    monkeypatch.setattr(dirigent, "OBERGRENZE_S", OBERGRENZE_S, raising=False)
    return menge


def _abnahme(tmp_path, monkeypatch):
    w = AbnahmeWelt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    w.hg = _hintergrund(monkeypatch)
    t = _bis_laeuft(w)
    return w, t, w.eintrag()["pane"]


def _epic(tmp_path, monkeypatch):
    w = EpicWelt(tmp_path, monkeypatch)
    w.hg = _hintergrund(monkeypatch)
    t, pane = _epic_laeuft(w)
    return w, t, pane


def _frage_pane(w, start) -> str:
    if start.get("pane"):
        return start["pane"]
    return f"p{next(i for i, s in enumerate(w.starts) if s is start) + 1}"


def _gesendet_texte(w) -> list:
    return [g["text"] if isinstance(g, dict) else g[2] for g in w.gesendet]


def _po_fragen(w) -> list:
    import dirigent_stoerung as ds
    return [t for t in _gesendet_texte(w) if t == ds.PO_FRAGE]


def _meldungen(w, art) -> list:
    from test_dirigent_dienst_895 import _protokoll
    return [z for z in _protokoll(w.ordner) if z["aktion"].get("art") == art]


def _stoerung(w, art) -> dict:
    pfad = w.ordner / "stoerungen.json"
    daten = json.loads(pfad.read_text()) if pfad.exists() else {}
    treffer = {k: v for k, v in daten.items() if art in k}
    assert len(treffer) == 1, f"Stoerung {art} fehlt: {sorted(daten)}"
    return next(iter(treffer.values()))


def _ruhe_dann_arbeit(w, t, pane, anzahl_vorher, art, status="working") -> float:
    """Abnahmesitzung ruht 30 min -> Fragesitzung Nummer `anzahl_vorher + 1` startet erst
    dann; danach arbeitet die Abnahmesitzung wieder, die Fragesitzung ruht und wird nach
    30 min geschlossen; waehrenddessen keine weitere Fragesitzung (AC-4). Rueckgabe: Zeit."""
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.fragen()) == anzahl_vorher, "Fragesitzung vor 30 min erneuter Ruhe"
    assert w.lauf(t + 32 * MIN) == 0
    fragen = w.fragen()
    assert len(fragen) == anzahl_vorher + 1, "keine Fragesitzung nach 30 min Ruhe"
    frage = fragen[-1]
    if anzahl_vorher:
        assert f"Anlauf {anzahl_vorher + 1}" in frage["prompt"]
    # Abnahmesitzung arbeitet wieder, Fragesitzung ruht und wird geschlossen
    w.panes[pane] = status
    w.panes[_frage_pane(w, frage)] = "idle"
    for m in (33, 34, 66, 70, 100, 130):
        assert w.lauf(t + m * MIN) == 0
        assert len(w.fragen()) == anzahl_vorher + 1, (
            f"neue Fragesitzung bei {m} min, obwohl die Abnahmesitzung {status} ist")
    assert w.panes[_frage_pane(w, frage)] == "weg", "Fragesitzung nicht geschlossen"
    eintrag = _stoerung(w, art)
    assert eintrag.get("anlauf", 1) == anzahl_vorher + 1, "Zaehler verloren"
    assert "geschlossen" in eintrag
    assert not _po_fragen(w)
    return t + 130 * MIN


# --- AC-1 ------------------------------------------------------------------------

def test_ac1_ruhe_mit_hintergrundlauf_nicht_ergebnislos(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    w.hg.add(pane)
    for m in (1, 32, 60, 90, 120, 170):
        assert w.lauf(t + m * MIN) == 0
    assert not w.fragen()
    assert not _meldungen(w, "abnahme_ohne_ergebnis")


# --- AC-2 ------------------------------------------------------------------------

def test_ac2_meldung_erst_30_min_nach_ende_des_hintergrundlaufs(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    w.hg.add(pane)
    for m in (1, 32, 50):
        assert w.lauf(t + m * MIN) == 0
    w.hg.discard(pane)  # Hintergrundlauf endet zwischen 50 und 51 min
    for m in (51, 60, 70, 78):
        assert w.lauf(t + m * MIN) == 0
        assert not w.fragen(), f"Meldung bei {m} min, vor 30 min nach dem Ende"
    assert w.lauf(t + 83 * MIN) == 0
    assert [f["label"] for f in w.fragen()] == ["Frage #888"]
    assert len(_meldungen(w, "abnahme_ohne_ergebnis")) == 1


# --- AC-3 ------------------------------------------------------------------------

def test_ac3_obergrenze_auch_mit_kurzen_luecken(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    for m in range(1, 172, 10):  # erste Erkennung bei 1 min; Luecken bei 61 und 121 min
        if m in (61, 121):
            w.hg.discard(pane)
        else:
            w.hg.add(pane)
        assert w.lauf(t + m * MIN) == 0
        assert not w.fragen(), f"Meldung bei {m} min, innerhalb der Obergrenze"
    w.hg.add(pane)
    for m in (181, 191, 201, 215):
        assert w.lauf(t + m * MIN) == 0
    assert [f["label"] for f in w.fragen()] == ["Frage #888"], (
        "Hintergrundlauf ueber der Obergrenze nicht gemeldet (Luecken verlaengern sie nicht)")


# --- AC-4 ------------------------------------------------------------------------

@pytest.mark.parametrize("status", ["working", "blocked"])
def test_ac4_gemeldete_sitzung_arbeitet_keine_weitere_fragesitzung(tmp_path, monkeypatch,
                                                                   status):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    _ruhe_dann_arbeit(w, t, pane, 0, "abnahme_ohne_ergebnis", status)
    assert len(w.fragen()) == 1


def test_ac4_wartet_auf_hintergrundlauf_pausiert_stoerung(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 32 * MIN) == 0
    fragen = w.fragen()
    assert len(fragen) == 1
    w.hg.add(pane)  # ruht weiter, wartet jetzt aber auf einen Hintergrundlauf
    w.panes[_frage_pane(w, fragen[0])] = "idle"
    for m in (33, 34, 66, 70, 100):
        assert w.lauf(t + m * MIN) == 0
        assert len(w.fragen()) == 1, f"neue Fragesitzung bei {m} min trotz Hintergrundlauf"
    assert _stoerung(w, "abnahme_ohne_ergebnis").get("anlauf", 1) == 1


# --- AC-5 ------------------------------------------------------------------------

def test_ac5_erneute_ruhe_naechster_anlauf_bis_frage_an_den_po(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    art = "abnahme_ohne_ergebnis"
    t = _ruhe_dann_arbeit(w, t, pane, 0, art)
    t = _ruhe_dann_arbeit(w, t, pane, 1, art)
    t = _ruhe_dann_arbeit(w, t, pane, 2, art)
    # dritter Anlauf erschoepft: erneute Ruhe -> Frage an den PO, keine vierte Sitzung
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert not _po_fragen(w), "Frage an den PO vor 30 min erneuter Ruhe"
    assert w.lauf(t + 32 * MIN) == 0
    assert w.lauf(t + 33 * MIN) == 0
    assert len(w.fragen()) == 3
    assert len(_po_fragen(w)) == 1
    assert _stoerung(w, art).get("erschoepft")


# --- AC-6 ------------------------------------------------------------------------

def test_ac6_ruhe_ohne_hintergrundlauf_wie_bisher(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert not w.fragen()
    assert w.lauf(t + 32 * MIN) == 0
    assert [f["label"] for f in w.fragen()] == ["Frage #888"]
    assert len(_meldungen(w, "abnahme_ohne_ergebnis")) == 1


def test_ac6_verschwundene_sitzung_wie_bisher(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.hg.add(pane)  # auch ein gemeldeter Hintergrundlauf haelt eine weg-Pane nicht
    w.panes[pane] = "weg"
    assert w.lauf(t + MIN) == 0
    assert [f["label"] for f in w.fragen()] == ["Frage #888"]


# --- AC-7: Epic-Abnahme ------------------------------------------------------------

def test_ac7_epic_ruhe_mit_hintergrundlauf_nicht_ergebnislos(tmp_path, monkeypatch):
    w, t, pane = _epic(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    w.hg.add(pane)
    for m in (1, 32, 60, 120, 170):
        assert w.lauf(t + m * MIN) == 0
    assert not w.fragen()
    assert not _meldungen(w, "epic_ohne_ergebnis")


def test_ac7_epic_gemeldete_sitzung_arbeitet_keine_weitere_fragesitzung(tmp_path,
                                                                       monkeypatch):
    w, t, pane = _epic(tmp_path, monkeypatch)
    _ruhe_dann_arbeit(w, t, pane, 0, "epic_ohne_ergebnis")
    assert [f["label"] for f in w.fragen()] == [f"Frage #{EPIC}"]


def test_ac7_epic_erneute_ruhe_naechster_anlauf_bis_frage_an_den_po(tmp_path, monkeypatch):
    w, t, pane = _epic(tmp_path, monkeypatch)
    art = "epic_ohne_ergebnis"
    t = _ruhe_dann_arbeit(w, t, pane, 0, art)
    t = _ruhe_dann_arbeit(w, t, pane, 1, art)
    t = _ruhe_dann_arbeit(w, t, pane, 2, art)
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert not _po_fragen(w)
    assert w.lauf(t + 32 * MIN) == 0
    assert w.lauf(t + 33 * MIN) == 0
    assert len(w.fragen()) == 3
    assert len(_po_fragen(w)) == 1


# --- Gegenpruefung F001: neue Runde erbt keine alte Stoerung --------------------------

def test_f001_neue_epic_runde_erbt_keine_erschoepfte_stoerung(tmp_path, monkeypatch):
    from test_dirigent_epic_916 import _iso
    w, t, pane = _epic(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 32 * MIN) == 0
    assert len(w.fragen()) == 1
    # alte Runde: Stoerung nach drei Anlaeufen erschoepft, Fragesitzung zu
    pfad = w.ordner / "stoerungen.json"
    daten = json.loads(pfad.read_text())
    key = next(k for k in daten if "epic_ohne_ergebnis" in k)
    alt = daten[key]
    for feld in ("pane", "workspace"):
        alt.pop(feld, None)
    alt.update(geschlossen=t + 33 * MIN, anlauf=3, erschoepft=t + 34 * MIN)
    pfad.write_text(json.dumps(daten))
    # Ergebnis "warten bis" laeuft schon ab, bevor der Dienst es liest -> neue Runde
    w.ergebnis(EPIC, f"Epic-Abnahme: warten bis {_iso(t + 40 * MIN)}\nkurz", t + 35 * MIN)
    assert w.lauf(t + 50 * MIN) == 0
    starts = w.epic_starts()
    assert len(starts) == 2
    neu = starts[-1]["pane"]
    assert not {k: v for k, v in w.stoerungen().items()
                if "epic_ohne_ergebnis" in k and v.get("erschoepft")}, "alte Stoerung geerbt"
    w.panes[neu] = "idle"
    assert w.lauf(t + 51 * MIN) == 0
    assert w.lauf(t + 83 * MIN) == 0
    fragen = w.fragen()
    assert len(fragen) == 2, "neue Runde bekommt keine Fragesitzung"
    assert "Anlauf" not in fragen[-1]["prompt"]


# --- Gegenpruefung F002: nur Arbeiten setzt die Obergrenze zurueck ----------------------

def test_f002_blocked_setzt_obergrenze_nicht_zurueck(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.hg.add(pane)
    for m in range(1, 172, 10):
        w.panes[pane] = "blocked" if m == 101 else "idle"
        assert w.lauf(t + m * MIN) == 0
        assert not w.fragen(), f"Meldung bei {m} min"
    w.panes[pane] = "idle"
    for m in (181, 191, 201, 215):
        assert w.lauf(t + m * MIN) == 0
    assert [f["label"] for f in w.fragen()] == ["Frage #888"], (
        "blocked hat die Obergrenze zurueckgesetzt")


def test_f002_unbekannter_status_pausiert_nicht(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 32 * MIN) == 0
    fragen = w.fragen()
    assert len(fragen) == 1
    w.panes[pane] = "unbekannt"
    w.panes[_frage_pane(w, fragen[0])] = "idle"
    for m in (33, 34, 66, 70):
        assert w.lauf(t + m * MIN) == 0
    fragen = w.fragen()
    assert len(fragen) == 2, "unbekannter Status hat die Meldung pausiert"
    assert "Anlauf 2" in fragen[-1]["prompt"]


# --- Gegenpruefung F003: Dienstpause waehrend des Hintergrundlaufs ----------------------

def test_f003_dienstpause_dauer_an_letzter_sichtung(tmp_path, monkeypatch):
    w, t, pane = _abnahme(tmp_path, monkeypatch)
    w.panes[pane] = "idle"
    w.hg.add(pane)
    assert w.lauf(t + MIN) == 0
    w.hg.discard(pane)  # Dienst pausiert; beim naechsten Lauf ist der Hintergrundlauf vorbei
    for m in (200, 215, 229):
        assert w.lauf(t + m * MIN) == 0
        assert not w.fragen(), f"Meldung bei {m} min, vor 30 min ohne Hintergrundlauf"
    assert w.lauf(t + 231 * MIN) == 0
    assert [f["label"] for f in w.fragen()] == ["Frage #888"]


# --- Zusammenfuehrung #979 + #989: neue Runde raeumt auf und merkt die Teile ----------

def test_starten_neue_runde_raeumt_alte_felder_und_merkt_teile(tmp_path, monkeypatch):
    """`_starten` ueber einem alten Ablage-Eintrag: ohne_ergebnis, idle_seit und die
    HG_FELDER (#979) sind weg, `teile` enthaelt die Teile als `repo#n` (#989), auch ein
    Teil aus fremdem Repo."""
    from test_dirigent_epic_916 import EKEY, JETZT, REPO
    w = EpicWelt(tmp_path, monkeypatch)
    w.jetzt = JETZT
    import dirigent_abnahme as da
    import dirigent_epic as de
    assert da.HG_FELDER == ("hg_seit", "hg_zuletzt", "hg_ende")
    alt = {"status": "nicht_erreicht", "pane": "p-alt", "workspace": "w-alt",
           "teile": [951], "ohne_ergebnis": JETZT - 90 * MIN, "idle_seit": JETZT - 60 * MIN,
           "hg_seit": JETZT - 50 * MIN, "hg_zuletzt": JETZT - 5 * MIN,
           "hg_ende": JETZT - 2 * MIN}
    daten = {EKEY: alt}
    info = {"repo": REPO, "n": EPIC,
            "soll": [{"n": 952, "status": "closed"},
                     {"n": 951, "status": "closed"},
                     {"n": 7, "repo": "fremdes-repo", "status": "closed"}]}
    assert de._starten(EKEY, info, alt, daten, {}, JETZT) is True
    e = daten[EKEY]
    assert e["status"] == "laeuft"
    for feld in ("ohne_ergebnis", "idle_seit") + da.HG_FELDER:
        assert feld not in e, f"{feld} aus alter Runde geerbt"
    assert e["teile"] == sorted([f"{REPO}#951", f"{REPO}#952", "fremdes-repo#7"])
    assert e["teile"] == de.teile_von(info)
    assert len(w.epic_starts()) == 1
