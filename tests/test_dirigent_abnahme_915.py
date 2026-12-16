"""#915: Dirigent nimmt jedes Issue gegen sein eigentliches Ziel ab.

Spec: docs/specs/fast/dirigent-abnahme-915.md (AC-1 bis AC-12; AC-13 liegt in henemm-infra).

Vertraege, die diese Tests festlegen:
- Neues Modul `core/hooks/dirigent_abnahme.py`; Ablage `abnahmen.json` im Datenordner des
  Dienstes: `repo#n` -> {status, versuche, seit, pane, rechner, befund, ...}.
- Austauschbare I/O-Stellen (Modulattribute, zur Laufzeit nachgeschlagen):
  `verknuepfte_prs(repo, n) -> [{"nummer", "gemergt", "offen", "gemergt_um", "specs":
  {pfad: text}}]`, `hat_release_workflow(repo) -> bool`, `letztes_release(repo) -> float |
  None`, `kommentare(repo, n) -> [{"rolle", "text", "zeit"}]`, `issue_oeffnen(repo, n) ->
  (ok, grund)`; Kommentare des Dienstes ueber `dirigent_dienst.issue_kommentar`; Sitzungen
  ueber `herdr_bridge.start_session_remote`, `pane_lesen`, `close_pane_workspace`.
- `dirigent_dienst.issue_status` liefert zusaetzlich `grund` (GitHub `state_reason`).
- Rein: `dirigent_abnahme.vorpruefung(prs, release_yml, letztes, jetzt) -> (art, text)`,
  `dirigent_abnahme.ergebnis(kommentare, seit) -> (wert, text) | None`.
- Soll-Eintraege tragen `abnahme` (Status); `dirigent.plan()` zaehlt ein geschlossenes Issue
  nur ohne Angabe oder mit `erreicht` als fertig; `po` startet nicht.
- Protokoll-Arten `abnahme_vorpruefung`, `abnahme_starten`, `abnahme_oeffnen`,
  `abnahme_schliessen`; Stoerung `abnahme_ohne_ergebnis` (Fragesitzung nach #897).
- CLI `dirigent.py abnahme neu <repo>#<n>`.

Alles ueber Attrappen: kein echtes herdr, kein gh. Jeder Ablauf ueber mehrere `run`-Laeufe.
"""

import copy
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402
from test_dirigent_stoerung_897 import _sitzung  # noqa: E402

REPO = "henemm-infra"
KEY = f"{REPO}#888"
MIN = 60


# --- Attrappen-Welt ---------------------------------------------------------

class Welt:
    """Datenordner, gh-Abfragen, herdr-Sitzungen und Panes als Attrappen."""

    def __init__(self, tmp_path, monkeypatch, status, rechner="Server"):
        import dirigent_abnahme as da
        import herdr_bridge
        dd, ordner, _log = _umgebung(tmp_path, monkeypatch, rechner=rechner)
        self.dd, self.da, self.ordner, self.mp = dd, da, ordner, monkeypatch
        self.status = dict(status)
        self.grund, self.prs, self.kommentare = {}, {}, {}
        self.release_yml, self.release = False, None
        self.panes, self.starts, self.oeffnen, self.gesendet, self.zu = {}, [], [], [], []
        self.fehler = set()
        monkeypatch.setattr(dd, "issue_status", self._issue_status)
        monkeypatch.setattr(dd, "issue_kommentar", self._kommentar)
        monkeypatch.setattr(da, "verknuepfte_prs", self._prs)
        monkeypatch.setattr(da, "hat_release_workflow", lambda repo: self.release_yml)
        monkeypatch.setattr(da, "letztes_release", lambda repo: self.release)
        monkeypatch.setattr(da, "kommentare", self._kommentare)
        monkeypatch.setattr(da, "issue_oeffnen", self._oeffnen)
        monkeypatch.setattr(herdr_bridge, "start_session_remote", self._start)
        monkeypatch.setattr(herdr_bridge, "pane_lesen", self._lesen)
        # #943: in jeder Pane laeuft ein Agent (kein verwaister Bereich)
        monkeypatch.setattr(herdr_bridge, "kein_agent", lambda pane, machine=None: False)
        monkeypatch.setattr(herdr_bridge, "close_pane_workspace", self._zu)

    # I/O-Attrappen
    def _issue_status(self, repo, n):
        if "status" in self.fehler:
            raise RuntimeError("gh kaputt")
        return {"status": self.status[int(n)], "pr_offen": False, "labels": [],
                "grund": self.grund.get(int(n))}

    def _kommentar(self, repo, n, text):
        self.gesendet.append((repo, int(n), text))
        return True, "ok"

    def _prs(self, repo, n):
        if "prs" in self.fehler:
            raise RuntimeError("gh kaputt")
        return copy.deepcopy(self.prs.get(int(n), []))

    def _kommentare(self, repo, n):
        if "kommentare" in self.fehler:
            raise RuntimeError("gh kaputt")
        return list(self.kommentare.get(int(n), []))

    def _oeffnen(self, repo, n):
        self.oeffnen.append((repo, int(n)))
        if "oeffnen" in self.fehler:
            return False, "gh kaputt"
        self.status[int(n)] = "open"
        return True, "ok"

    def _start(self, prompt, cwd, label, machine, model=None, info=None, track=True):
        self.starts.append({"prompt": prompt, "label": label, "machine": machine,
                            "model": model, "track": track})
        if f"start:{str(label).split('#')[-1]}" in self.fehler:
            return False, "herdr kaputt"
        if isinstance(info, dict):
            pane = f"p{len(self.starts)}"
            info["pane"], info["workspace"] = pane, f"w{len(self.starts)}"
            self.panes[pane] = "working"
        return True, "gestartet"

    def _lesen(self, pane, machine=None):
        if "lesen" in self.fehler:
            return None
        st = self.panes.get(pane, "weg")
        return st, "" if st == "weg" else "letzte Ausgabe"

    def _zu(self, pane, machine=None):
        self.zu.append((pane, machine))
        if "zu" in self.fehler:
            return False, "zu kaputt"
        self.panes[pane] = "weg"
        return True, "zu"

    # Bedienung und Auswertung
    def kette(self, *nummern):
        self.dd.auftrag_add(REPO, [f"#{n}" for n in nummern])

    def lauf(self, t):
        return self.dd.run(jetzt=t)

    def ergebnis(self, n, text, zeit, rolle="OWNER"):
        self.kommentare.setdefault(n, []).append({"rolle": rolle, "text": text, "zeit": zeit})

    def abnahmen(self):
        return [s for s in self.starts if str(s["label"]).startswith("Abnahme")]

    def fragen(self):
        return [s for s in self.starts if str(s["label"]).startswith("Frage")]

    def umsetzungen(self, n):
        return [s for s in self.starts if s["label"] == f"#{n}"]

    def ablage(self):
        pfad = self.ordner / "abnahmen.json"
        return json.loads(pfad.read_text()) if pfad.exists() else {}

    def eintrag(self, n=888):
        return self.ablage()[f"{REPO}#{n}"]

    def ablage_schreiben(self, daten):
        self.ordner.mkdir(parents=True, exist_ok=True)
        (self.ordner / "abnahmen.json").write_text(json.dumps(daten))

    def wartet(self):
        pfad = self.ordner / "wartet.json"
        return json.loads(pfad.read_text()) if pfad.exists() else []

    def zeilen(self, art):
        return [z for z in _protokoll(self.ordner) if z["aktion"].get("art") == art]


def _bis_laeuft(w, t0=JETZT):
    """Kette #888 > #889: erster Lauf sieht beide offen, dann schliesst #888 und die
    Abnahmesitzung startet. Rueckgabe: Zeit des Starts."""
    w.kette(888, 889)
    assert w.lauf(t0) == 0
    w.status[888] = "closed"
    t = t0 + 10 * MIN
    assert w.lauf(t) == 0
    assert w.eintrag()["status"] == "laeuft"
    return t


def _pr(nummer=5, gemergt=True, offen=False, um=None, specs=None):
    return {"nummer": nummer, "gemergt": gemergt, "offen": offen,
            "gemergt_um": um if gemergt else None, "specs": dict(specs or {})}


# --- AC-1: genau eine Abnahmesitzung -----------------------------------------

def test_ac1_genau_eine_abnahme_auch_in_zwei_auftraegen(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open", 890: "open"})
    w.kette(888, 889)
    w.kette(890, 888)
    assert w.lauf(JETZT) == 0
    assert w.eintrag()["status"] == "offen"
    assert not w.abnahmen()
    w.status[888] = "closed"
    for i in range(1, 5):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    ab = w.abnahmen()
    assert len(ab) == 1
    assert ab[0]["label"] == "Abnahme #888" and ab[0]["model"] == "opus"
    assert ab[0]["machine"] == "iMac" and ab[0]["track"] is False
    prompt = ab[0]["prompt"]
    assert "Abnahme: erreicht" in prompt and "Abnahme: nicht erreicht" in prompt
    assert "keinen verknuepften PR" in prompt  # Abweichung 3: Sitzung entscheidet
    e = w.eintrag()
    assert e["status"] == "laeuft" and e["pane"] and e["rechner"] == "iMac"
    assert len(w.zeilen("abnahme_starten")) == 1


# --- AC-2: schon zu / not planned ----------------------------------------------

def test_ac2_beim_ersten_lauf_schon_geschlossen_keine_abnahme(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "closed", 889: "open"})
    w.kette(888, 889)
    for i in range(3):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    assert not w.abnahmen()
    assert w.umsetzungen(889)  # Vorgaenger zaehlt wie bisher als fertig
    assert KEY not in w.ablage()


def test_ac2_not_planned_zaehlt_sofort_als_fertig(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    w.kette(888, 889)
    assert w.lauf(JETZT) == 0
    w.status[888], w.grund[888] = "closed", "not_planned"
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert w.lauf(JETZT + 20 * MIN) == 0
    assert not w.abnahmen()
    assert w.umsetzungen(889)
    assert KEY not in w.ablage()


# --- AC-3: Vorpruefung mit Befund ------------------------------------------------

@pytest.mark.parametrize("fall", ["nicht_gemergt", "release_fehlt"])
def test_ac3_vorpruefung_befund_ohne_sitzung(tmp_path, monkeypatch, fall):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    w.kette(888, 889)
    assert w.lauf(JETZT) == 0
    merge = JETZT + 5 * MIN
    if fall == "nicht_gemergt":
        w.prs[888] = [_pr(gemergt=False, offen=True)]
    else:
        w.prs[888] = [_pr(um=merge)]
        w.release_yml, w.release = True, JETZT - 3600
    w.status[888] = "closed"
    assert w.lauf(merge + 31 * MIN) == 0
    assert not w.abnahmen()
    assert w.oeffnen == [(REPO, 888)]
    e = w.eintrag()
    assert e["status"] == "nicht_erreicht" and e["versuche"] == 1
    assert len(w.gesendet) == 1
    text = w.gesendet[0][2]
    assert text.splitlines()[0] == "Abnahme: nicht erreicht"
    stichwort = {"nicht_gemergt": "#5", "release_fehlt": "Release"}[fall]
    assert stichwort in text
    assert w.zeilen("abnahme_vorpruefung")
    assert w.lauf(merge + 41 * MIN) == 0
    assert len(w.oeffnen) == 1 and len(w.gesendet) == 1


def test_ac3_vorpruefung_ohne_befund_startet_sitzung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    w.kette(888, 889)
    assert w.lauf(JETZT) == 0
    merge = JETZT + 5 * MIN
    w.prs[888] = [_pr(nummer=4, gemergt=False, offen=False),  # verworfener PR
                  _pr(um=merge, specs={"docs/specs/fast/x.md":
                                       "## Definition of Done\n- [x] alles\n"})]
    w.release_yml, w.release = True, merge + 60
    w.status[888] = "closed"
    assert w.lauf(merge + 10 * MIN) == 0
    assert len(w.abnahmen()) == 1 and not w.oeffnen and not w.gesendet
    assert "keinen verknuepften PR" not in w.abnahmen()[0]["prompt"]


# --- #944: offene DoD-Kaestchen sind nur ein Hinweis -------------------------------

_DOD_OFFEN = ("# X\n## Definition of Done\n- [x] Tests gruen\n- [ ] Echtlauf belegt\n"
              "## Acceptance Criteria\n- [ ] gehoert nicht zur DoD\n")


def test_944_ac2_ac3_dod_offen_startet_sitzung_mit_hinweis(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    w.kette(888, 889)
    assert w.lauf(JETZT) == 0
    merge = JETZT + 5 * MIN
    w.prs[888] = [_pr(um=merge, specs={"docs/specs/fast/x.md": _DOD_OFFEN})]
    w.status[888] = "closed"
    assert w.lauf(merge + 31 * MIN) == 0
    assert len(w.abnahmen()) == 1
    assert not w.oeffnen and not w.gesendet
    e = w.eintrag()
    assert e["status"] == "laeuft" and e.get("versuche", 0) == 0
    prompt = w.abnahmen()[0]["prompt"]
    assert "Echtlauf belegt" in prompt
    assert "gehoert nicht zur DoD" not in prompt
    assert "formale" in prompt.lower()
    assert "kein Grund" in prompt and "nicht erreicht" in prompt


def test_944_ac4_hinweis_nach_gezaehltem_versuch_erreicht(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)  # kein PR: Sitzung startet
    w.ergebnis(888, "Abnahme: nicht erreicht\nerster Befund", t + MIN)
    assert w.lauf(t + 10 * MIN) == 0
    assert w.eintrag()["versuche"] == 1 and w.oeffnen == [(REPO, 888)]
    w.prs[888] = [_pr(um=t + 15 * MIN, specs={"docs/specs/fast/x.md": _DOD_OFFEN})]
    w.status[888] = "closed"
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.abnahmen()) == 2
    e = w.eintrag()
    assert e["status"] == "laeuft" and e["versuche"] == 1
    assert len(w.oeffnen) == 1
    w.ergebnis(888, "Abnahme: erreicht\n\nZiel geprueft, Echtlauf belegt.", t + 21 * MIN)
    for dt in (30, 40):
        assert w.lauf(t + dt * MIN) == 0
        e = w.eintrag()
        assert e["status"] == "erreicht" and e["versuche"] == 1
    assert len(w.oeffnen) == 1
    assert not any("PO" in g[2] for g in w.gesendet)
    assert not any(x.get("issue") == KEY for x in w.wartet())


def test_vorpruefung_rein():
    import dirigent_abnahme as da
    jetzt = JETZT
    assert da.vorpruefung([], False, None, jetzt)[0] == "kein_pr"
    assert da.vorpruefung([_pr(gemergt=False, offen=True)], False, None, jetzt)[0] == "befund"
    assert da.vorpruefung([_pr(gemergt=False)], False, None, jetzt)[0] == "befund"
    assert da.vorpruefung([_pr(um=jetzt - 3600)], False, None, jetzt)[0] == "ok"
    assert da.vorpruefung([_pr(um=jetzt - 10 * MIN)], True, None, jetzt)[0] == "warten"
    assert da.vorpruefung([_pr(um=jetzt - 31 * MIN)], True, None, jetzt)[0] == "befund"
    assert da.vorpruefung([_pr(um=jetzt - 31 * MIN)], True, jetzt - 40 * MIN,
                          jetzt)[0] == "befund"
    assert da.vorpruefung([_pr(um=jetzt - 31 * MIN)], True, jetzt - 20 * MIN,
                          jetzt)[0] == "ok"
    # #944 AC-1: offene DoD-Kaestchen sind ein Hinweis, kein Befund
    art, text = da.vorpruefung([_pr(um=jetzt - 3600, specs={"docs/specs/fast/x.md":
                                                            _DOD_OFFEN})], False, None, jetzt)
    assert art == "hinweis"
    assert "Definition of Done" in text and "Echtlauf belegt" in text
    assert "gehoert nicht zur DoD" not in text


# --- AC-4: Abfrage scheitert / Release noch jung --------------------------------

def test_ac4_abfrage_scheitert_nichts_passiert_naechster_lauf_prueft(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    w.kette(888, 889)
    assert w.lauf(JETZT) == 0
    w.status[888] = "closed"
    w.fehler.add("prs")
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert not w.abnahmen() and not w.oeffnen and not w.gesendet
    assert w.eintrag()["status"] == "geschlossen"
    zeilen = w.zeilen("abnahme_vorpruefung")
    assert zeilen and zeilen[-1]["ergebnis"].startswith("fehler")
    w.fehler.clear()
    assert w.lauf(JETZT + 20 * MIN) == 0
    assert len(w.abnahmen()) == 1


def test_ac4_release_unter_30_min_wartet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    w.kette(888, 889)
    assert w.lauf(JETZT) == 0
    merge = JETZT + 5 * MIN
    w.prs[888] = [_pr(um=merge)]
    w.release_yml = True
    w.status[888] = "closed"
    for dt in (10, 20):
        assert w.lauf(merge + dt * MIN) == 0
        assert not w.abnahmen() and not w.oeffnen
        assert w.eintrag()["status"] == "geschlossen"
    w.release = merge + 25 * MIN
    assert w.lauf(merge + 26 * MIN) == 0
    assert len(w.abnahmen()) == 1 and not w.oeffnen


# --- AC-5: erreicht ---------------------------------------------------------------

def test_ac5_erreicht_nachfolger_startet_sitzung_wird_geschlossen(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)
    pane = w.eintrag()["pane"]
    assert w.lauf(t + 5 * MIN) == 0
    assert not w.umsetzungen(889)  # AC-11: geschlossen, nicht abgenommen
    w.ergebnis(888, "Abnahme: erreicht\n\nDienst laeuft, Beleg im Protokoll.", t + 6 * MIN)
    assert w.lauf(t + 10 * MIN) == 0
    e = w.eintrag()
    assert e["status"] == "erreicht" and "Beleg" in e["befund"]
    assert not w.zu  # Sitzung arbeitet noch
    w.panes[pane] = "idle"
    assert w.lauf(t + 20 * MIN) == 0
    assert w.umsetzungen(889)
    assert w.zu == [(pane, "iMac")]
    assert "pane" not in w.eintrag()
    assert w.lauf(t + 30 * MIN) == 0
    assert len(w.zu) == 1 and len(w.abnahmen()) == 1 and not w.oeffnen


# --- AC-6: erstes "nicht erreicht" -----------------------------------------------

def test_ac6_erstes_nicht_erreicht_oeffnet_und_startet_neu(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)
    pane = w.eintrag()["pane"]
    w.ergebnis(888, "Abnahme: nicht erreicht\nCron-Eintrag fehlt", t + MIN)
    w.panes[pane] = "done"
    assert w.lauf(t + 10 * MIN) == 0
    assert w.oeffnen == [(REPO, 888)]
    e = w.eintrag()
    assert e["status"] == "nicht_erreicht" and e["versuche"] == 1
    assert not w.gesendet  # die Sitzung hat kommentiert, der Dienst nicht
    assert w.zu == [(pane, "iMac")]
    vorher = len(w.umsetzungen(888))
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.umsetzungen(888)) == vorher + 1
    assert not w.umsetzungen(889)


# --- AC-7: zweites "nicht erreicht" -> PO ------------------------------------------

def test_ac7_zweites_nicht_erreicht_po_und_abnahme_neu(tmp_path, monkeypatch):
    import dirigent
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)
    w.ergebnis(888, "Abnahme: nicht erreicht\nerster Befund", t + MIN)
    assert w.lauf(t + 10 * MIN) == 0
    w.status[888] = "closed"
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.abnahmen()) == 2 and w.eintrag()["status"] == "laeuft"
    w.ergebnis(888, "Abnahme: nicht erreicht\nzweiter Befund", t + 21 * MIN)
    assert w.lauf(t + 30 * MIN) == 0
    e = w.eintrag()
    assert e["status"] == "po" and e["versuche"] == 2
    assert len(w.oeffnen) == 2
    po = [g for g in w.gesendet if "PO" in g[2]]
    assert len(po) == 1 and "abnahme neu" in po[0][2]
    for i, s in enumerate(w.starts, 1):  # #970: der PO-Fall wartet erst mit offener Frage
        if str(s["label"]).startswith("Frage") and f"p{i}" in w.panes:
            w.panes[f"p{i}"] = "blocked"
    assert w.lauf(t + 35 * MIN) == 0
    assert any(x.get("issue") == KEY for x in w.wartet())
    vorher = len(w.umsetzungen(888))
    assert w.lauf(t + 40 * MIN) == 0
    assert w.lauf(t + 50 * MIN) == 0
    assert len(w.umsetzungen(888)) == vorher
    assert w.eintrag()["status"] == "po" and len(w.gesendet) == 1
    assert any(x.get("issue") == KEY for x in w.wartet())
    assert dirigent.main(["dirigent.py", "abnahme", "neu", KEY]) == 0
    assert w.eintrag()["status"] == "offen"
    assert w.lauf(t + 60 * MIN) == 0
    assert len(w.umsetzungen(888)) == vorher + 1
    assert not any(x.get("issue") == KEY for x in w.wartet())


def test_ac7_abnahme_neu_cli_fehler(tmp_path, monkeypatch):
    import dirigent
    w = Welt(tmp_path, monkeypatch, {888: "open"})
    w.ablage_schreiben({KEY: {"status": "erreicht", "versuche": 0, "seit": JETZT}})
    assert dirigent.main(["dirigent.py", "abnahme", "neu", f"{REPO}#999"]) == 1
    assert dirigent.main(["dirigent.py", "abnahme", "neu", "quatsch"]) == 1
    assert dirigent.main(["dirigent.py", "abnahme", "neu", KEY]) == 1  # nicht im Status po
    assert dirigent.main(["dirigent.py", "abnahme"]) == 1


def test_ac7_po_geschlossen_gilt_als_entscheidung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "closed", 889: "open"})
    w.ablage_schreiben({KEY: {"status": "po", "versuche": 2, "seit": JETZT - 3600}})
    w.kette(888, 889)
    assert w.lauf(JETZT) == 0
    assert w.eintrag()["status"] == "erreicht"
    assert not w.abnahmen() and not w.oeffnen
    assert w.umsetzungen(889)


# --- AC-8: Ergebnis lesen -----------------------------------------------------------

def test_ac8_ergebnis_rein():
    import dirigent_abnahme as da
    seit = JETZT

    def k(text, dt, rolle="OWNER"):
        return {"rolle": rolle, "text": text, "zeit": seit + dt}
    assert da.ergebnis([k("Abnahme: erreicht", -10)], seit) is None
    assert da.ergebnis([k("Abnahme: erreicht", 10, "CONTRIBUTOR")], seit) is None
    assert da.ergebnis([k("Abnahme: erreicht", 10, "NONE")], seit) is None
    assert da.ergebnis([k("Ergebnis:\nAbnahme: erreicht", 10)], seit) is None
    assert da.ergebnis([k("Die Abnahme: erreicht", 10)], seit) is None
    assert da.ergebnis([k("Abnahme: erreicht\nBeleg", 10, "MEMBER")], seit)[0] == "erreicht"
    assert da.ergebnis([k("Abnahme: nicht erreicht", 10, "COLLABORATOR")],
                       seit)[0] == "nicht_erreicht"
    beide = [k("Abnahme: nicht erreicht\nneu", 20), k("Abnahme: erreicht\nalt", 10)]
    wert, text = da.ergebnis(beide, seit)
    assert wert == "nicht_erreicht" and "neu" in text


def test_ac8_ungueltige_kommentare_zaehlen_nicht(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)
    w.ergebnis(888, "Abnahme: nicht erreicht\nalt", t - MIN)
    w.ergebnis(888, "Abnahme: nicht erreicht\nfremd", t + MIN, rolle="CONTRIBUTOR")
    w.ergebnis(888, "Zusammenfassung\nAbnahme: nicht erreicht", t + MIN)
    assert w.lauf(t + 10 * MIN) == 0
    assert w.eintrag()["status"] == "laeuft" and not w.oeffnen
    w.ergebnis(888, "Abnahme: erreicht\nBeleg", t + 11 * MIN)
    w.fehler.add("kommentare")  # Abfrage scheitert: nichts passiert
    assert w.lauf(t + 20 * MIN) == 0
    assert w.eintrag()["status"] == "laeuft"
    w.fehler.clear()
    assert w.lauf(t + 30 * MIN) == 0
    assert w.eintrag()["status"] == "erreicht" and not w.oeffnen


# --- AC-9: ohne Ergebnis -> Stoerung ------------------------------------------------

def test_ac9_idle_30_min_ohne_ergebnis_genau_eine_stoerung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)
    w.panes[w.eintrag()["pane"]] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert not w.fragen()
    assert w.lauf(t + 32 * MIN) == 0
    assert [f["label"] for f in w.fragen()] == ["Frage #888"]
    assert w.lauf(t + 40 * MIN) == 0
    assert w.lauf(t + 50 * MIN) == 0
    assert len(w.fragen()) == 1 and len(w.abnahmen()) == 1
    stoerungen = json.loads((w.ordner / "stoerungen.json").read_text())
    assert any("abnahme_ohne_ergebnis" in k for k in stoerungen)
    w.ergebnis(888, "Abnahme: erreicht\nspaet, gilt trotzdem", t + 55 * MIN)
    assert w.lauf(t + 60 * MIN) == 0
    assert w.eintrag()["status"] == "erreicht"
    assert len(w.abnahmen()) == 1


def test_ac9_pane_weg_ohne_ergebnis_stoerung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)
    w.panes[w.eintrag()["pane"]] = "weg"
    assert w.lauf(t + MIN) == 0
    assert len(w.fragen()) == 1
    e = w.eintrag()
    assert e["status"] == "laeuft" and "pane" not in e
    assert w.lauf(t + 10 * MIN) == 0
    assert len(w.fragen()) == 1 and len(w.abnahmen()) == 1


# --- AC-10: Platz und Hoechstzahl ----------------------------------------------------

def test_ac10_abnahmesitzung_belegt_keinen_platz_und_erhaelt_keine_aktion(tmp_path,
                                                                          monkeypatch):
    import dirigent
    w = Welt(tmp_path, monkeypatch, {888: "closed", 890: "open", 891: "open"})
    monkeypatch.setattr(dirigent, "PLAETZE",
                        {"iMac": 1, "Server": 0, "MacBook Pro": 0, "MacBook Air": 0})
    w.ablage_schreiben({KEY: {"status": "laeuft", "versuche": 0, "seit": JETZT - 600,
                              "gestartet": JETZT - 600, "pane": "pX", "workspace": "wX",
                              "rechner": "iMac"}})
    w.panes["pX"] = "working"
    abnahme = _sitzung(888, "iMac", "pX", agent_status="idle", next="/40-tdd-red #888",
                       wartet="", seit=JETZT - 10 * 3600, steht_seit=JETZT - 3600)
    monkeypatch.setattr(w.dd, "ist_sammeln", lambda auftrag, soll, jetzt: {
        "sitzungen": [dict(abnahme)], "claims": [], "erreichbar": {}})
    gesehen = []
    echt = dirigent.plan

    def plan(soll, ist, *a, **k):
        gesehen.append(ist)
        return echt(soll, ist, *a, **k)
    monkeypatch.setattr(dirigent, "plan", plan)
    w.kette(890, 891)
    assert w.lauf(JETZT) == 0
    assert gesehen and all(not i["sitzungen"] for i in gesehen)
    assert w.umsetzungen(890)
    arten = [z["aktion"].get("art") for z in _protokoll(w.ordner)]
    assert not {"anstossen", "melden_haenger", "melden_steht", "schliessen"} & set(arten)
    assert not w.zu


def test_ac10_hoechstens_zwei_gleichzeitig(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open", 890: "open"})
    w.kette(888, 889, 890)
    assert w.lauf(JETZT) == 0
    for n in (888, 889, 890):
        w.status[n] = "closed"
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert w.lauf(JETZT + 20 * MIN) == 0
    assert sorted(a["label"] for a in w.abnahmen()) == ["Abnahme #888", "Abnahme #889"]
    assert w.eintrag(890)["status"] == "geschlossen"
    w.ergebnis(888, "Abnahme: erreicht\nok", JETZT + 21 * MIN)
    w.panes[w.eintrag(888)["pane"]] = "idle"
    assert w.lauf(JETZT + 30 * MIN) == 0
    assert w.lauf(JETZT + 40 * MIN) == 0
    assert len(w.abnahmen()) == 3 and w.abnahmen()[-1]["label"] == "Abnahme #890"


# --- AC-11: Plan rechnet mit der Abnahme ---------------------------------------------

def test_ac11_plan_nachfolger_erst_nach_abnahme():
    import dirigent as d
    ist = {"sitzungen": [{"issue": 888, "rechner": "iMac", "pane": "pA",
                          "phase": "phase6_implement", "zustand": "arbeitet", "seit": JETZT}],
           "claims": [], "erreichbar": {}}

    def soll(abnahme):
        erstes = {"n": 888, "status": "closed", "vorgaenger": []}
        if abnahme is not None:
            erstes["abnahme"] = abnahme
        return [erstes, {"n": 889, "status": "open", "vorgaenger": [888]}]

    for wartend in ("geschlossen", "laeuft", "nicht_erreicht"):
        s, i = soll(wartend), copy.deepcopy(ist)
        s_vorher, i_vorher = copy.deepcopy(s), copy.deepcopy(i)
        akt = d.plan(s, i, dict(d.PLAETZE), JETZT)
        assert {"art": "schliessen", "issue": 888, "rechner": "iMac", "pane": "pA"} in akt
        assert not [a for a in akt if a["art"] == "starten"], wartend
        assert s == s_vorher and i == i_vorher
    for fertig in (None, "erreicht"):  # Altweg ohne Angabe: unveraendert
        akt = d.plan(soll(fertig), copy.deepcopy(ist), dict(d.PLAETZE), JETZT)
        assert [a["issue"] for a in akt if a["art"] == "starten"] == [889], fertig
    po = [{"n": 888, "status": "open", "abnahme": "po", "vorgaenger": []}]
    assert not [a for a in d.plan(po, {"sitzungen": []}, dict(d.PLAETZE), JETZT)
                if a["art"] == "starten"]


def test_schliessgrund_im_epic_soll(monkeypatch):
    import dirigent as d
    import next_suggestion as ns
    monkeypatch.setattr(ns, "_fetch_session", lambda gh, root, deadline, s: {
        "sub_issues": [{"number": 5, "state": "closed", "state_reason": "not_planned",
                        "labels": [], "body": ""},
                       {"number": 6, "state": "open", "labels": [], "body": ""}]})
    monkeypatch.setattr(ns, "_gh_json", lambda *a, **k: [])
    soll = d._soll("/x", 1)
    assert [s.get("grund") for s in soll] == ["not_planned", None]


# --- AC-12: Fehlerwege ------------------------------------------------------------------

def test_ac12_start_scheitert_exit_1_andere_laufen_weiter(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open", 900: "open", 901: "open"})
    w.kette(888, 889)
    w.kette(900, 901)
    assert w.lauf(JETZT) == 0
    w.status[888] = w.status[900] = "closed"
    w.fehler.add("start:888")
    assert w.lauf(JETZT + 10 * MIN) == 1
    assert w.eintrag()["status"] == "geschlossen"
    assert w.eintrag(900)["status"] == "laeuft"
    zeilen = w.zeilen("abnahme_starten")
    assert any("herdr kaputt" in z["ergebnis"] for z in zeilen)
    w.fehler.clear()
    assert w.lauf(JETZT + 20 * MIN) == 0
    assert w.eintrag()["status"] == "laeuft"


def test_ac12_oeffnen_scheitert_exit_1_und_erneut(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)
    w.ergebnis(888, "Abnahme: nicht erreicht\nfehlt", t + MIN)
    w.fehler.add("oeffnen")
    assert w.lauf(t + 10 * MIN) == 1
    assert w.eintrag()["status"] == "laeuft"
    assert any("gh kaputt" in z["ergebnis"] for z in w.zeilen("abnahme_oeffnen"))
    w.fehler.clear()
    assert w.lauf(t + 20 * MIN) == 0
    e = w.eintrag()
    assert e["status"] == "nicht_erreicht" and e["versuche"] == 1 and len(w.oeffnen) == 2


def test_ac12_schliessen_scheitert_exit_1_und_erneut(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})
    t = _bis_laeuft(w)
    pane = w.eintrag()["pane"]
    w.ergebnis(888, "Abnahme: erreicht\nok", t + MIN)
    w.panes[pane] = "idle"
    w.fehler.add("zu")
    assert w.lauf(t + 10 * MIN) == 1
    assert w.eintrag()["pane"] == pane and w.eintrag()["status"] == "erreicht"
    assert any("zu kaputt" in z["ergebnis"] for z in w.zeilen("abnahme_schliessen"))
    w.fehler.clear()
    assert w.lauf(t + 20 * MIN) == 0
    assert "pane" not in w.eintrag()


def test_ac12_ausnahme_der_abnahme_bricht_lauf_nicht_ab(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, {888: "open", 889: "open"})

    def kaputt(*a, **k):
        raise RuntimeError("kaputt")
    monkeypatch.setattr(w.da, "markieren", kaputt)
    monkeypatch.setattr(w.da, "lauf", kaputt)
    w.kette(888, 889)
    assert w.lauf(JETZT) == 1
    assert w.umsetzungen(888)
