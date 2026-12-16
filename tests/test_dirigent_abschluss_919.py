"""#919: Dirigent stellt das fertige Epic vor (Abschlussbericht mit Vorfuehrung).

Spec: docs/specs/fast/dirigent-epic-abschluss-919.md (AC-1 bis AC-12).

Vertraege, die diese Tests festlegen:
- Neues Modul `core/hooks/dirigent_abschluss.py`. Der Dienst ruft je Lauf
  `dirigent_abschluss.lauf(epics, erreichbar, jetzt) -> (ok, wartend)` auf (gleiche Eingabe
  wie `dirigent_epic.lauf`; Ausnahmen dort brechen den Lauf nicht ab, Exit 1).
- Ablage: Feld `abschluss` je Epic in `epic_abnahmen.json`; die Epic-Abnahme setzt bei
  „erreicht" (alle Teile fertig) den Status `abschluss` und schliesst das Epic nicht selbst.
- Austauschbare I/O-Stellen (Modulattribute, zur Laufzeit nachgeschlagen):
  `dirigent_abschluss.kommentare(repo, n)`, `issue_schliessen(repo, n)`,
  `issue_oeffnen(repo, n)`, `melden(text)`; Kommentar des Dienstes (letzte Ausgabe) ueber
  `dirigent_dienst.issue_kommentar`; Sitzungen ueber `herdr_bridge.start_session_remote`,
  `pane_lesen`, `close_pane_workspace`.
- Rein: `dirigent_abschluss.ergebnis(kommentare, seit, jetzt) -> dict | None` mit `wert`
  (`vorgestellt` | `bestaetigt` | `einwaende`), `text`, `po` (Satz bei vorgestellt), `zeit`.
- Sitzungslabel `Abschluss Epic #<n>`, Modell opus, `track=False`, immer auf dem Rechner des
  Dienstes; Stoerung `abschluss_ohne_bericht` als Fragesitzung `Frage #<Epic>`;
  `dirigent_stoerung.ENTSCHEIDUNG` kennt sie.
- Leiste: solange die Abschluss-Sitzung offen ist, bleibt der Bereich des Auftrags stehen, und
  der Skript-Aufruf nennt den Eintrag „Abschluss" mit der Epic-Nummer.
- CLI `dirigent.py abschluss <repo>#<Epic>`.

Alles ueber Attrappen (Welt aus tests/test_dirigent_epic_916.py): kein echtes herdr, kein gh,
nur erfundene Repos, Nummern und Texte. Jeder Ablauf ueber mehrere `run`-Laeufe.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT  # noqa: E402
from test_dirigent_epic_916 import (EKEY, EPIC, ERREICHT, MIN, PO_SATZ,  # noqa: E402
                                    STUNDE, TAG, Welt, _abnehmen, _epic_laeuft)
from test_dirigent_leiste_922 import Herdr  # noqa: E402
from test_dirigent_stoerung_897 import _sitzung  # noqa: E402

LABEL = f"Abschluss Epic #{EPIC}"
PO_ABSCHLUSS = "Der Nachtlauf meldet sich jetzt von selbst, du musst nichts mehr pruefen."
BERICHT = (f"Epic-Abschluss: vorgestellt\nFür den PO: {PO_ABSCHLUSS}\n\n"
           "Ziel: Der Nachtlauf soll ohne Nachsehen laufen.\n"
           "Vorführung: Protokollauszug einer erfundenen Nacht.")
BESTAETIGT = "Epic-Abschluss: bestätigt\nDer PO ist zufrieden."
EINWAENDE = "Epic-Abschluss: Einwände\n- Einwand: Meldung kommt zu spaet (neues Teil-Issue)"


class AWelt(Welt):
    """Welt aus #916 plus Attrappen fuer das Abschluss-Modul (Oeffnen wird mitgezaehlt)."""

    def __init__(self, tmp_path, monkeypatch, **kw):
        self.geoeffnet = []
        super().__init__(tmp_path, monkeypatch, **kw)
        import dirigent_abschluss as dab
        self.dab = dab
        monkeypatch.setattr(dab, "kommentare", self._kommentare)
        monkeypatch.setattr(dab, "issue_schliessen", self._schliessen)
        monkeypatch.setattr(dab, "issue_oeffnen", self._oeffnen)
        monkeypatch.setattr(dab, "melden", self._melden)

    def _oeffnen(self, repo, n):
        ok = "oeffnen" not in self.fehler
        self.geoeffnet.append({"repo": repo, "n": int(n), "ok": ok})
        if not ok:
            return False, "gh kaputt"
        self.status[int(n)] = "open"
        return True, "ok"

    def abschluss_starts(self):
        return [s for s in self.starts if s["ok"] and s["label"] == LABEL]

    def zu_panes(self):
        return [z[0] for z in self.zu]

    def epic_auf(self, n=EPIC):
        return [g for g in self.geoeffnet if g["ok"] and g["n"] == n]

    def ok_meldungen(self):
        return [m for m in self.meldungen if m["ok"]]

    def letzte_ausgabe(self):
        return [g for g in self.gesendet if g["ok"] and g["n"] == EPIC
                and "letzte Ausgabe" in g["text"]]


def _abschluss_laeuft(w, t0=JETZT):
    """Epic-Abnahme ergibt „erreicht"; die Abschluss-Sitzung startet. Rueckgabe: (Zeit nach
    den Laeufen, Pane der Abschluss-Sitzung)."""
    t, epane = _epic_laeuft(w, t0)
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    w.panes[epane] = "idle"
    for i in (1, 2, 3):
        assert w.lauf(t + i * 10 * MIN) == 0
    starts = w.abschluss_starts()
    assert len(starts) == 1, [s["label"] for s in w.starts]
    return t + 30 * MIN, starts[0]["pane"]


def _vorgestellt(w, t):
    """Bericht-Kommentar liegt vor, Lauf schliesst das Epic. Rueckgabe: Zeit des Laufs."""
    w.ergebnis(EPIC, BERICHT, t + MIN)
    assert w.lauf(t + 10 * MIN) == 0
    assert len(w.epic_zu()) == 1 and w.status[EPIC] == "closed"
    return t + 10 * MIN


def _norm(text):
    text = str(text).lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(a, b)
    return text


# --- AC-1: genau eine Abschluss-Sitzung, Epic bleibt offen ------------------------------

def test_ac1_erreicht_genau_eine_abschluss_sitzung_epic_offen(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    for i in range(1, 5):
        assert w.lauf(t + i * 10 * MIN) == 0
    starts = w.abschluss_starts()
    assert len(starts) == 1
    s = starts[0]
    assert s["model"] == "opus" and s["track"] is False
    assert s["machine"] in (None, "Server")  # Rechner des Dienstes, nicht die Ortsregel
    assert w.epic_starts()[0]["machine"] == "iMac"  # Epic-Abnahme folgt weiter der Ortsregel
    assert not w.geschlossen and w.status[EPIC] == "open"
    assert not w.ok_meldungen()  # kein Melden bei „erreicht", erst nach dem Bericht
    e = w.epic_ablage()[EKEY]
    assert e["status"] == "abschluss" and isinstance(e.get("abschluss"), dict)
    assert pane not in w.zu_panes()


def test_ac1_erreicht_aber_teil_wieder_offen_kein_abschluss(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, epane = _epic_laeuft(w)
    w.status[952] = "open"
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    w.panes[epane] = "idle"
    for i in range(1, 5):
        assert w.lauf(t + i * 10 * MIN) == 0
    assert not w.abschluss_starts()
    assert not w.geschlossen and w.status[EPIC] == "open"


# --- AC-2: Auftragstext -------------------------------------------------------------------

def test_ac2_auftragstext_bericht_vorfuehrung_reihenfolge_geraete(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    _abschluss_laeuft(w)
    prompt = w.abschluss_starts()[0]["prompt"]
    assert str(EPIC) in prompt
    for zeile in ("Epic-Abschluss: vorgestellt", "Für den PO:", "Epic-Abschluss: bestätigt",
                  "Epic-Abschluss: Einwände", "jetzt ist ein Test möglich"):
        assert zeile in prompt, zeile
    klein = _norm(prompt)
    # vier Berichtsteile, Vorfuehrung oder ein Satz zum Grund, erfundene Daten
    for wort in ("ziel", "was jetzt anders", "bewusst nicht", "folgepunkt", "vorfuehrung",
                 "warum", "simulator", "erfundene daten"):
        assert wort in klein, wort
    # erst der Kommentar im Epic, dann die Auswahlfrage an den PO
    frage = [klein.find(x) for x in ("askuserquestion", "auswahlfrage") if x in klein]
    assert frage, "keine Auswahlfrage an den PO"
    assert klein.find("epic-abschluss: vorgestellt") < min(frage)
    # Bericht steht vollstaendig als Textblock im Arbeitsbereich, bevor die Frage kommt
    assert "textblock" in klein and "verweis auf den kommentar" in klein
    assert klein.find("textblock") < min(frage)
    # ohne das Wort des PO keine Aktion auf seinen Geraeten
    assert "geraet" in klein


def test_ac2b_auftragstext_behaelt_bisherige_vorgaben(tmp_path, monkeypatch):
    """Spec #919 AC-3: Kommentarzeilen, Geraetegrenze, erfundene Daten bleiben im Auftrag."""
    w = AWelt(tmp_path, monkeypatch)
    _abschluss_laeuft(w)
    prompt = w.abschluss_starts()[0]["prompt"]
    for teil in ("Epic-Abschluss: vorgestellt", "Epic-Abschluss: bestätigt", "Epic-Abschluss: Einwände",
                 "jetzt ist ein Test möglich", "erfundene Daten", "Schliesse oder oeffne das Epic nie selbst"):
        assert teil in prompt, teil


# --- AC-3: Bericht liegt vor -----------------------------------------------------------------

def test_ac3_bericht_epic_zu_po_satz_einmal_sitzung_offen(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.ergebnis(EPIC, BERICHT, t + MIN)
    w.panes[pane] = "blocked"  # Sitzung fragt den PO per Auswahlfrage
    for i in range(1, 6):
        assert w.lauf(t + i * 10 * MIN) == 0
    assert len(w.epic_zu()) == 1 and w.status[EPIC] == "closed"
    meldungen = w.ok_meldungen()
    assert len(meldungen) == 1 and PO_ABSCHLUSS in meldungen[0]["text"]
    assert not any(PO_SATZ in m["text"] for m in w.meldungen)
    assert sum(PO_ABSCHLUSS in z for z in w.protokoll_text()) >= 1
    assert pane not in w.zu_panes() and w.panes[pane] == "blocked"
    assert any(x.get("issue") == EKEY for x in w.wartet())
    assert len(w.abschluss_starts()) == 1 and not w.epic_auf()


# --- AC-4: Bericht, aber ein Teil ist wieder offen ---------------------------------------------

def test_ac4_bericht_teil_offen_epic_offen_dann_neue_runde(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.status[952] = "open"
    w.ergebnis(EPIC, BERICHT, t + MIN)
    assert w.lauf(t + 10 * MIN) == 0
    assert not w.geschlossen and w.status[EPIC] == "open" and not w.ok_meldungen()
    assert w.umsetzungen(952)
    assert w.lauf(t + 20 * MIN) == 0
    assert not w.geschlossen and len(w.epic_starts()) == 1
    t2 = _abnehmen(w, 952, t + 30 * MIN)
    assert w.lauf(t2 + 10 * MIN) == 0
    assert w.lauf(t2 + 20 * MIN) == 0
    assert len(w.epic_starts()) == 2 and not w.geschlossen
    # neue Runde erreicht -> neue Abschluss-Sitzung; der alte Bericht gilt fuer sie nicht
    w.ergebnis(EPIC, ERREICHT, t2 + 21 * MIN)
    w.panes[w.epic_starts()[-1]["pane"]] = "idle"
    for i in (3, 4, 5):
        assert w.lauf(t2 + i * 10 * MIN) == 0
    assert len(w.abschluss_starts()) == 2
    assert not w.geschlossen and w.status[EPIC] == "open"


# --- AC-5: PO zufrieden ---------------------------------------------------------------------

@pytest.mark.parametrize("stand", ["idle", "done"])
def test_ac5_bestaetigt_und_idle_sitzung_zu_epic_bleibt_zu(tmp_path, monkeypatch, stand):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    t = _vorgestellt(w, t)
    w.ergebnis(EPIC, BESTAETIGT, t + MIN)
    assert w.lauf(t + 10 * MIN) == 0  # Sitzung arbeitet noch: bleibt offen
    assert pane not in w.zu_panes()
    w.panes[pane] = stand
    assert w.lauf(t + 20 * MIN) == 0
    assert w.zu_panes().count(pane) == 1
    for i in (3, 4):
        assert w.lauf(t + i * 10 * MIN) == 0
    assert w.zu_panes().count(pane) == 1
    assert w.status[EPIC] == "closed" and len(w.epic_zu()) == 1 and not w.epic_auf()
    assert len(w.ok_meldungen()) == 1 and len(w.abschluss_starts()) == 1


# --- AC-6: PO hat Einwaende -------------------------------------------------------------------

def test_ac6_einwaende_epic_auf_sitzung_zu_teile_laufen_neuer_bericht(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    t = _vorgestellt(w, t)
    w.teile[EPIC].append(953)  # Sitzung legt je Einwand ein Teil-Issue an
    w.status[953] = "open"
    w.ergebnis(EPIC, EINWAENDE, t + MIN)
    w.panes[pane] = "idle"
    assert w.lauf(t + 10 * MIN) == 0
    assert w.status[EPIC] == "open" and len(w.epic_auf()) == 1
    assert w.zu_panes().count(pane) == 1
    assert w.umsetzungen(953)
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.epic_auf()) == 1 and len(w.epic_starts()) == 1
    t2 = _abnehmen(w, 953, t + 30 * MIN)
    assert w.lauf(t2 + 10 * MIN) == 0
    assert w.lauf(t2 + 20 * MIN) == 0
    assert len(w.epic_starts()) == 2
    w.ergebnis(EPIC, ERREICHT, t2 + 21 * MIN)
    w.panes[w.epic_starts()[-1]["pane"]] = "idle"
    for i in (3, 4, 5):
        assert w.lauf(t2 + i * 10 * MIN) == 0
    assert len(w.abschluss_starts()) == 2
    assert len(w.epic_zu()) == 1 and w.status[EPIC] == "open"  # neuer Bericht steht aus


def test_ac6_einwaende_ohne_neue_teile_stoerung_epic_ohne_luecken(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    t = _vorgestellt(w, t)
    w.ergebnis(EPIC, EINWAENDE, t + MIN)
    w.panes[pane] = "idle"
    for dt in (10, 20, 30):
        assert w.lauf(t + dt * MIN) == 0
    assert w.status[EPIC] == "open" and not w.fragen()
    assert w.lauf(t + 45 * MIN) == 0
    fragen = w.fragen()
    assert [f["label"] for f in fragen] == [f"Frage #{EPIC}"]
    assert ds.ENTSCHEIDUNG["epic_ohne_luecken"] in fragen[0]["prompt"]
    for dt in (55, 65):
        assert w.lauf(t + dt * MIN) == 0
    assert len(w.fragen()) == 1 and len(w.epic_auf()) == 1


# --- AC-7: ohne Antwort-Kommentar, PO war bedient ---------------------------------------------

def test_ac7_war_beim_po_30_min_idle_letzte_ausgabe_ins_epic_sitzung_zu(tmp_path,
                                                                        monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.ergebnis(EPIC, BERICHT, t + MIN)
    w.panes[pane] = "blocked"
    assert w.lauf(t + 10 * MIN) == 0
    assert w.status[EPIC] == "closed" and any(x.get("issue") == EKEY for x in w.wartet())
    w.panes[pane] = "idle"
    assert w.lauf(t + 20 * MIN) == 0
    assert w.lauf(t + 40 * MIN) == 0
    assert pane not in w.zu_panes() and not w.letzte_ausgabe()
    assert w.lauf(t + 55 * MIN) == 0
    assert w.zu_panes().count(pane) == 1
    assert len(w.letzte_ausgabe()) == 1
    for dt in (65, 75):
        assert w.lauf(t + dt * MIN) == 0
    assert w.zu_panes().count(pane) == 1 and len(w.letzte_ausgabe()) == 1
    assert w.status[EPIC] == "closed" and len(w.epic_zu()) == 1 and not w.epic_auf()
    assert not any(x.get("issue") == EKEY for x in w.wartet())


def test_ac7_nie_beim_po_bleibt_offen(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.ergebnis(EPIC, BERICHT, t + MIN)
    w.panes[pane] = "idle"
    for dt in (10 * MIN, 45 * MIN, 90 * MIN, 3 * STUNDE, TAG):
        assert w.lauf(t + dt) == 0
    assert pane not in w.zu_panes() and not w.letzte_ausgabe()
    assert w.status[EPIC] == "closed" and len(w.epic_zu()) == 1


# --- AC-8: 7 Tage nach dem Bericht -----------------------------------------------------------

@pytest.mark.parametrize("stand", ["blocked", "idle"])
def test_ac8_bericht_7_tage_alt_sitzung_zu_vorher_offen(tmp_path, monkeypatch, stand):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    r = t + MIN
    w.ergebnis(EPIC, BERICHT, r)
    w.panes[pane] = stand
    for dt in (10 * MIN, TAG, 3 * TAG, 7 * TAG - STUNDE):
        assert w.lauf(r + dt) == 0
        assert pane not in w.zu_panes(), dt
    assert w.lauf(r + 7 * TAG + STUNDE) == 0
    assert w.zu_panes().count(pane) == 1
    assert w.lauf(r + 7 * TAG + 2 * STUNDE) == 0
    assert w.zu_panes().count(pane) == 1
    assert w.status[EPIC] == "closed" and len(w.epic_zu()) == 1 and not w.epic_auf()
    assert len(w.abschluss_starts()) == 1


# --- AC-9: ohne Bericht -------------------------------------------------------------------------

def test_ac9_idle_30_min_ohne_bericht_genau_eine_stoerung(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert not w.fragen()
    assert w.lauf(t + 32 * MIN) == 0
    fragen = w.fragen()
    assert [f["label"] for f in fragen] == [f"Frage #{EPIC}"]
    assert ds.ENTSCHEIDUNG["abschluss_ohne_bericht"] in fragen[0]["prompt"]
    assert any("abschluss_ohne_bericht" in k for k in w.stoerungen())
    assert w.lauf(t + 40 * MIN) == 0
    assert w.lauf(t + 50 * MIN) == 0
    assert len(w.fragen()) == 1 and len(w.abschluss_starts()) == 1
    assert not w.geschlossen and w.status[EPIC] == "open"
    w.ergebnis(EPIC, BERICHT, t + 55 * MIN)  # spaeter Bericht gilt weiterhin
    assert w.lauf(t + 60 * MIN) == 0
    assert len(w.epic_zu()) == 1 and len(w.abschluss_starts()) == 1


def test_ac9_pane_weg_ohne_bericht_stoerung_keine_zweite_sitzung(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.panes[pane] = "weg"
    assert w.lauf(t + MIN) == 0
    assert [f["label"] for f in w.fragen()] == [f"Frage #{EPIC}"]
    assert any("abschluss_ohne_bericht" in k for k in w.stoerungen())
    for dt in (10, 20, 30):
        assert w.lauf(t + dt * MIN) == 0
    assert len(w.fragen()) == 1 and len(w.abschluss_starts()) == 1
    assert not w.geschlossen and w.status[EPIC] == "open"


# --- AC-10: Fehlerwege ----------------------------------------------------------------------------

def test_ac10_start_scheitert_exit_1_andere_aktion_laeuft_neuer_versuch(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, epane = _epic_laeuft(w)
    w.fehler.add(f"start:{LABEL}")
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    w.panes[epane] = "idle"
    codes = [w.lauf(t + i * 10 * MIN) for i in (1, 2, 3)]
    versuche = [s for s in w.starts if s["label"] == LABEL]
    assert len(versuche) >= 2 and not any(s["ok"] for s in versuche)
    assert codes[-1] == 1
    assert any("herdr kaputt" in z for z in w.protokoll_text())
    assert epane in w.zu_panes()  # Epic-Abnahmesitzung wurde trotzdem geschlossen
    assert not w.geschlossen and w.status[EPIC] == "open"
    w.fehler.clear()
    assert w.lauf(t + 40 * MIN) == 0
    assert len(w.abschluss_starts()) == 1
    assert w.lauf(t + 50 * MIN) == 0
    assert len(w.abschluss_starts()) == 1


def test_ac10_epic_schliessen_scheitert_exit_1_und_erneut(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.ergebnis(EPIC, BERICHT, t + MIN)
    w.fehler.add("schliessen")
    assert w.lauf(t + 10 * MIN) == 1
    assert w.status[EPIC] == "open" and not w.ok_meldungen()
    assert any("gh kaputt" in z for z in w.protokoll_text())
    w.fehler.clear()
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.epic_zu()) == 1 and w.status[EPIC] == "closed"
    assert w.lauf(t + 30 * MIN) == 0
    assert len(w.epic_zu()) == 1 and len(w.ok_meldungen()) == 1


def test_ac10_sitzung_schliessen_scheitert_exit_1_und_erneut(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    t = _vorgestellt(w, t)
    w.ergebnis(EPIC, BESTAETIGT, t + MIN)
    w.panes[pane] = "idle"
    w.fehler.add("zu")
    assert w.lauf(t + 10 * MIN) == 1
    assert any("zu kaputt" in z for z in w.protokoll_text())
    w.fehler.clear()
    assert w.lauf(t + 20 * MIN) == 0
    assert w.zu_panes().count(pane) == 2
    assert w.lauf(t + 30 * MIN) == 0
    assert w.zu_panes().count(pane) == 2
    assert w.status[EPIC] == "closed"


def test_ac10_oeffnen_scheitert_exit_1_sitzung_trotzdem_zu_und_erneut(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    t = _vorgestellt(w, t)
    w.teile[EPIC].append(953)
    w.status[953] = "open"
    w.ergebnis(EPIC, EINWAENDE, t + MIN)
    w.panes[pane] = "idle"
    w.fehler.add("oeffnen")
    assert w.lauf(t + 10 * MIN) == 1
    assert w.status[EPIC] == "closed"
    assert any("gh kaputt" in z for z in w.protokoll_text())
    assert pane in w.zu_panes()  # andere Aktion (Sitzung schliessen) lief weiter
    w.fehler.clear()
    assert w.lauf(t + 20 * MIN) == 0
    assert w.status[EPIC] == "open" and len(w.epic_auf()) == 1
    assert w.lauf(t + 30 * MIN) == 0
    assert len(w.epic_auf()) == 1


@pytest.mark.parametrize("abfrage", ["kommentare", "soll", "status"])
def test_ac10_abfragefehler_schliesst_nie_und_ist_kein_befund(tmp_path, monkeypatch, abfrage):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.ergebnis(EPIC, BERICHT, t + MIN)
    w.panes[pane] = "idle"
    w.fehler.add(abfrage)
    w.lauf(t + 10 * MIN)
    w.lauf(t + 45 * MIN)
    assert not w.geschlossen and w.status[EPIC] == "open"
    assert not any("abschluss_ohne_bericht" in k for k in w.stoerungen())
    assert len(w.abschluss_starts()) == 1
    w.fehler.clear()
    assert w.lauf(t + 50 * MIN) == 0
    assert len(w.epic_zu()) == 1


def test_ac10_abfragefehler_oeffnet_nie(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    t = _vorgestellt(w, t)
    w.teile[EPIC].append(953)
    w.status[953] = "open"
    w.ergebnis(EPIC, EINWAENDE, t + MIN)
    w.fehler.add("kommentare")
    w.lauf(t + 10 * MIN)
    w.lauf(t + 20 * MIN)
    assert not w.geoeffnet and w.status[EPIC] == "closed"
    w.fehler.clear()
    assert w.lauf(t + 30 * MIN) == 0
    assert len(w.epic_auf()) == 1


def test_ac10_ausnahme_im_abschluss_bricht_lauf_nicht_ab(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch, status={EPIC: "open", 951: "closed", 952: "closed",
                                             970: "open", 971: "open"})

    def kaputt(*a, **k):
        raise RuntimeError("kaputt")
    monkeypatch.setattr(w.dab, "lauf", kaputt)
    w.epic()
    w.kette(970, 971)
    assert w.lauf(JETZT) == 1
    assert w.umsetzungen(970)


# --- AC-11: kein Platz, keine Aktion, Leiste bleibt --------------------------------------------

def test_ac11_abschluss_sitzung_belegt_keinen_platz_und_erhaelt_keine_aktion(tmp_path,
                                                                             monkeypatch):
    import dirigent
    w = AWelt(tmp_path, monkeypatch, status={EPIC: "open", 951: "closed", 952: "closed",
                                             970: "open", 971: "open"})
    t, pane = _abschluss_laeuft(w)
    # nur ein Platz, und zwar auf dem Rechner des Dienstes (dort laeuft die Abschluss-Sitzung)
    monkeypatch.setattr(dirigent, "PLAETZE",
                        {"iMac": 0, "Server": 1, "MacBook Pro": 0, "MacBook Air": 0})
    w.ist_fn = lambda jetzt: [_sitzung(EPIC, "Server", pane, agent_status="idle",
                                       next="/40-tdd-red #950", wartet="",
                                       seit=jetzt - 10 * STUNDE, steht_seit=jetzt - STUNDE)]
    gesehen = []
    echt = dirigent.plan

    def plan(soll, ist, *a, **k):
        gesehen.append(ist)
        return echt(soll, ist, *a, **k)
    monkeypatch.setattr(dirigent, "plan", plan)
    w.kette(970, 971)
    assert w.lauf(t + 10 * MIN) == 0
    assert gesehen and all(not i["sitzungen"] for i in gesehen)
    assert w.umsetzungen(970)  # der einzige Platz auf dem Server war frei
    from test_dirigent_dienst_895 import _protokoll
    arten = [z["aktion"].get("art") for z in _protokoll(w.ordner)
             if z["aktion"].get("pane") == pane]
    assert not {"anstossen", "melden_haenger", "melden_steht", "melden_wartet",
                "schliessen"} & set(arten)
    assert pane not in w.zu_panes() and len(w.abschluss_starts()) == 1


def test_ac11_auftrag_bleibt_mit_abschluss_bis_sitzung_zu(tmp_path, monkeypatch):
    """#936 statt Leiste: Stand mit `abschluss`, Abmeldung erst nach der Abschluss-Sitzung."""
    import dirigent_leiste
    w = AWelt(tmp_path, monkeypatch)
    herdr = Herdr()
    monkeypatch.setattr(dirigent_leiste, "herdr", herdr)
    key = f"epic:{EKEY}"

    def stand():
        pfad = w.ordner / "stand.json"
        return json.loads(pfad.read_text()) if pfad.exists() else {}

    def da():
        return key in {a["schluessel"] for a in w.dd.auftrag_list()}

    t, pane = _abschluss_laeuft(w)
    for i in (1, 2):
        assert w.lauf(t + i * 10 * MIN) == 0
    t += 20 * MIN
    assert da() and stand()[key]["abschluss"] is True
    t = _vorgestellt(w, t)  # Epic zu, Sitzung offen: Auftrag bleibt
    assert w.lauf(t + 5 * MIN) == 0
    assert da() and stand()[key]["abschluss"] is True
    w.ergebnis(EPIC, BESTAETIGT, t + 6 * MIN)
    w.panes[pane] = "idle"
    for i in (1, 2, 3):
        assert w.lauf(t + i * 10 * MIN) == 0
    assert pane in w.zu_panes()
    assert not da() and key not in stand()
    assert herdr.creates() == []


# --- AC-12: Befehl `abschluss` ------------------------------------------------------------------

def test_ac12_befehl_geschlossenes_epic_genau_eine_sitzung(tmp_path, monkeypatch):
    import dirigent
    w = AWelt(tmp_path, monkeypatch, status={EPIC: "closed", 951: "closed", 952: "closed"})
    w.epic()
    for i in (0, 1, 2):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    assert not w.abschluss_starts() and not w.epic_starts()  # geschlossen: loest nichts aus
    w.epic()  # #936: der erledigte Auftrag hat sich abgemeldet; fuer den Befehl neu eintragen
    assert dirigent.main(["dirigent.py", "abschluss", EKEY]) == 0
    for i in (3, 4, 5, 6):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    starts = w.abschluss_starts()
    assert len(starts) == 1 and starts[0]["machine"] in (None, "Server")
    assert not w.epic_auf() and w.status[EPIC] == "closed"
    # #936: angeforderter bzw. laufender Abschluss haelt den Auftrag (keine Abmeldung davor)
    assert f"epic:{EKEY}" in {x["schluessel"] for x in w.dd.auftrag_list()}


@pytest.mark.parametrize("fall", ["ohne_auftrag", "teil_offen", "ungueltig"])
def test_ac12_befehl_ohne_auftrag_oder_offene_teile_fehler(tmp_path, monkeypatch, fall):
    import dirigent
    status = {EPIC: "closed", 951: "closed", 952: "open" if fall == "teil_offen" else "closed"}
    w = AWelt(tmp_path, monkeypatch, status=status)
    if fall != "ohne_auftrag":
        w.epic()
    ziel = {"ohne_auftrag": EKEY, "teil_offen": EKEY, "ungueltig": "kein-schluessel"}[fall]
    assert dirigent.main(["dirigent.py", "abschluss", ziel]) == 1
    for i in (0, 1, 2):
        w.lauf(JETZT + i * 10 * MIN)
    assert not w.abschluss_starts()
    assert not w.epic_auf() and w.status[EPIC] == "closed"


def test_ac12_update_schon_geschlossene_epics_loesen_nichts_aus(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch, status={EPIC: "closed", 951: "closed", 952: "closed"})
    w.ordner.mkdir(parents=True, exist_ok=True)
    (w.ordner / "epic_abnahmen.json").write_text(json.dumps(
        {EKEY: {"status": "erreicht", "seit": JETZT - TAG, "po": "Erfundener Satz.",
                "teile": [951, 952]}}))
    w.epic()
    for i in range(0, 5):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    assert not w.abschluss_starts() and not w.epic_starts()
    assert not w.geschlossen and not w.epic_auf() and not w.meldungen


# --- Rein: Ergebnis lesen, Stoerungstext ---------------------------------------------------------

def test_ergebnis_rein():
    import dirigent_abschluss as dab
    seit = JETZT - 10 * MIN

    def k(text, dt=MIN, rolle="OWNER"):
        return {"rolle": rolle, "text": text, "zeit": seit + dt}
    assert dab.ergebnis([], seit, JETZT) is None
    assert dab.ergebnis([k(BERICHT, -MIN)], seit, JETZT) is None  # vor dem Start
    assert dab.ergebnis([k(BERICHT, rolle="CONTRIBUTOR")], seit, JETZT) is None
    assert dab.ergebnis([k(BERICHT, rolle="NONE")], seit, JETZT) is None
    assert dab.ergebnis([k("Vorweg\n" + BERICHT)], seit, JETZT) is None
    assert dab.ergebnis([k(ERREICHT)], seit, JETZT) is None  # Epic-Abnahme zaehlt hier nicht
    e = dab.ergebnis([k(BERICHT, rolle="MEMBER")], seit, JETZT)
    assert e["wert"] == "vorgestellt" and e["po"] == PO_ABSCHLUSS
    assert abs(float(e["zeit"]) - (seit + MIN)) < 1
    e = dab.ergebnis([k(BESTAETIGT, rolle="COLLABORATOR")], seit, JETZT)
    assert e["wert"] == "bestaetigt"
    assert dab.ergebnis([k("Epic-Abschluss: bestaetigt")], seit, JETZT)["wert"] == "bestaetigt"
    assert dab.ergebnis([k(EINWAENDE)], seit, JETZT)["wert"] == "einwaende"
    assert dab.ergebnis([k("Epic-Abschluss: Einwaende\n- x")], seit, JETZT)["wert"] == \
        "einwaende"
    # der juengste gueltige entscheidet; ein ungueltiger juengerer verdraengt ihn nicht
    folge = [k(BERICHT, MIN), k(BESTAETIGT, 2 * MIN), k("Danke!", 3 * MIN)]
    assert dab.ergebnis(folge, seit, JETZT)["wert"] == "bestaetigt"
    folge = [k(BERICHT, MIN), k(EINWAENDE, 2 * MIN, rolle="NONE")]
    assert dab.ergebnis(folge, seit, JETZT)["wert"] == "vorgestellt"


def test_stoerung_hat_erwartete_entscheidung():
    import dirigent_stoerung as ds
    assert ds.ENTSCHEIDUNG.get("abschluss_ohne_bericht")


# --- Nachbesserung nach Gegenpruefung (F002, F003) ---------------------------------------------

def test_f002_bestaetigt_ohne_bericht_schliesst_epic_nicht(tmp_path, monkeypatch):
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    w.ergebnis(EPIC, BESTAETIGT, t + MIN)  # kein `vorgestellt` davor
    w.panes[pane] = "idle"
    for dt in (10, 20):
        assert w.lauf(t + dt * MIN) == 0
    assert not w.geschlossen and w.status[EPIC] == "open" and not w.ok_meldungen()
    assert pane not in w.zu_panes()
    w.ergebnis(EPIC, BERICHT, t + 25 * MIN)  # Bericht kommt nach: jetzt gilt er
    assert w.lauf(t + 30 * MIN) == 0
    assert len(w.epic_zu()) == 1 and len(w.ok_meldungen()) == 1


def test_f003_befehl_bei_laufender_sitzung_ueberschreibt_nichts(tmp_path, monkeypatch):
    import dirigent
    w = AWelt(tmp_path, monkeypatch)
    t, pane = _abschluss_laeuft(w)
    vorher = w.epic_ablage()[EKEY]["abschluss"]
    assert vorher["status"] == "laeuft" and vorher["pane"] == pane
    assert dirigent.main(["dirigent.py", "abschluss", EKEY]) == 1
    assert w.epic_ablage()[EKEY]["abschluss"] == vorher
    for dt in (10, 20):
        assert w.lauf(t + dt * MIN) == 0
    assert len(w.abschluss_starts()) == 1
