"""Neuer Dirigent 3b (#1188): fertiges Epic pruefen und vorstellen.

Ersatz-`hc` und Ersatz-Aufgabenliste aus tests/test_dirigent_herdr_1150.py; die Abnahme je
Aufgabe (#1152) ist durch die autouse-Fixture in conftest.py ohne gh (geschlossen = erledigt).
Angenommene Schnittstelle von `core/hooks/dirigent_herdr_epic.py` (dhe):

- `epic_stand(epic_daten, kommentare) -> "zu"|"ruhend"|"bestaetigt"|"po_bestaetigen"|
  "po_nicht_erreicht"|"laeuft"|"pruefen"` (rein). `epic_daten` = {"state": "open"|"closed",
  "labels": [str]}; Kommentare {"rolle", "text", "zeit"} wie in #1152 (GitHub-Zeit).
- Austauschbare gh-Stellen (im Test ersetzt): `epic_lesen(repo, n) -> dict`,
  `kommentare_lesen(repo, n) -> list`, `kommentieren(repo, n, text) -> bool`,
  `schliessen(repo, n) -> (bool, str)`, `auftrag(repo, n) -> str`; Fehler beim Lesen werfen,
  `kommentieren`/`schliessen` melden Misserfolg per Rueckgabewert.
- `schritt(ich, repo, epic, soll, terms, belegt, frei, zustand, jetzt, out)` analog zu
  `dha.schritt`, aufgerufen von `dirigent_herdr.runde`, sobald `zustand["fertig"]`; setzt
  `zustand["epic_ende"]` (Stand "zu", "ruhend" oder nach dem Schliessen). Gruende landen in
  `zustand["gruende"]`. Pruefsitzung mit Label `openspec.dirigent_epic_pruefung=<repo>#<epic>`.
"""
import importlib
import os
from datetime import datetime, timezone
from pathlib import Path

import pytest

from test_dirigent_herdr_1150 import (  # noqa: E402
    EIGEN, EPIC, REPO, T0, FakeHc, Liste, aufgabe, lagebild)

L_EPIC_PRUEF = "openspec.dirigent_epic_pruefung"
FRIST_S = 30 * 60


def iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def k(text, zeit, rolle="OWNER"):
    return {"rolle": rolle, "text": text, "zeit": zeit}


def epic(state="open", labels=()):
    return {"state": state, "labels": list(labels)}


class FakeEpicGh:
    """Ersatz fuer die gh-Stellen von dhe: ein Epic mit Zustand, Labels und Kommentaren."""

    def __init__(self):
        self.jetzt = T0
        self.state = "open"
        self.labels = []
        self.komm = []
        self.ereignisse = []
        self.fehler = set()

    def add(self, text, zeit, rolle="OWNER"):
        self.komm.append(k(text, zeit, rolle))

    def texte(self):
        return [c["text"].splitlines()[0] for c in self.komm]

    def anzahl(self, erste_zeile):
        return sum(1 for t in self.texte() if t == erste_zeile)

    def starts(self):
        return [t for t in self.texte() if t.startswith("Epic: Start ")]

    def epic_lesen(self, repo, n):
        assert (repo, int(n)) == (REPO, EPIC)
        if "lesen" in self.fehler:
            raise RuntimeError("gh kaputt")
        return epic(self.state, self.labels)

    def kommentare_lesen(self, repo, n):
        assert (repo, int(n)) == (REPO, EPIC)
        if "lesen" in self.fehler:
            raise RuntimeError("gh kaputt")
        return [dict(c) for c in self.komm]

    def kommentieren(self, repo, n, text):
        assert (repo, int(n)) == (REPO, EPIC)
        if "kommentieren" in self.fehler:
            return False
        self.add(text, self.jetzt)
        self.ereignisse.append(("kommentar", text.splitlines()[0]))
        return True

    def schliessen(self, repo, n):
        assert (repo, int(n)) == (REPO, EPIC)
        if "schliessen" in self.fehler:
            return False, "gh Exit 1"
        self.state = "closed"
        self.ereignisse.append(("schliessen",))
        return True, "ok"

    def auftrag(self, repo, n):
        return f"EPIC-AUFTRAG {n}"

    def namen(self):
        return [e[0] for e in self.ereignisse]


@pytest.fixture
def dhe():
    return importlib.import_module("dirigent_herdr_epic")


@pytest.fixture
def umgebung(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "Developer" / REPO).mkdir(parents=True)
    dienst = tmp_path / "dirigent"
    dienst.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(dienst))
    monkeypatch.setenv("HC_TERMINAL_ID", EIGEN)
    lagebild(dienst)
    dh = importlib.import_module("dirigent_herdr")
    dhe = importlib.import_module("dirigent_herdr_epic")
    hc = FakeHc(home)
    liste = Liste(aufgabe(11, status="closed"), aufgabe(12, status="closed", vorgaenger=[11]))
    gh = FakeEpicGh()
    monkeypatch.setattr(dh, "_hc", hc)
    monkeypatch.setattr(dh, "_aufgaben", liste)
    for name in ("epic_lesen", "kommentare_lesen", "kommentieren", "schliessen", "auftrag"):
        monkeypatch.setattr(dhe, name, getattr(gh, name))
    return dh, dhe, hc, liste, gh


def runde(dh, hc, gh, z, jetzt):
    lagebild(Path(os.environ["OPENSPEC_DIRIGENT_DIR"]), zeitpunkt=jetzt)
    hc.jetzt = gh.jetzt = jetzt
    return dh.runde(REPO, EPIC, z, jetzt)


def pruef_runs(hc):
    return [a for a in hc.run_ids if L_EPIC_PRUEF in hc.terminals[a]["labels"]]


def gestartet(dh, hc, gh, z):
    """Zwei Runden: danach ist die Pruefung gestartet (egal, ob `fertig` in derselben Runde
    oder erst in der naechsten zur Epic-Pruefung fuehrt). Rueckgabe: Adresse der Sitzung."""
    runde(dh, hc, gh, z, T0)
    runde(dh, hc, gh, z, T0 + 1)
    assert len(pruef_runs(hc)) == 1, hc.aufrufe
    return pruef_runs(hc)[0]


def bestaetigen_gruende(z):
    return [g for g in z.get("gruende") or [] if "Epic: bestätigt" in g]


# --- Reine Funktion: epic_stand (sieben Regeln) ------------------------------------

def test_regel1_geschlossen_ist_zu(dhe):
    assert dhe.epic_stand(epic("closed"), []) == "zu"
    assert dhe.epic_stand(epic("closed", ["status:deferred"]), []) == "zu"
    s, e = k(f"Epic: Start {iso(T0)}", T0), k("Epic: erreicht", T0 + 5)
    assert dhe.epic_stand(epic("closed"), [s, e, k("Epic: bestätigt", T0 + 9)]) == "zu"


def test_regel2_zurueckgestellt_label_und_kommentar(dhe):
    assert dhe.epic_stand(epic(labels=["status:deferred"]), []) == "ruhend"
    assert dhe.epic_stand(epic(), [k("Epic: zurückgestellt", T0)]) == "ruhend"
    neu = k("Epic: neu", T0 + 10)
    assert dhe.epic_stand(epic(), [k("Epic: zurückgestellt", T0), neu]) == "pruefen"
    assert dhe.epic_stand(epic(labels=["status:deferred"]), [neu]) == "ruhend", \
        "das Label wirkt, bis es entfernt ist"
    assert dhe.epic_stand(epic(), [k("Epic: zurückgestellt", T0, rolle="NONE")]) == "pruefen"
    assert dhe.epic_stand(epic(), [k("Epic: zurückgestellt", T0), k("Epic: neu", T0 + 10,
                                                                     rolle="NONE")]) == "ruhend"


def test_regel3_ohne_startmarke_pruefen(dhe):
    assert dhe.epic_stand(epic(), []) == "pruefen"
    assert dhe.epic_stand(epic(), [k("Epic: erreicht", T0)]) == "pruefen"
    s = k(f"Epic: Start {iso(T0)}", T0)
    assert dhe.epic_stand(epic(), [s, k("Epic: neu", T0 + 10)]) == "pruefen", \
        "Start vor dem juengsten `neu` zaehlt nicht"
    assert dhe.epic_stand(epic(), [k(f"Epic: Start {iso(T0)}", T0, rolle="NONE")]) == "pruefen"


def test_regel4_erreicht_und_bestaetigt(dhe):
    s, e = k(f"Epic: Start {iso(T0)}", T0), k("Epic: erreicht\nBeleg: alles da", T0 + 5)
    assert dhe.epic_stand(epic(), [s, e, k("Epic: bestätigt", T0 + 9)]) == "bestaetigt"
    assert dhe.epic_stand(epic(), [s, e, k("Epic: bestätigt", T0 + 9),
                                   k("Epic: abgeschlossen", T0 + 12)]) == "bestaetigt"
    assert dhe.epic_stand(epic(), [s, k("Epic: bestätigt", T0 + 2), e]) == "po_bestaetigen", \
        "Bestaetigung vor dem Urteil zaehlt nicht"
    assert dhe.epic_stand(epic(), [s, e, k("Epic: bestätigt", T0 + 9, rolle="NONE")]) \
        == "po_bestaetigen", "Bestaetigung ohne Schreibrecht zaehlt nicht"


def test_regel5_erreicht_ohne_bestaetigung(dhe):
    s = k(f"Epic: Start {iso(T0)}", T0)
    assert dhe.epic_stand(epic(), [s, k("Epic: erreicht", T0 + 5)]) == "po_bestaetigen"
    assert dhe.epic_stand(epic(), [k("Epic: erreicht", T0 - 5), s]) == "laeuft", \
        "Urteil von vor der Startmarke zaehlt nicht"


def test_regel6_nicht_erreicht(dhe):
    s = k(f"Epic: Start {iso(T0)}", T0)
    v = k("Epic: nicht erreicht\nFehlt: Nachweis", T0 + 5)
    assert dhe.epic_stand(epic(), [s, v]) == "po_nicht_erreicht"
    assert dhe.epic_stand(epic(), [s, v, k("Epic: bestätigt", T0 + 9)]) == "po_nicht_erreicht"
    s2 = k(f"Epic: Start {iso(T0 + 100)}", T0 + 100)
    assert dhe.epic_stand(epic(), [s, v, k("Epic: neu", T0 + 50)]) == "pruefen"
    assert dhe.epic_stand(epic(), [s, v, k("Epic: neu", T0 + 50), s2]) == "laeuft"


def test_regel7_startmarke_ohne_urteil_laeuft(dhe):
    s = k(f"Epic: Start {iso(T0)}", T0)
    assert dhe.epic_stand(epic(), [s]) == "laeuft"
    assert dhe.epic_stand(epic(), [s, k("Epic: erreicht", T0 + 5, rolle="NONE")]) == "laeuft"
    assert dhe.epic_stand(epic(), [s, k("Das Epic: erreicht", T0 + 5)]) == "laeuft", \
        "Marker nur in der ersten Zeile, am Anfang"


def test_auftrag_der_pruefsitzung(dhe):
    importlib.reload(dhe)  # echte Funktion, nicht der Ersatz eines anderen Tests
    text = dhe.auftrag(REPO, EPIC)
    assert f"#{EPIC}" in text
    assert "Epic: erreicht" in text and "Epic: nicht erreicht" in text


# --- AC-1: Start der Pruefung -------------------------------------------------------

def test_ac1_startmarke_dann_genau_eine_pruefsitzung_ohne_ticket(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    runde(dh, hc, gh, z, T0 + 60)
    assert len(pruef_runs(hc)) == 1 and len(gh.starts()) == 1
    t = hc.terminals[adr]
    assert t["labels"][L_EPIC_PRUEF] == f"{REPO}#{EPIC}"
    assert "openspec.ticket" not in t["labels"] and "openspec.dirigent_ticket" not in t["labels"]
    assert t["argv"][0] == "claude" and t["argv"][-1] == f"EPIC-AUFTRAG {EPIC}"
    assert gh.namen() == ["kommentar"], "nur die Startmarke, nichts geschlossen"
    assert gh.state == "open" and not z.get("epic_ende")


def test_ac1_startmarke_kommt_vor_dem_start(umgebung, monkeypatch):
    dh, dhe, hc, liste, gh = umgebung
    echt = hc.__call__
    beim_run = []

    def hc_spy(argv):
        if argv and argv[0] == "run":
            beim_run.append(len(gh.starts()))
        return echt(argv)

    monkeypatch.setattr(dh, "_hc", hc_spy)
    z = {}
    runde(dh, hc, gh, z, T0)
    runde(dh, hc, gh, z, T0 + 1)
    assert beim_run == [1]


def test_ac1_kein_start_ohne_freien_platz(umgebung, monkeypatch):
    dh, dhe, hc, liste, gh = umgebung
    import dirigent_herdr_plaetze as dhp
    monkeypatch.setattr(dhp, "lokal_frei", lambda *a, **kw: False)
    z = {}
    runde(dh, hc, gh, z, T0)
    runde(dh, hc, gh, z, T0 + 1)
    assert pruef_runs(hc) == [] and gh.starts() == [] and not z.get("epic_ende")


def test_ac1_neustart_startet_kein_zweites_mal(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    adr = gestartet(dh, hc, gh, {})
    hc.status(adr, "working")
    runde(dh, hc, gh, {}, T0 + 60)  # frischer Zustand = Neustart
    runde(dh, hc, gh, {}, T0 + 120)
    assert len(pruef_runs(hc)) == 1 and len(gh.starts()) == 1


def test_ac1_schleife_endet_erst_mit_epic_ende(umgebung, monkeypatch):
    dh, dhe, hc, liste, gh = umgebung
    aufrufe = []

    def runde_ersatz(repo, ep, zustand, jetzt):
        aufrufe.append(1)
        assert len(aufrufe) < 10, "Schleife endet nie"
        zustand["fertig"] = True
        if len(aufrufe) == 3:
            zustand["epic_ende"] = True
        return []

    class Melder:
        def __init__(self):
            self.meldungen = []

        def melden(self, *a):
            self.meldungen.append(a)

    monkeypatch.setattr(dh, "runde", runde_ersatz)
    monkeypatch.setattr(dh, "_warten", lambda repo, ep: False)
    m = Melder()
    assert dh._schleife(REPO, EPIC, m) == 0
    assert len(aufrufe) == 3, "fertig allein beendet die Schleife nicht mehr"


# --- AC-2: erreicht -> PO bestaetigt -------------------------------------------------

def test_ac2_erreicht_fragt_den_po(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    hc.status(adr, "working")
    gh.add("Epic: erreicht\nBeleg: alles da", T0 + 50)
    runde(dh, hc, gh, z, T0 + 60)
    gruende = bestaetigen_gruende(z)
    assert len(gruende) == 1 and f"#{EPIC}" in gruende[0], z.get("gruende")
    assert gh.state == "open" and "schliessen" not in gh.namen() and not z.get("epic_ende")
    runde(dh, hc, gh, z, T0 + 120)
    assert len(pruef_runs(hc)) == 1 and len(gh.starts()) == 1


def test_ac2_urteil_vor_startmarke_zaehlt_nicht(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    gh.add("Epic: erreicht", T0 - 500)
    z = {}
    gestartet(dh, hc, gh, z)
    assert bestaetigen_gruende(z) == [] and gh.state == "open"


def test_ac2_urteil_ohne_schreibrecht_zaehlt_nicht(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    hc.status(adr, "working")
    gh.add("Epic: erreicht", T0 + 50, rolle="NONE")
    runde(dh, hc, gh, z, T0 + 60)
    assert bestaetigen_gruende(z) == [] and adr not in hc.kills()


# --- AC-3: bestaetigt -> abgeschlossen und geschlossen ---------------------------------

def test_ac3_bestaetigt_kommentiert_schliesst_und_endet(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    gh.add(f"Epic: Start {iso(T0 - 300)}", T0 - 300)
    gh.add("Epic: erreicht", T0 - 200)
    gh.add("Epic: bestätigt", T0 - 100)
    z = {}
    runde(dh, hc, gh, z, T0)
    runde(dh, hc, gh, z, T0 + 1)
    assert gh.ereignisse == [("kommentar", "Epic: abgeschlossen"), ("schliessen",)]
    assert gh.state == "closed" and z.get("epic_ende") and pruef_runs(hc) == []


def test_ac3_schliessen_scheitert_naechster_lauf_nur_schliessen(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    gh.add(f"Epic: Start {iso(T0 - 300)}", T0 - 300)
    gh.add("Epic: erreicht", T0 - 200)
    gh.add("Epic: bestätigt", T0 - 100)
    gh.fehler.add("schliessen")
    z = {}
    runde(dh, hc, gh, z, T0)
    out = runde(dh, hc, gh, z, T0 + 1)
    assert gh.state == "open" and not z.get("epic_ende")
    assert gh.anzahl("Epic: abgeschlossen") == 1
    assert sum(1 for x in out if "nicht prüfbar" in x) == 1, out
    gh.fehler.discard("schliessen")
    runde(dh, hc, gh, {}, T0 + 60)  # auch nach Neustart: nur noch schliessen
    assert gh.anzahl("Epic: abgeschlossen") == 1
    assert gh.state == "closed" and gh.namen().count("schliessen") == 1


# --- AC-4: nicht erreicht -> PO entscheidet ----------------------------------------------

def test_ac4_nicht_erreicht_oeffnet_nichts_und_nennt_den_weg(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    gh.add("Epic: nicht erreicht\nFehlt: Nachweis", T0 + 100)
    hc.status(adr, "idle", seit=100)
    runde(dh, hc, gh, z, T0 + 200)
    runde(dh, hc, gh, z, T0 + 260)
    assert len(pruef_runs(hc)) == 1 and len(gh.starts()) == 1, "kein neuer Start"
    assert gh.namen() == ["kommentar"] and gh.state == "open"
    assert [s["status"] for s in liste.eintraege] == ["closed", "closed"], "keine Aufgabe offen"
    assert not [a for a in hc.run_ids if "openspec.dirigent_ticket" in hc.terminals[a]["labels"]]
    gruende = [g for g in z.get("gruende") or [] if "Epic: neu" in g]
    assert len(gruende) == 1 and f"#{EPIC}" in gruende[0], z.get("gruende")
    assert not z.get("epic_ende")


def test_ac4_neu_mit_schreibrecht_startet_neue_pruefung(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    gh.add("Epic: nicht erreicht", T0 + 100)
    hc.status(adr, "idle", seit=100)
    runde(dh, hc, gh, z, T0 + 200)
    gh.add("Epic: neu", T0 + 210, rolle="NONE")
    runde(dh, hc, gh, z, T0 + 220)
    assert len(pruef_runs(hc)) == 1, "ohne Schreibrecht wirkungslos"
    gh.add("Epic: neu", T0 + 230)
    runde(dh, hc, gh, z, T0 + 240)
    assert len(pruef_runs(hc)) == 2 and len(gh.starts()) == 2
    assert [g for g in z.get("gruende") or [] if "Epic: neu" in g] == []


# --- AC-5: zurueckgestellt ------------------------------------------------------------------

@pytest.mark.parametrize("art", ["label", "kommentar"])
def test_ac5_zurueckgestellt_keine_pruefung_kein_grund_ende(umgebung, art):
    dh, dhe, hc, liste, gh = umgebung
    if art == "label":
        gh.labels = ["status:deferred"]
    else:
        gh.add("Epic: zurückgestellt", T0 - 50)
    z = {}
    runde(dh, hc, gh, z, T0)
    runde(dh, hc, gh, z, T0 + 1)
    assert pruef_runs(hc) == [] and gh.ereignisse == []
    assert z.get("gruende") == [] and z.get("epic_ende")


def test_ac5_neu_hebt_zurueckgestellt_auf_label_nicht(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    gh.add("Epic: zurückgestellt", T0 - 50)
    gh.add("Epic: neu", T0 - 10)
    gestartet(dh, hc, gh, {})
    gh.labels = ["status:deferred"]
    gh.add("Epic: neu", T0 + 5)
    z = {}
    runde(dh, hc, gh, z, T0 + 10)
    assert len(pruef_runs(hc)) == 1 and z.get("epic_ende")


# --- AC-6: Pruefsitzung beenden, ohne Ergebnis ---------------------------------------------

def test_ac6_urteil_und_ruhe_beendet_die_pruefsitzung(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    gh.add("Epic: erreicht\nBeleg", T0 + 100)
    hc.status(adr, "idle", seit=10)
    runde(dh, hc, gh, z, T0 + 110)
    assert adr not in hc.kills(), "erst nach RUHE_S Ruhe"
    hc.status(adr, "idle", seit=100)
    runde(dh, hc, gh, z, T0 + 200)
    assert adr in hc.kills()


@pytest.mark.parametrize("art", ["zu", "label", "kommentar"])
def test_ac6_epic_zu_oder_zurueckgestellt_ohne_urteil_beendet(umgebung, art):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    hc.status(adr, "working")
    if art == "zu":
        gh.state = "closed"
    elif art == "label":
        gh.labels = ["status:deferred"]
    else:
        gh.add("Epic: zurückgestellt", T0 + 30)
    runde(dh, hc, gh, z, T0 + 60)
    assert adr in hc.kills() and z.get("epic_ende")
    assert "schliessen" not in gh.namen() and gh.anzahl("Epic: abgeschlossen") == 0


def test_ac6_stumme_pruefsitzung_wird_beendet_ohne_neustart(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    runde(dh, hc, gh, z, T0 + dh.START_FRIST_S + 10)
    assert adr in hc.kills()
    runde(dh, hc, gh, z, T0 + dh.START_FRIST_S + 70)
    assert len(pruef_runs(hc)) == 1


def test_ac6_ohne_urteil_nach_frist_grund_kein_neustart(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    hc.beenden(adr)
    runde(dh, hc, gh, z, T0 + 600)
    assert not [g for g in z.get("gruende") or [] if "ohne Ergebnis" in g], "vor der Frist"
    spaet = T0 + FRIST_S + 10
    runde(dh, hc, gh, z, spaet)
    runde(dh, hc, gh, z, spaet + 60)
    assert len(pruef_runs(hc)) == 1 and len(gh.starts()) == 1
    assert any(f"#{EPIC}" in g and "ohne Ergebnis" in g for g in z.get("gruende") or []), \
        z.get("gruende")
    assert not z.get("epic_ende")


def test_ac6_lebende_sitzung_nach_frist_kein_grund(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    hc.status(adr, "working")
    runde(dh, hc, gh, z, T0 + FRIST_S + 10)
    assert not [g for g in z.get("gruende") or [] if "ohne Ergebnis" in g]


# --- AC-7: gh-Fehler -------------------------------------------------------------------------

def test_ac7_lesefehler_nichts_starten_eine_zeile(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    gh.fehler.add("lesen")
    z = {}
    runde(dh, hc, gh, z, T0)
    out = runde(dh, hc, gh, z, T0 + 1)
    assert hc.runs() == [] and gh.ereignisse == [] and not z.get("epic_ende")
    assert sum(1 for x in out if "nicht prüfbar" in x) == 1, out


def test_ac7_startmarke_nicht_schreibbar_kein_start(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    gh.fehler.add("kommentieren")
    z = {}
    runde(dh, hc, gh, z, T0)
    out = runde(dh, hc, gh, z, T0 + 1)
    assert hc.runs() == [] and gh.ereignisse == []
    assert sum(1 for x in out if "nicht prüfbar" in x) == 1, out


def test_ac7_abschluss_kommentar_scheitert_nicht_schliessen(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    gh.add(f"Epic: Start {iso(T0 - 300)}", T0 - 300)
    gh.add("Epic: erreicht", T0 - 200)
    gh.add("Epic: bestätigt", T0 - 100)
    gh.fehler.add("kommentieren")
    z = {}
    runde(dh, hc, gh, z, T0)
    out = runde(dh, hc, gh, z, T0 + 1)
    assert gh.state == "open" and gh.ereignisse == [] and not z.get("epic_ende")
    assert sum(1 for x in out if "nicht prüfbar" in x) == 1, out


# --- AC-8: Aufgaben noch offen -> keine Epic-Pruefung ---------------------------------------

def test_ac8_offene_aufgabe_keine_epic_pruefung(umgebung, monkeypatch):
    dh, dhe, hc, liste, gh = umgebung
    liste.eintraege = [aufgabe(11, status="closed"), aufgabe(12, vorgaenger=[11])]
    aufrufe = []
    monkeypatch.setattr(dhe, "schritt", lambda *a, **kw: aufrufe.append(a))
    z = {}
    runde(dh, hc, gh, z, T0)
    runde(dh, hc, gh, z, T0 + 1)
    assert aufrufe == [] and not z.get("fertig") and not z.get("epic_ende")
    assert pruef_runs(hc) == [] and gh.ereignisse == []
    assert [x for x in hc.gestartet() if x] == [f"{REPO}#12"], "Verhalten aus #1150 bleibt"


# --- Simulierter Durchlauf mit dem echten `runde` --------------------------------------------

def test_durchlauf_fertig_start_urteil_bestaetigung_schliessen(umgebung):
    dh, dhe, hc, liste, gh = umgebung
    z = {}
    adr = gestartet(dh, hc, gh, z)
    assert not z.get("epic_ende") and bestaetigen_gruende(z) == []
    hc.status(adr, "working")
    gh.add("Epic: erreicht\nBeleg: alle Aufgaben laufen zusammen", T0 + 100)
    hc.status(adr, "idle", seit=100)
    runde(dh, hc, gh, z, T0 + 200)
    assert adr in hc.kills()
    assert len(bestaetigen_gruende(z)) == 1 and gh.state == "open"
    runde(dh, hc, gh, z, T0 + 260)
    assert gh.state == "open" and not z.get("epic_ende"), "nie ohne Bestaetigung schliessen"
    gh.add("Epic: bestätigt", T0 + 300)
    runde(dh, hc, gh, z, T0 + 360)
    assert [e for e in gh.ereignisse if e[0] == "schliessen" or e[1] != gh.starts()[0]] == [
        ("kommentar", "Epic: abgeschlossen"), ("schliessen",)]
    assert gh.state == "closed" and z.get("epic_ende")
    assert bestaetigen_gruende(z) == []
    assert len(pruef_runs(hc)) == 1
