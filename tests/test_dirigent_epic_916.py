"""#916: Dirigent nimmt das ganze Epic ab (Epic-Abnahme).

Spec: docs/specs/fast/dirigent-epic-abnahme-916.md (AC-1 bis AC-11; AC-12 bis AC-14 in
tests/test_dirigent_wiederholung_916.py).

Vertraege, die diese Tests festlegen:
- Neues Modul `core/hooks/dirigent_epic.py`; Ablage `epic_abnahmen.json` im Datenordner des
  Dienstes, Schluessel `repo#<Epic>`. Der Dienst ruft je Lauf `dirigent_epic.lauf(...)` auf
  (Ausnahmen dort brechen den Lauf nicht ab).
- Austauschbare I/O-Stellen (Modulattribute, zur Laufzeit nachgeschlagen):
  `dirigent_epic.kommentare(repo, n) -> [{"rolle", "text", "zeit"}]`,
  `dirigent_epic.issue_schliessen(repo, n) -> (ok, grund)`,
  `dirigent_epic.melden(text) -> (ok, grund)` (Meldung im herdr);
  Status des Epics ueber `dirigent_dienst.issue_status(repo, n)`, Teile ueber
  `dirigent_dienst.epic_soll(repo, epic)`, Kommentare des Dienstes ueber
  `dirigent_dienst.issue_kommentar`; Sitzungen ueber `herdr_bridge.start_session_remote`,
  `pane_lesen`, `close_pane_workspace`.
- Rein: `dirigent_epic.ergebnis(kommentare, seit, jetzt) -> dict | None` mit `wert`
  (`erreicht` | `nicht_erreicht` | `warten`), `text`, `po` (PO-Satz bei erreicht),
  `bis` (Zeitpunkt bei warten, Sekunden seit Epoche).
- Sitzungslabel `Epic-Abnahme #<n>`, Modell opus, `track=False`; Stoerungen
  `epic_ohne_luecken`, `epic_ohne_ergebnis` als Fragesitzung `Frage #<Epic>` (#897);
  `dirigent_stoerung.ENTSCHEIDUNG` kennt beide und `wiederholung`.
- CLI `dirigent.py abnahme neu <repo>#<Epic>` gibt ein Epic nach der Grenze frei.

#919: „erreicht" schliesst das Epic nicht mehr selbst und meldet nichts; das Epic bleibt offen
mit Status `abschluss`, die Abschluss-Sitzung uebernimmt (tests/test_dirigent_abschluss_919.py).

Alles ueber Attrappen: kein echtes herdr, kein gh. Jeder Ablauf ueber mehrere `run`-Laeufe.
"""

import copy
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import JETZT, _protokoll, _umgebung  # noqa: E402
from test_dirigent_stoerung_897 import _sitzung  # noqa: E402

REPO = "beispiel-repo"
EPIC = 950
EKEY = f"{REPO}#{EPIC}"
MIN = 60
STUNDE = 3600
TAG = 24 * STUNDE
PO_SATZ = "Der Dienst laeuft jetzt jede Nacht ohne Fehlbild."
ERREICHT = f"Epic-Abnahme: erreicht\nFür den PO: {PO_SATZ}\nBeleg: Protokoll einer Nacht"
NICHT_ERREICHT = "Epic-Abnahme: nicht erreicht\nLuecke: vereinbarter Schritt nie angelegt"


def _iso(ts, zone=True):
    d = datetime.fromtimestamp(ts, timezone.utc)
    return d.isoformat() if zone else d.replace(tzinfo=None).isoformat()


# --- Attrappen-Welt ---------------------------------------------------------

class Welt:
    """Datenordner, gh-Abfragen, herdr-Sitzungen, Panes und Meldungen als Attrappen."""

    def __init__(self, tmp_path, monkeypatch, status=None, teile=(951, 952), rechner="Server"):
        import dirigent_abnahme as da
        import dirigent_epic as de
        import dirigent_wiederholung as dw
        import herdr_bridge
        dd, ordner, _log = _umgebung(tmp_path, monkeypatch, rechner=rechner)
        self.dd, self.da, self.de, self.dw = dd, da, de, dw
        self.ordner, self.mp = ordner, monkeypatch
        self.status = dict({EPIC: "open", 951: "closed", 952: "closed"} if status is None
                           else status)
        self.teile = {EPIC: list(teile)}
        self.kommentare = {}
        self.starts, self.panes, self.zu, self.gesendet = [], {}, [], []
        self.geschlossen, self.meldungen = [], []
        self.fehler = set()
        self.erreichbar = {}
        self.ist_fn = None
        self.jetzt = None
        monkeypatch.setattr(dd, "repo_ordner", lambda repo: f"~/{repo}")
        monkeypatch.setattr(dd, "issue_status", self._issue_status)
        monkeypatch.setattr(dd, "issue_kommentar", self._kommentar)
        monkeypatch.setattr(dd, "epic_soll", self._epic_soll)
        monkeypatch.setattr(dd, "ist_sammeln", self._ist)
        monkeypatch.setattr(da, "verknuepfte_prs", lambda repo, n: [])
        monkeypatch.setattr(da, "hat_release_workflow", lambda repo: False)
        monkeypatch.setattr(da, "letztes_release", lambda repo: None)
        monkeypatch.setattr(da, "kommentare", self._kommentare)
        monkeypatch.setattr(da, "issue_oeffnen", self._oeffnen)
        monkeypatch.setattr(de, "kommentare", self._kommentare)
        monkeypatch.setattr(de, "issue_schliessen", self._schliessen)
        monkeypatch.setattr(de, "melden", self._melden)
        monkeypatch.setattr(herdr_bridge, "start_session_remote", self._start)
        monkeypatch.setattr(herdr_bridge, "pane_lesen", self._lesen)
        # #943: in jeder Pane laeuft ein Agent (kein verwaister Bereich)
        monkeypatch.setattr(herdr_bridge, "kein_agent", lambda pane, machine=None: False)
        monkeypatch.setattr(herdr_bridge, "close_pane_workspace", self._zu)
        # #919: Abschluss-Modul (falls vorhanden) an dieselben Attrappen haengen
        try:
            import dirigent_abschluss as dab
        except ImportError:
            dab = None
        self.dab = dab
        if dab is not None:
            for name, fn in (("kommentare", self._kommentare),
                             ("issue_schliessen", self._schliessen),
                             ("issue_oeffnen", self._oeffnen), ("melden", self._melden)):
                monkeypatch.setattr(dab, name, fn, raising=False)

    # I/O-Attrappen
    def _issue_status(self, repo, n):
        if "status" in self.fehler:
            raise RuntimeError("gh kaputt")
        return {"status": self.status[int(n)], "pr_offen": False, "labels": [], "grund": None}

    def _epic_soll(self, repo, epic):
        if "soll" in self.fehler:
            raise RuntimeError("gh kaputt")
        return [{"n": n, "status": self.status[n], "labels": [], "pr_offen": False,
                 "grund": None, "vorgaenger": []} for n in self.teile.get(int(epic), [])]

    def _ist(self, auftrag, soll, jetzt):
        sitzungen = self.ist_fn(jetzt) if self.ist_fn else []
        return {"sitzungen": copy.deepcopy(sitzungen), "claims": [],
                "erreichbar": dict(self.erreichbar)}

    def _kommentar(self, repo, n, text):
        ok = "kommentar" not in self.fehler
        self.gesendet.append({"repo": repo, "n": int(n), "text": text, "ok": ok})
        return (True, "ok") if ok else (False, "gh kaputt")

    def _kommentare(self, repo, n):
        if "kommentare" in self.fehler:
            raise RuntimeError("gh kaputt")
        return list(self.kommentare.get(int(n), []))

    def _oeffnen(self, repo, n):
        self.status[int(n)] = "open"
        return True, "ok"

    def _schliessen(self, repo, n):
        ok = "schliessen" not in self.fehler
        self.geschlossen.append({"repo": repo, "n": int(n), "ok": ok})
        if not ok:
            return False, "gh kaputt"
        self.status[int(n)] = "closed"
        return True, "ok"

    def _melden(self, text):
        ok = "melden" not in self.fehler
        self.meldungen.append({"text": text, "ok": ok})
        return (True, "ok") if ok else (False, "herdr kaputt")

    def _start(self, prompt, cwd, label, machine, model=None, info=None, track=True):
        ok = f"start:{label}" not in self.fehler
        eintrag = {"prompt": prompt, "label": label, "machine": machine, "model": model,
                   "track": track, "t": self.jetzt, "ok": ok, "pane": None}
        self.starts.append(eintrag)
        if not ok:
            return False, "herdr kaputt"
        if isinstance(info, dict):
            pane = f"p{len(self.starts)}"
            info["pane"], info["workspace"] = pane, f"w{len(self.starts)}"
            eintrag["pane"] = pane
            self.panes[pane] = "working"
        return True, "gestartet"

    def _lesen(self, pane, machine=None):
        st = self.panes.get(pane, "weg")
        return st, "" if st == "weg" else "letzte Ausgabe"

    def _zu(self, pane, machine=None):
        self.zu.append((pane, machine))
        if "zu" in self.fehler:
            return False, "zu kaputt"
        self.panes[pane] = "weg"
        return True, "zu"

    # Bedienung und Auswertung
    def epic(self, n=EPIC):
        self.dd.auftrag_add(REPO, [f"#{n}"])

    def kette(self, *nummern):
        self.dd.auftrag_add(REPO, [f"#{n}" for n in nummern])

    def lauf(self, t):
        self.jetzt = t
        return self.dd.run(jetzt=t)

    def ergebnis(self, n, text, zeit, rolle="OWNER"):
        self.kommentare.setdefault(n, []).append({"rolle": rolle, "text": text, "zeit": zeit})

    def _ok(self, praefix):
        return [s for s in self.starts if s["ok"] and str(s["label"]).startswith(praefix)]

    def epic_starts(self, n=None):
        return self._ok("Epic-Abnahme #" if n is None else f"Epic-Abnahme #{n}")

    def abnahmen(self, n):
        return [s for s in self._ok(f"Abnahme #{n}") if s["label"] == f"Abnahme #{n}"]

    def fragen(self):
        return self._ok("Frage")

    def umsetzungen(self, n):
        return [s for s in self.starts if s["ok"] and s["label"] == f"#{n}"]

    def epic_zu(self, n=EPIC):
        return [g for g in self.geschlossen if g["ok"] and g["n"] == n]

    def wartet(self):
        pfad = self.ordner / "wartet.json"
        return json.loads(pfad.read_text()) if pfad.exists() else []

    def stoerungen(self):
        pfad = self.ordner / "stoerungen.json"
        return json.loads(pfad.read_text()) if pfad.exists() else {}

    def epic_ablage(self):
        pfad = self.ordner / "epic_abnahmen.json"
        return json.loads(pfad.read_text()) if pfad.exists() else {}

    def protokoll_text(self):
        return [json.dumps(z, ensure_ascii=False) for z in _protokoll(self.ordner)]


def _epic_laeuft(w, t0=JETZT):
    """Epic mit fertigen Teilen: die Epic-Abnahme startet. Rueckgabe: (Zeit, Pane)."""
    w.epic()
    assert w.lauf(t0) == 0
    assert w.lauf(t0 + MIN) == 0
    starts = w.epic_starts()
    assert len(starts) == 1
    return t0 + MIN, starts[0]["pane"]


def _abnehmen(w, n, t):
    """Teil n schliesst und wird nach #915 abgenommen. Rueckgabe: Zeit des letzten Laufs."""
    w.status[n] = "closed"
    assert w.lauf(t) == 0
    ab = w.abnahmen(n)
    assert ab, f"keine Abnahme #{n}"
    w.ergebnis(n, "Abnahme: erreicht\nBeleg", t + MIN)
    w.panes[ab[-1]["pane"]] = "idle"
    assert w.lauf(t + 2 * MIN) == 0
    assert w.da.ablage()[f"{REPO}#{n}"]["status"] == "erreicht"
    return t + 2 * MIN


# --- AC-1: genau eine Epic-Abnahme ----------------------------------------------

def test_ac1_letztes_teil_abgenommen_genau_eine_epic_abnahme(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={EPIC: "open", 951: "closed", 952: "open"})
    w.epic()
    assert w.lauf(JETZT) == 0
    assert w.umsetzungen(952) and not w.epic_starts()
    w.status[952] = "closed"
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert w.abnahmen(952) and not w.epic_starts()  # Teil noch nicht abgenommen
    w.ergebnis(952, "Abnahme: erreicht\nBeleg", JETZT + 11 * MIN)
    w.panes[w.abnahmen(952)[-1]["pane"]] = "idle"
    for i in range(2, 6):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    starts = w.epic_starts()
    assert len(starts) == 1
    s = starts[0]
    assert s["label"] == f"Epic-Abnahme #{EPIC}" and s["model"] == "opus"
    assert s["machine"] == "iMac" and s["track"] is False
    for zeile in ("Epic-Abnahme: erreicht", "Epic-Abnahme: nicht erreicht",
                  "Epic-Abnahme: warten bis", "Für den PO:"):
        assert zeile in s["prompt"], zeile
    assert EKEY in w.epic_ablage()
    assert not w.epic_zu() and w.status[EPIC] == "open"


# --- AC-2: kein Ausloeser --------------------------------------------------------

@pytest.mark.parametrize("fall", ["teil_offen", "nicht_abgenommen", "epic_zu", "ohne_teile",
                                  "kette"])
def test_ac2_keine_epic_abnahme(tmp_path, monkeypatch, fall):
    status = {EPIC: "open", 951: "closed", 952: "closed"}
    teile = (951, 952)
    if fall == "teil_offen":
        status[952] = "open"
    elif fall == "nicht_abgenommen":
        status[952] = "open"
    elif fall == "epic_zu":
        status[EPIC] = "closed"
    elif fall == "ohne_teile":
        teile = ()
    w = Welt(tmp_path, monkeypatch, status=status, teile=teile)
    if fall == "kette":
        w.kette(951, 952)
    else:
        w.epic()
    assert w.lauf(JETZT) == 0
    if fall == "nicht_abgenommen":
        w.status[952] = "closed"  # Abnahme #952 startet, kommt aber zu keinem Ergebnis
    for i in range(1, 5):
        assert w.lauf(JETZT + i * 10 * MIN) == 0
    if fall == "nicht_abgenommen":
        assert w.abnahmen(952)
    assert not w.epic_starts()
    assert not w.epic_zu() and not w.meldungen
    assert EKEY not in w.epic_ablage() or fall in ("teil_offen", "nicht_abgenommen")


# --- AC-3: erreicht -----------------------------------------------------------------

def _pane_zu(w, pane):
    return [z for z in w.zu if z[0] == pane]


def test_ac3_erreicht_loest_abschluss_aus_epic_bleibt_offen(tmp_path, monkeypatch):
    # #919: „erreicht" schliesst nicht mehr sofort; Status `abschluss`, keine Meldung
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    assert w.lauf(t + 10 * MIN) == 0
    assert not w.geschlossen and w.status[EPIC] == "open"
    assert w.epic_ablage()[EKEY]["status"] == "abschluss"
    assert not w.meldungen
    assert not [g for g in w.gesendet if g["n"] == EPIC]  # Kommentar der Sitzung ist Beleg
    assert not _pane_zu(w, pane)  # Sitzung arbeitet noch
    w.panes[pane] = "idle"
    assert w.lauf(t + 20 * MIN) == 0
    assert _pane_zu(w, pane) == [(pane, "iMac")]
    for i in range(3, 6):
        assert w.lauf(t + i * 10 * MIN) == 0
    assert not w.meldungen and not w.geschlossen
    assert len(w.epic_starts()) == 1 and len(_pane_zu(w, pane)) == 1


def test_ac3_erreicht_mehrere_laeufe_kein_schliessen_keine_meldung(tmp_path, monkeypatch):
    # #919: frueher „Meldung scheitert, Epic bleibt zu"; jetzt schliesst und meldet die
    # Epic-Abnahme gar nicht mehr selbst
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.fehler.add("melden")
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    w.lauf(t + 10 * MIN)
    assert w.status[EPIC] == "open" and not w.geschlossen
    w.fehler.clear()
    for i in range(2, 5):
        w.lauf(t + i * 10 * MIN)
    assert w.status[EPIC] == "open" and not w.geschlossen and not w.meldungen
    assert w.epic_ablage()[EKEY]["status"] == "abschluss"
    assert len(w.epic_starts()) == 1


# --- AC-4: erreicht, aber ein Teil ist wieder offen --------------------------------

def test_ac4_teil_wieder_offen_nicht_schliessen_dann_neue_runde(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.status[952] = "open"
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    w.panes[pane] = "idle"
    assert w.lauf(t + 10 * MIN) == 0
    assert not w.geschlossen and w.status[EPIC] == "open"
    assert w.umsetzungen(952)
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.epic_starts()) == 1 and not w.geschlossen
    t2 = _abnehmen(w, 952, t + 30 * MIN)
    assert w.lauf(t2 + 10 * MIN) == 0
    assert w.lauf(t2 + 20 * MIN) == 0
    assert len(w.epic_starts()) == 2 and not w.geschlossen
    neu = w.epic_starts()[-1]
    w.ergebnis(EPIC, ERREICHT, t2 + 21 * MIN)
    assert w.lauf(t2 + 30 * MIN) == 0
    assert neu["t"] < t2 + 21 * MIN
    assert not w.geschlossen and w.epic_ablage()[EKEY]["status"] == "abschluss"  # #919


# --- AC-5: nicht erreicht mit neuen Teilen ------------------------------------------

def test_ac5_nicht_erreicht_neue_teile_laufen_dann_naechste_runde(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.teile[EPIC].append(953)
    w.status[953] = "open"
    w.ergebnis(EPIC, NICHT_ERREICHT, t + MIN)
    w.panes[pane] = "done"
    assert w.lauf(t + 10 * MIN) == 0
    assert w.status[EPIC] == "open" and not w.geschlossen
    assert w.umsetzungen(953)
    assert (pane, "iMac") in w.zu  # Ergebnis liegt vor, Sitzung fertig
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.epic_starts()) == 1
    t2 = _abnehmen(w, 953, t + 30 * MIN)
    assert w.lauf(t2 + 10 * MIN) == 0
    assert w.lauf(t2 + 20 * MIN) == 0
    assert len(w.epic_starts()) == 2
    assert not w.fragen() and not w.geschlossen
    assert not [g for g in w.gesendet if g["n"] == EPIC]


# --- AC-6: nicht erreicht ohne neue Teile -------------------------------------------

def test_ac6_ohne_luecken_nach_30_min_genau_eine_stoerung(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.ergebnis(EPIC, NICHT_ERREICHT, t + MIN)
    w.panes[pane] = "done"
    for dt in (10, 20, 30):
        assert w.lauf(t + dt * MIN) == 0
    assert not w.fragen()
    assert w.lauf(t + 45 * MIN) == 0
    fragen = w.fragen()
    assert [f["label"] for f in fragen] == [f"Frage #{EPIC}"]
    assert ds.ENTSCHEIDUNG["epic_ohne_luecken"] in fragen[0]["prompt"]
    assert any("epic_ohne_luecken" in k for k in w.stoerungen())
    for dt in (55, 65, 75):
        assert w.lauf(t + dt * MIN) == 0
    assert len(w.fragen()) == 1 and len(w.epic_starts()) == 1
    assert w.status[EPIC] == "open"


# --- AC-7: warten bis ---------------------------------------------------------------

def test_ac7_warten_bis_gueltig_neue_sitzung_erst_danach(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    bis = t + 3 * STUNDE
    w.ergebnis(EPIC, f"Epic-Abnahme: warten bis {_iso(bis)}\nEine Nacht Protokoll abwarten",
               t + MIN)
    w.panes[pane] = "idle"
    for dt in (10, 60, 120, 170):
        assert w.lauf(t + dt * MIN) == 0
    assert len(w.epic_starts()) == 1
    assert (pane, "iMac") in w.zu
    assert not w.fragen() and w.status[EPIC] == "open"
    assert w.lauf(bis + 5 * MIN) == 0
    assert len(w.epic_starts()) == 2


@pytest.mark.parametrize("fall", ["vergangen", "ueber_7_tage", "ohne_zone"])
def test_ac7_ungueltiger_zeitpunkt_ist_kein_ergebnis(tmp_path, monkeypatch, fall):
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    zeitpunkt = {"vergangen": _iso(t - STUNDE), "ueber_7_tage": _iso(t + 8 * TAG),
                 "ohne_zone": _iso(t + 2 * STUNDE, zone=False)}[fall]
    w.ergebnis(EPIC, f"Epic-Abnahme: warten bis {zeitpunkt}\nBeleg", t + MIN)
    for dt in (10 * MIN, 3 * STUNDE, 8 * TAG + STUNDE):
        assert w.lauf(t + dt) == 0
        assert len(w.epic_starts()) == 1, dt
    assert not w.zu and not w.geschlossen
    w.ergebnis(EPIC, ERREICHT, t + 8 * TAG + 2 * STUNDE)
    assert w.lauf(t + 8 * TAG + 3 * STUNDE) == 0
    assert not w.geschlossen and w.epic_ablage()[EKEY]["status"] == "abschluss"  # #919


# --- AC-8: Grenze nach drei Runden ohne Erfolg ---------------------------------------

def _runde_ohne_erfolg(w, art, k, erwartet=0):
    """Laufende Epic-Runde endet mit `art`. Rueckgabe: Zeit, ab der die naechste Runde
    starten darf."""
    t = w.jetzt
    pane = w.epic_starts()[-1]["pane"]
    if art == "warten":
        bis = t + 2 * STUNDE
        w.ergebnis(EPIC, f"Epic-Abnahme: warten bis {_iso(bis)}\nNacht abwarten", t + MIN)
        w.panes[pane] = "idle"
        assert w.lauf(t + 10 * MIN) == erwartet
        return bis + 5 * MIN
    n = 955 + k
    w.teile[EPIC].append(n)
    w.status[n] = "open"
    w.ergebnis(EPIC, NICHT_ERREICHT, t + MIN)
    w.panes[pane] = "idle"
    assert w.lauf(t + 10 * MIN) == erwartet
    assert w.umsetzungen(n)  # offene Teile laufen weiter, auch nach der Grenze
    return _abnehmen(w, n, t + 20 * MIN) + 5 * MIN


def _po_kommentare(w):
    return [g for g in w.gesendet if g["ok"] and g["n"] == EPIC and "PO" in g["text"]]


@pytest.mark.parametrize("art", ["warten", "nicht_erreicht"])
def test_ac8_dritte_runde_ohne_erfolg_po_und_abnahme_neu(tmp_path, monkeypatch, art):
    import dirigent
    w = Welt(tmp_path, monkeypatch)
    _epic_laeuft(w)
    for k in (1, 2, 3):
        weiter = _runde_ohne_erfolg(w, art, k)
        assert w.lauf(weiter) == 0
        assert w.lauf(weiter + 10 * MIN) == 0
        assert len(w.epic_starts()) == min(k + 1, 3), k
    for f in w.fragen():  # #970: der PO-Fall wartet erst mit offener Frage
        w.panes[f["pane"]] = "blocked"
    assert w.lauf(weiter + 15 * MIN) == 0
    assert any(x.get("issue") == EKEY for x in w.wartet())
    po = _po_kommentare(w)
    assert len(po) == 1 and "abnahme neu" in po[0]["text"]
    for dt in (20, 30):
        assert w.lauf(weiter + dt * MIN) == 0
    assert len(w.epic_starts()) == 3 and len(_po_kommentare(w)) == 1
    assert any(x.get("issue") == EKEY for x in w.wartet())
    assert w.status[EPIC] == "open" and not w.geschlossen
    assert dirigent.main(["dirigent.py", "abnahme", "neu", EKEY]) == 0
    assert w.lauf(weiter + 40 * MIN) == 0
    assert w.lauf(weiter + 50 * MIN) == 0
    assert len(w.epic_starts()) == 4
    assert not any(x.get("issue") == EKEY for x in w.wartet())


def test_ac8_abnahme_neu_epic_nicht_an_der_grenze(tmp_path, monkeypatch):
    import dirigent
    w = Welt(tmp_path, monkeypatch)
    _epic_laeuft(w)
    assert dirigent.main(["dirigent.py", "abnahme", "neu", EKEY]) == 1
    assert dirigent.main(["dirigent.py", "abnahme", "neu", f"{REPO}#999"]) == 1


# --- AC-9: ohne Ergebnis -------------------------------------------------------------

def test_ac9_idle_30_min_ohne_ergebnis_genau_eine_stoerung(tmp_path, monkeypatch):
    import dirigent_stoerung as ds
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.panes[pane] = "idle"
    assert w.lauf(t + MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert not w.fragen()
    assert w.lauf(t + 32 * MIN) == 0
    fragen = w.fragen()
    assert [f["label"] for f in fragen] == [f"Frage #{EPIC}"]
    assert ds.ENTSCHEIDUNG["epic_ohne_ergebnis"] in fragen[0]["prompt"]
    assert any("epic_ohne_ergebnis" in k for k in w.stoerungen())
    assert w.lauf(t + 40 * MIN) == 0
    assert w.lauf(t + 50 * MIN) == 0
    assert len(w.fragen()) == 1 and len(w.epic_starts()) == 1
    w.ergebnis(EPIC, ERREICHT, t + 55 * MIN)  # spaetes Ergebnis gilt weiterhin
    assert w.lauf(t + 60 * MIN) == 0
    assert w.epic_ablage()[EKEY]["status"] == "abschluss"  # #919
    assert not w.geschlossen and len(w.epic_starts()) == 1


def test_ac9_pane_weg_ohne_ergebnis_stoerung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.panes[pane] = "weg"
    assert w.lauf(t + MIN) == 0
    assert [f["label"] for f in w.fragen()] == [f"Frage #{EPIC}"]
    assert w.lauf(t + 10 * MIN) == 0
    assert w.lauf(t + 20 * MIN) == 0
    assert len(w.fragen()) == 1 and len(w.epic_starts()) == 1


def test_ac9_sitzung_wartet_auf_po_epic_in_wartet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.panes[pane] = "blocked"
    assert w.lauf(t + MIN) == 0
    assert any(x.get("issue") == EKEY for x in w.wartet())
    w.panes[pane] = "working"
    assert w.lauf(t + 10 * MIN) == 0
    assert not any(x.get("issue") == EKEY for x in w.wartet())


# --- AC-10: Fehlerwege -------------------------------------------------------------------

def test_ac10_start_scheitert_exit_1_andere_laufen_weiter(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={EPIC: "open", 951: "closed", 952: "closed",
                                            970: "open", 971: "open"})
    w.kette(970, 971)
    w.epic()
    w.fehler.add(f"start:Epic-Abnahme #{EPIC}")
    assert w.lauf(JETZT) == 1
    assert w.umsetzungen(970)
    assert not w.epic_starts()
    assert any("herdr kaputt" in z for z in w.protokoll_text())
    w.fehler.clear()
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert len(w.epic_starts()) == 1


def test_ac10_erreicht_versucht_kein_schliessen(tmp_path, monkeypatch):
    # #919: Schliessen (und dessen Fehlerweg) liegt beim Abschluss-Modul
    # (tests/test_dirigent_abschluss_919.py); die Epic-Abnahme schliesst nie selbst
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    w.fehler.add("schliessen")
    assert w.lauf(t + 10 * MIN) == 0
    assert w.status[EPIC] == "open" and not w.geschlossen
    w.fehler.clear()
    assert w.lauf(t + 20 * MIN) == 0
    assert w.lauf(t + 30 * MIN) == 0
    assert not w.geschlossen and not w.meldungen
    assert w.epic_ablage()[EKEY]["status"] == "abschluss"


def test_ac10_sitzung_schliessen_scheitert_exit_1_und_erneut(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    w.panes[pane] = "idle"
    w.fehler.add("zu")
    assert w.lauf(t + 10 * MIN) == 1
    assert any("zu kaputt" in z for z in w.protokoll_text())
    w.fehler.clear()
    assert w.lauf(t + 20 * MIN) == 0
    assert _pane_zu(w, pane) == [(pane, "iMac"), (pane, "iMac")]
    assert w.lauf(t + 30 * MIN) == 0
    assert len(_pane_zu(w, pane)) == 2


def test_ac10_kommentar_scheitert_exit_1_und_erneut(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _epic_laeuft(w)
    for k in (1, 2):
        weiter = _runde_ohne_erfolg(w, "warten", k)
        assert w.lauf(weiter) == 0
    w.fehler.add("kommentar")
    weiter = _runde_ohne_erfolg(w, "warten", 3, erwartet=1)
    assert not _po_kommentare(w)
    w.fehler.clear()
    assert w.lauf(weiter) == 0
    assert len(_po_kommentare(w)) == 1
    assert w.lauf(weiter + 10 * MIN) == 0
    assert len(_po_kommentare(w)) == 1 and len(w.epic_starts()) == 3


@pytest.mark.parametrize("abfrage", ["kommentare", "soll", "status"])
def test_ac10_abfragefehler_schliesst_nie_ein_epic(tmp_path, monkeypatch, abfrage):
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.ergebnis(EPIC, ERREICHT, t + MIN)
    w.fehler.add(abfrage)
    w.lauf(t + 10 * MIN)
    w.lauf(t + 20 * MIN)
    assert not w.geschlossen and w.status[EPIC] == "open"
    assert len(w.epic_starts()) == 1
    w.fehler.clear()
    assert w.lauf(t + 30 * MIN) == 0
    assert w.epic_ablage()[EKEY]["status"] == "abschluss"  # #919: Epic bleibt offen
    assert not w.geschlossen


def test_ac10_ausnahme_der_epic_abnahme_bricht_lauf_nicht_ab(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={EPIC: "open", 951: "closed", 952: "closed",
                                            970: "open", 971: "open"})

    def kaputt(*a, **k):
        raise RuntimeError("kaputt")
    monkeypatch.setattr(w.de, "lauf", kaputt)
    w.epic()
    w.kette(970, 971)
    assert w.lauf(JETZT) == 1
    assert w.umsetzungen(970)


# --- AC-11: Platz und Hoechstzahl ----------------------------------------------------------

def test_ac11_epic_sitzung_belegt_keinen_platz_und_erhaelt_keine_aktion(tmp_path,
                                                                        monkeypatch):
    import dirigent
    w = Welt(tmp_path, monkeypatch)
    monkeypatch.setattr(dirigent, "PLAETZE",
                        {"iMac": 1, "Server": 0, "MacBook Pro": 0, "MacBook Air": 0})
    t, pane = _epic_laeuft(w)
    w.ist_fn = lambda jetzt: [_sitzung(EPIC, "iMac", pane, agent_status="idle",
                                       next="/40-tdd-red #950", wartet="",
                                       seit=jetzt - 10 * STUNDE, steht_seit=jetzt - STUNDE)]
    gesehen = []
    echt = dirigent.plan

    def plan(soll, ist, *a, **k):
        gesehen.append(ist)
        return echt(soll, ist, *a, **k)
    monkeypatch.setattr(dirigent, "plan", plan)
    w.teile[EPIC].append(954)
    w.status[954] = "open"
    assert w.lauf(t + 10 * MIN) == 0
    assert gesehen and all(not i["sitzungen"] for i in gesehen)
    assert w.umsetzungen(954)
    arten = [z["aktion"].get("art") for z in _protokoll(w.ordner)
             if z["aktion"].get("pane") == pane]
    assert not {"anstossen", "melden_haenger", "melden_steht", "melden_wartet",
                "schliessen"} & set(arten)
    assert not w.zu


def test_ac11_hoechstens_eine_epic_abnahme_gleichzeitig(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={EPIC: "open", 951: "closed", 952: "closed",
                                            960: "open", 961: "closed"})
    w.teile[960] = [961]
    w.epic(EPIC)
    w.epic(960)
    assert w.lauf(JETZT) == 0
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert w.lauf(JETZT + 20 * MIN) == 0
    starts = w.epic_starts()
    assert len(starts) == 1
    erster = int(str(starts[0]["label"]).split("#")[-1])
    w.ergebnis(erster, ERREICHT.replace(PO_SATZ, "Fertig."), JETZT + 21 * MIN)
    w.panes[starts[0]["pane"]] = "idle"
    assert w.lauf(JETZT + 30 * MIN) == 0
    assert w.lauf(JETZT + 40 * MIN) == 0
    labels = sorted(s["label"] for s in w.epic_starts())
    assert labels == [f"Epic-Abnahme #{EPIC}", "Epic-Abnahme #960"]


# --- Rein: Ergebnis lesen, Stoerungstexte -----------------------------------------------

def test_ergebnis_rein():
    import dirigent_epic as de
    jetzt = JETZT
    seit = jetzt - 10 * MIN

    def k(text, dt=MIN, rolle="OWNER"):
        return {"rolle": rolle, "text": text, "zeit": seit + dt}
    assert de.ergebnis([k(ERREICHT, -MIN)], seit, jetzt) is None
    assert de.ergebnis([k(ERREICHT, rolle="CONTRIBUTOR")], seit, jetzt) is None
    assert de.ergebnis([k(ERREICHT, rolle="NONE")], seit, jetzt) is None
    assert de.ergebnis([k("Zusammenfassung\n" + ERREICHT)], seit, jetzt) is None
    assert de.ergebnis([k("Abnahme: erreicht\nBeleg")], seit, jetzt) is None
    e = de.ergebnis([k(ERREICHT, rolle="MEMBER")], seit, jetzt)
    assert e["wert"] == "erreicht" and e["po"] == PO_SATZ
    e = de.ergebnis([k(NICHT_ERREICHT, rolle="COLLABORATOR")], seit, jetzt)
    assert e["wert"] == "nicht_erreicht" and "Luecke" in e["text"]
    bis = jetzt + 2 * STUNDE
    e = de.ergebnis([k(f"Epic-Abnahme: warten bis {_iso(bis)}\nNacht")], seit, jetzt)
    assert e["wert"] == "warten" and abs(e["bis"] - bis) < 1
    plus_eins = datetime.fromtimestamp(bis, timezone(timedelta(hours=1))).isoformat()
    e = de.ergebnis([k(f"Epic-Abnahme: warten bis {plus_eins}\nNacht")], seit, jetzt)
    assert e["wert"] == "warten" and abs(e["bis"] - bis) < 1
    for ungueltig in (_iso(jetzt - STUNDE), _iso(jetzt + 8 * TAG),
                      _iso(jetzt + STUNDE, zone=False), "morgen frueh"):
        assert de.ergebnis([k(f"Epic-Abnahme: warten bis {ungueltig}\nx")], seit,
                           jetzt) is None, ungueltig
    # der juengste gueltige zaehlt; ein ungueltiger juengerer verdraengt ihn nicht
    beide = [k(NICHT_ERREICHT, MIN), k(f"Epic-Abnahme: warten bis {_iso(jetzt - STUNDE)}",
                                        2 * MIN)]
    assert de.ergebnis(beide, seit, jetzt)["wert"] == "nicht_erreicht"
    neuer = [k(NICHT_ERREICHT, MIN), k(ERREICHT, 2 * MIN)]
    assert de.ergebnis(neuer, seit, jetzt)["wert"] == "erreicht"


def test_stoerungen_haben_erwartete_entscheidung():
    import dirigent_stoerung as ds
    for art in ("epic_ohne_luecken", "epic_ohne_ergebnis", "wiederholung"):
        assert ds.ENTSCHEIDUNG.get(art), art


# --- Nachbesserung nach Gegenpruefung (F002, F003) ----------------------------------------

def test_f002_extern_geschlossenes_epic_blockiert_andere_nicht(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch, status={EPIC: "open", 951: "closed", 952: "closed",
                                            960: "open", 961: "closed"})
    w.teile[960] = [961]
    w.epic(EPIC)
    w.epic(960)
    assert w.lauf(JETZT) == 0
    starts = w.epic_starts()
    assert len(starts) == 1
    erster = int(str(starts[0]["label"]).split("#")[-1])
    w.status[erster] = "closed"  # extern geschlossen, Sitzung laeuft noch
    w.panes[starts[0]["pane"]] = "idle"
    assert w.lauf(JETZT + 10 * MIN) == 0
    assert w.lauf(JETZT + 20 * MIN) == 0
    assert len(w.epic_starts()) == 2
    assert (starts[0]["pane"], "iMac") in w.zu
    assert not w.epic_zu()  # nicht vom Dienst geschlossen


def test_f003_po_satz_auch_nach_leerzeilen():
    import dirigent_epic as de
    seit = JETZT - 10 * MIN
    text = f"Epic-Abnahme: erreicht\n\nBeleg: Protokoll\n\nFür den PO: {PO_SATZ}\n"
    e = de.ergebnis([{"rolle": "OWNER", "text": text, "zeit": seit + MIN}], seit, JETZT)
    assert e["wert"] == "erreicht" and e["po"] == PO_SATZ


def test_f003_erreicht_ohne_po_satz_loest_abschluss_aus(tmp_path, monkeypatch):
    # #919: der PO-Satz kommt jetzt aus dem Abschlussbericht; ohne Satz trotzdem `abschluss`
    w = Welt(tmp_path, monkeypatch)
    t, pane = _epic_laeuft(w)
    w.ergebnis(EPIC, "Epic-Abnahme: erreicht\nBeleg ohne Satz", t + MIN)
    assert w.lauf(t + 10 * MIN) == 0
    assert not w.geschlossen and not w.meldungen and w.status[EPIC] == "open"
    assert w.epic_ablage()[EKEY]["status"] == "abschluss"
