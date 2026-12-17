"""#1144: Stillstand ohne Aufgabennummer erreicht den PO.

Spec: docs/specs/fast/fix-1144-stillstand-po-frage.md (AC-1 bis AC-10).

Stoerungen ohne eigene Aufgabennummer (`stillstand`, `fehler`) bekommen ein Anker-Issue
(Epic: das Epic-Issue; Kette: das erste offene Glied). Dorthin gehen Ergebnis-Kommentar und
Schlussfrage; der Fall steht danach als "wartet auf dich" in `wartet.json`, `stand.json` und
Lagebild. Laeufe ueber `dirigent_dienst.run`, Attrappen aus den #943-Tests.
"""

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402
from test_dirigent_po_943 import (  # noqa: E402
    MIN, _herdr_attrappen, _starts_mit_pane, _stillstand_fragen, _stoerungen)

REPO = "henemm-infra"
KETTE = f"kette:{REPO}#888>{REPO}#889"
EPIC = f"epic:{REPO}#431"
GESCHLOSSEN_PRAEFIX = "Fragesitzung vom Dirigenten geschlossen"
FEHLER_TEXT = "Soll/Ist nicht ermittelt"


# --- Hilfen -----------------------------------------------------------------------

class Welt:
    """Dienst mit Attrappen: Kommentare ins Issue, Kommentare aus dem Issue, Starts, herdr."""

    def __init__(self, tmp_path, monkeypatch, status, glieder=("#888", "#889"),
                 lesen=("weg", ""), epic_soll=None):
        import dirigent
        import dirigent_abschluss
        import dirigent_epic
        import dirigent_stoerung
        self.status = status
        self.dd, self.ordner, _log = _umgebung(tmp_path, monkeypatch, status=status)
        monkeypatch.setattr(dirigent, "plan", lambda *a, **k: [])  # nichts startet
        monkeypatch.setattr(dirigent_epic, "lauf", lambda e, r, j: (True, []))
        monkeypatch.setattr(dirigent_abschluss, "lauf", lambda e, r, j: (True, []))
        if epic_soll is not None:
            monkeypatch.setattr(self.dd, "epic_soll", lambda repo, epic: [dict(s) for s in epic_soll])
        self.gesendet = []  # (repo, n, text)

        def kommentieren(repo, n, text):
            self.gesendet.append((repo, int(n), text))
            return True, "ok"
        monkeypatch.setattr(self.dd, "issue_kommentar", kommentieren)
        self.antworten = {}  # (repo, n) -> [{"text", "zeit"}]
        self.gelesen = []
        monkeypatch.setattr(dirigent_stoerung, "kommentare", self._kommentare)
        self.starts = _starts_mit_pane(monkeypatch)
        self.herdr, self.zustand = _herdr_attrappen(monkeypatch, lesen=lesen)
        # #943/AC-1: kein Telegram; Meldungen an den PO liefen ueber send.sh
        self.senden_log = tmp_path / "senden.log"
        skript = tmp_path / "send.sh"
        skript.write_text(f"#!/bin/sh\necho \"$@\" >> {self.senden_log}\nexit 0\n")
        skript.chmod(0o755)
        monkeypatch.setenv("OPENSPEC_DIRIGENT_MELDEN", str(skript))
        self.dd.auftrag_add(REPO, list(glieder))

    def _kommentare(self, repo, n):
        self.gelesen.append((repo, int(n)))
        return list(self.antworten.get((repo, int(n)), []))

    def lauf(self, minuten: float) -> int:
        return self.dd.run(jetzt=JETZT + minuten * MIN)

    def schlussfragen(self) -> list:
        return [(r, n, t) for r, n, t in self.gesendet if not t.startswith(GESCHLOSSEN_PRAEFIX)]

    def bis_schlussfrage(self) -> float:
        """Stillstand ab Minute 0; drei Fragesitzungen ohne Ergebnis (Pane weg), danach ist
        die Schlussfrage faellig. Rueckgabe: Minute des letzten Laufs."""
        for t in (0, 15, 17, 19, 21):
            self.lauf(t)
        assert len(_stillstand_fragen(self.starts)) == 3
        return 21

    def datei(self, name, vorgabe=None):
        pfad = self.ordner / name
        return json.loads(pfad.read_text()) if pfad.exists() else vorgabe

    def schreiben(self, name, daten):
        self.ordner.mkdir(parents=True, exist_ok=True)
        (self.ordner / name).write_text(json.dumps(daten))


def _wartet_issues(welt) -> list:
    return [str(w.get("issue")) for w in welt.datei("wartet.json", [])]


def _lagebild_wartet(welt) -> list:
    daten = welt.datei("lagebild.json", {}) or {}
    return [f"{z.get('repo')}#{z.get('n')}" for v in daten.get("vorhaben") or []
            for z in v.get("zeilen") or [] if z.get("zustand") == "wartet_auf_po"]


def _stillstand_key(schluessel: str) -> str:
    import dirigent_po
    return f"{schluessel}|stillstand|{dirigent_po.STILLSTAND_TEXT}"


def _altbestand(welt, schluessel, art_text, **extra):
    """Stoerungs-Eintrag nach drei Anlaeufen ohne Ergebnis (Fragesitzung zu)."""
    eintrag = {"seit": JETZT - 3600, "anlauf": 3, "geschlossen": JETZT - 600,
               "rechner": "iMac", "issue": ""}
    eintrag.update(extra)
    welt.schreiben("stoerungen.json", {f"{schluessel}|{art_text}": eintrag})


# --- AC-1: Epic -> Schlussfrage am Epic-Issue -----------------------------------------

def test_ac1_epic_stillstand_schlussfrage_am_epic_genau_einmal_ohne_telegram(
        tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={431: "open", 900: "open"}, glieder=("#431",),
                epic_soll=[{"n": 900, "status": "open", "pr_offen": False, "labels": [],
                            "vorgaenger": []}])
    t = welt.bis_schlussfrage()
    for extra in (2, 4, 30):
        welt.lauf(t + extra)
    fragen = welt.schlussfragen()
    assert [(r, n) for r, n, _ in fragen] == [(REPO, 431)], welt.gesendet
    assert len(_stillstand_fragen(welt.starts)) == 3  # keine weitere Sitzung
    assert not welt.senden_log.exists() or welt.senden_log.read_text() == ""


# --- AC-2: Kette ohne Epic -> erstes offenes Glied ----------------------------------------

def test_ac2_kette_schlussfrage_am_ersten_offenen_glied(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "closed", 889: "open"})
    t = welt.bis_schlussfrage()
    welt.lauf(t + 2)
    welt.lauf(t + 4)
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 889)], welt.gesendet


# --- AC-3: Wartet-Eintrag in wartet.json, stand.json, Lagebild ------------------------------

def test_ac3_nach_schlussfrage_genau_ein_wartet_eintrag_ueberall(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    t = welt.bis_schlussfrage()
    welt.lauf(t + 2)
    anker = f"{REPO}#888"
    assert _wartet_issues(welt).count(anker) == 1, welt.datei("wartet.json")
    assert welt.datei("stand.json", {})[KETTE]["wartet_auf_po"] == [anker]
    assert _lagebild_wartet(welt) == [anker]


def test_ac3_offene_frage_am_anker_genau_ein_wartet_eintrag(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                lesen=("blocked", ""))
    welt.lauf(0)
    welt.lauf(15)  # erste Fragesitzung
    assert len(_stillstand_fragen(welt.starts)) == 1
    welt.lauf(17)  # Sitzung fragt den PO (blocked)
    welt.lauf(19)
    anker = f"{REPO}#888"
    assert _wartet_issues(welt).count(anker) == 1, welt.datei("wartet.json")
    assert welt.datei("stand.json", {})[KETTE]["wartet_auf_po"] == [anker]
    assert _lagebild_wartet(welt) == [anker]


# --- AC-4: Ergebnis der Fragesitzung als Kommentar am Anker -------------------------------

def test_ac4_ergebnis_der_fragesitzung_am_anker_issue(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"},
                lesen=("idle", "Ursache gefunden, nichts weiter zu tun"))
    welt.lauf(0)
    welt.lauf(15)  # Fragesitzung startet
    welt.lauf(17)  # idle seit Minute 17
    welt.lauf(47)  # 30 min idle -> schliessen mit Kommentar
    zu = [z for z in _protokoll(welt.ordner)
          if z["aktion"].get("art") == "fragesitzung_schliessen"]
    assert zu, "Fragesitzung nicht geschlossen"
    assert zu[0]["aktion"].get("kommentar") != "kein Issue"
    ergebnis = [(r, n) for r, n, t in welt.gesendet if t.startswith(GESCHLOSSEN_PRAEFIX)]
    assert ergebnis == [(REPO, 888)], welt.gesendet
    assert "Ursache gefunden" in [t for r, n, t in welt.gesendet
                                  if t.startswith(GESCHLOSSEN_PRAEFIX)][0]


# --- AC-5: Text der Schlussfrage ------------------------------------------------------------

def test_ac5_text_der_schlussfrage(tmp_path, monkeypatch):
    import dirigent_stoerung
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    welt.bis_schlussfrage()
    fragen = welt.schlussfragen()
    assert len(fragen) == 1, welt.gesendet
    text = fragen[0][2]
    klein = text.lower()
    assert "Vorhaben steht still" in text
    assert "nochmal" in klein
    assert re.search(r"nicht[^.?!]*schlie(ß|ss)|schlie(ß|ss)[^.?!]*nicht", klein), text
    assert not re.search(r"(dann|bitte)\s+schlie(ß|ss)e?\s+(bitte\s+)?(dieses|das)\s+issue"
                         r"(?!\s+nicht)", klein), text
    assert text != dirigent_stoerung.PO_FRAGE


# --- AC-6: "nochmal" am Anker -> neue Fragesitzung mit Anlauf 1 -------------------------------

def test_ac6_nochmal_am_anker_startet_neue_fragesitzung_anlauf_1(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    t = welt.bis_schlussfrage()
    assert len(welt.schlussfragen()) == 1
    welt.antworten[(REPO, 888)] = [{"text": "nochmal bitte", "zeit": JETZT + (t + 1) * MIN}]
    welt.lauf(t + 2)
    fragen = _stillstand_fragen(welt.starts)
    assert len(fragen) == 4
    assert "Anlauf" not in fragen[-1]["prompt"]
    assert (REPO, 888) in welt.gelesen
    eintrag = _stoerungen(welt.ordner)[_stillstand_key(KETTE)]
    assert eintrag.get("anlauf") == 1 and not eintrag.get("erschoepft")


# --- AC-7: Altbestand `ohne_issue` -> Schlussfrage wird nachgeholt ------------------------------

def test_ac7_altbestand_ohne_issue_holt_schlussfrage_nach(tmp_path, monkeypatch):
    import dirigent_po
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    _altbestand(welt, KETTE, f"stillstand|{dirigent_po.STILLSTAND_TEXT}",
                ohne_issue=JETZT - 300)
    welt.schreiben("po.json", {"stillstand": {KETTE: JETZT - 3600}})
    welt.lauf(0)
    welt.lauf(2)
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 888)], welt.gesendet


# --- AC-8: Anker geschlossen -> einmal am neuen ersten offenen Glied ------------------------------

def test_ac8_geschlossener_anker_wandert_zum_naechsten_glied(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    t = welt.bis_schlussfrage()
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 888)], welt.gesendet
    welt.status[888] = "closed"
    for extra in (2, 4, 6):
        welt.lauf(t + extra)
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 888), (REPO, 889)], \
        welt.gesendet
    wartet = _wartet_issues(welt)
    assert f"{REPO}#888" not in wartet
    assert wartet.count(f"{REPO}#889") == 1


# --- AC-9: `fehler` bei Ausfall: wartet.json bleibt, Anker kommt einmal dazu ----------------------

def _ausfall(welt, monkeypatch):
    def kaputt(auftrag, soll, jetzt):
        raise RuntimeError("Ist kaputt")
    monkeypatch.setattr(welt.dd, "ist_sammeln", kaputt)


def test_ac9_fehler_bei_ausfall_behaelt_wartet_und_ergaenzt_anker(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    alt = [{"issue": f"{REPO}#777", "rechner": "iMac"}]
    welt.schreiben("wartet.json", alt)
    _altbestand(welt, KETTE, f"fehler|{FEHLER_TEXT}")
    _ausfall(welt, monkeypatch)
    assert welt.lauf(0) == 1
    assert welt.lauf(2) == 1
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 888)], welt.gesendet
    wartet = welt.datei("wartet.json", [])
    assert alt[0] in wartet
    assert _wartet_issues(welt).count(f"{REPO}#888") == 1
    assert len(wartet) == 2


# --- AC-10: Issue-Status nicht lesbar -> nichts senden, naechster Lauf erneut ---------------------

def test_ac10_status_nicht_lesbar_sendet_nichts_und_versucht_erneut(tmp_path, monkeypatch):
    from test_dirigent_dienst_895 import _status
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    _altbestand(welt, KETTE, f"fehler|{FEHLER_TEXT}")

    def unlesbar(repo, n):
        raise RuntimeError("gh weg")
    monkeypatch.setattr(welt.dd, "issue_status", unlesbar)
    welt.lauf(0)
    welt.lauf(2)
    assert welt.schlussfragen() == []
    eintrag = _stoerungen(welt.ordner)[f"{KETTE}|fehler|{FEHLER_TEXT}"]
    assert not eintrag.get("erschoepft")
    # Status wieder lesbar, Ist weiter kaputt: jetzt kommt die Schlussfrage am Anker
    monkeypatch.setattr(welt.dd, "issue_status", _status(welt.status))
    _ausfall(welt, monkeypatch)
    welt.lauf(4)
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 888)], welt.gesendet


# --- Gegenpruefung (F001-F003) --------------------------------------------------------------

def _epic_welt(tmp_path, monkeypatch):
    return Welt(tmp_path, monkeypatch, status={431: "closed", 900: "open"}, glieder=("#431",),
                epic_soll=[{"n": 900, "status": "open", "pr_offen": False, "labels": [],
                            "vorgaenger": []}])


def test_f001_geschlossenes_epic_als_anker_fragt_nur_einmal_stillstand(tmp_path, monkeypatch):
    welt = _epic_welt(tmp_path, monkeypatch)
    t = welt.bis_schlussfrage()
    for extra in range(2, 22, 2):
        welt.lauf(t + extra)
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 431)], welt.gesendet
    assert len(_stillstand_fragen(welt.starts)) == 3


def test_f001_geschlossenes_epic_als_anker_fragt_nur_einmal_fehler(tmp_path, monkeypatch):
    welt = _epic_welt(tmp_path, monkeypatch)
    _altbestand(welt, EPIC, f"fehler|{FEHLER_TEXT}")
    _ausfall(welt, monkeypatch)
    for t in range(0, 20, 2):
        welt.lauf(t)
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 431)], welt.gesendet


def test_f002_ausfall_traegt_anker_in_stand_und_lagebild(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    welt.lauf(0)  # Stand und Lagebild des Auftrags liegen vor
    zeilen_vorher = len(welt.datei("lagebild.json")["vorhaben"][0]["zeilen"])
    _altbestand(welt, KETTE, f"fehler|{FEHLER_TEXT}")
    _ausfall(welt, monkeypatch)
    welt.lauf(2)
    welt.lauf(4)
    anker = f"{REPO}#888"
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 888)], welt.gesendet
    assert welt.datei("stand.json", {})[KETTE]["wartet_auf_po"] == [anker]
    assert _lagebild_wartet(welt) == [anker]
    vorhaben = welt.datei("lagebild.json")["vorhaben"][0]
    assert vorhaben.get("ausfall") and len(vorhaben["zeilen"]) == zeilen_vorher


def test_f003_ausfall_anker_wandert_ersetzt_alte_wartezeile(tmp_path, monkeypatch):
    welt = Welt(tmp_path, monkeypatch, status={888: "open", 889: "open"})
    alt = {"issue": f"{REPO}#777", "rechner": "iMac"}
    welt.schreiben("wartet.json", [alt])
    _altbestand(welt, KETTE, f"fehler|{FEHLER_TEXT}")
    _ausfall(welt, monkeypatch)
    welt.lauf(0)
    assert _wartet_issues(welt).count(f"{REPO}#888") == 1
    welt.status[888] = "closed"
    welt.lauf(2)
    welt.lauf(4)
    assert [(r, n) for r, n, _ in welt.schlussfragen()] == [(REPO, 888), (REPO, 889)], \
        welt.gesendet
    wartet = welt.datei("wartet.json", [])
    assert alt in wartet
    assert sorted(_wartet_issues(welt)) == [f"{REPO}#777", f"{REPO}#889"]
