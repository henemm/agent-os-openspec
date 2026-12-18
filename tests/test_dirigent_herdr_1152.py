"""Neuer Dirigent 3/6, Teil 1 (#1152): Abnahme je geschlossener Aufgabe.

Ersatz-`hc` und Ersatz-Aufgabenliste aus tests/test_dirigent_herdr_1150.py. Angenommene
Schnittstelle von `core/hooks/dirigent_herdr_abnahme.py` (dha):

- `abnahme_stand(issue, kommentare, stichtag, jetzt) -> None|"pruefen"|"laeuft"|"erreicht"|"po"`
  (rein). `issue` = {"state": "open"|"closed", "grund": "completed"|"not_planned"|None,
  "closed_at": float, "labels": [str]}; Kommentare {"rolle", "text", "zeit"} wie
  `dirigent_abnahme.kommentare`; `stichtag` Sekunden.
- Austauschbare gh-Stellen (im Test ersetzt): `issue_lesen(repo, n) -> dict`,
  `kommentare_lesen(repo, n) -> list`, `kommentieren(repo, n, text) -> bool`,
  `oeffnen(repo, n) -> (bool, str)`, `freigeben(repo, n, jetzt) -> int`, `auftrag(repo, n) -> str`;
  jeder Fehler beim Lesen wirft, `kommentieren`/`oeffnen` melden Misserfolg per Rueckgabewert.
- `ERGEBNIS_FRIST_S` (1800). Eingebunden in `dirigent_herdr.runde`; Gruende in `zustand["gruende"]`.
"""
import importlib
import os
from datetime import datetime, timezone
from pathlib import Path

import pytest

from test_dirigent_herdr_1150 import (  # noqa: E402
    EIGEN, EPIC, REPO, T0, FakeHc, Liste, aufgabe, lagebild)

STICHTAG = T0 - 10_000


def iso(ts):
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()


def k(text, zeit, rolle="OWNER"):
    return {"rolle": rolle, "text": text, "zeit": zeit}


def issue(state="closed", closed_at=T0 - 100, grund="completed", labels=()):
    return {"state": state, "grund": grund, "closed_at": closed_at, "labels": list(labels)}


class FakeGh:
    """Ersatz fuer die gh-Stellen von dha; Zustand kommt aus der Aufgabenliste + Kommentaren."""

    def __init__(self, liste):
        self.liste = liste
        self.jetzt = T0
        self.komm = {EPIC: [k(f"Abnahme: Stichtag {iso(STICHTAG)}", STICHTAG)]}
        self.extra = {}  # n -> {closed_at, grund, labels}
        self.ereignisse = []
        self.fehler = set()
        self.folge = {}  # n -> [Issue-Daten fuer die naechsten Lesevorgaenge]
        self.lesen_n = []

    def schliessen(self, n, zeit=T0 - 100, grund="completed", labels=()):
        self.liste.schliessen(n)
        self.extra[n] = {"closed_at": zeit, "grund": grund, "labels": list(labels)}

    def add(self, n, text, zeit, rolle="OWNER"):
        self.komm.setdefault(n, []).append(k(text, zeit, rolle))

    def texte(self, n):
        return [c["text"].splitlines()[0] for c in self.komm.get(n, [])]

    def anzahl(self, n, erste_zeile):
        return sum(1 for t in self.texte(n) if t == erste_zeile)

    def issue_lesen(self, repo, n):
        self.lesen_n.append(n)
        if "lesen" in self.fehler:
            raise RuntimeError("gh kaputt")
        if self.folge.get(n):
            return self.folge[n].pop(0)
        e = next(x for x in self.liste.eintraege if x["n"] == n)
        ex = self.extra.get(n, {})
        return issue(e["status"], ex.get("closed_at", T0 - 100), ex.get("grund", "completed"),
                     ex.get("labels", ()))

    def kommentare_lesen(self, repo, n):
        if "lesen" in self.fehler:
            raise RuntimeError("gh kaputt")
        return [dict(c) for c in self.komm.get(n, [])]

    def kommentieren(self, repo, n, text):
        if "kommentieren" in self.fehler:
            return False
        self.add(n, text, self.jetzt)
        self.ereignisse.append(("kommentar", n, text.splitlines()[0]))
        return True

    def oeffnen(self, repo, n):
        if "oeffnen" in self.fehler:
            return False, "gh Exit 1"
        for e in self.liste.eintraege:
            if e["n"] == n:
                e["status"] = "open"
        self.ereignisse.append(("oeffnen", n))
        return True, "ok"

    def freigeben(self, repo, n, jetzt):
        if "freigeben" in self.fehler:
            raise RuntimeError("gh kaputt")
        self.ereignisse.append(("freigeben", n))
        return 1

    def auftrag(self, repo, n):
        return f"ABNAHME-AUFTRAG {n}"

    def namen(self):
        return [e[0] for e in self.ereignisse]


@pytest.fixture
def dha():
    return importlib.import_module("dirigent_herdr_abnahme")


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
    dha = importlib.import_module("dirigent_herdr_abnahme")
    hc = FakeHc(home)
    liste = Liste(aufgabe(11), aufgabe(12, vorgaenger=[11]), aufgabe(13))
    gh = FakeGh(liste)
    monkeypatch.setattr(dh, "_hc", hc)
    monkeypatch.setattr(dh, "_aufgaben", liste)
    for name in ("issue_lesen", "kommentare_lesen", "kommentieren", "oeffnen", "freigeben",
                 "auftrag"):
        monkeypatch.setattr(dha, name, getattr(gh, name))
    return dh, dha, hc, liste, gh, dienst


def runde(dh, hc, gh, z, jetzt):
    lagebild(Path(os.environ["OPENSPEC_DIRIGENT_DIR"]), zeitpunkt=jetzt)
    hc.jetzt = gh.jetzt = jetzt
    return dh.runde(REPO, EPIC, z, jetzt)


def pruef_runs(hc):
    return [a for a in hc.run_ids if "openspec.dirigent_pruefung" in hc.terminals[a]["labels"]]


def umsetz_runs(hc):
    return [a for a in hc.run_ids if "openspec.dirigent_ticket" in hc.terminals[a]["labels"]]


def nur_11_und_12(liste):
    liste.eintraege = [aufgabe(11, status="closed"), aufgabe(12, vorgaenger=[11])]


# --- Reine Funktion: abnahme_stand ----------------------------------------------

def test_stand_pruefen_und_nicht_pruefen(dha):
    s = lambda iss, komm=(), st=STICHTAG: dha.abnahme_stand(iss, list(komm), st, T0)  # noqa: E731
    assert s(issue()) == "pruefen"
    assert s(issue("open")) is None
    assert s(issue(grund="not_planned")) is None
    assert s(issue(closed_at=STICHTAG - 1)) is None


def test_stand_erreicht_und_ungueltige_urteile(dha):
    start = k(f"Abnahme: Start {iso(T0)}", T0)
    iss = issue(closed_at=T0 - 50)
    assert dha.abnahme_stand(iss, [start, k("Abnahme: erreicht\nBeleg", T0 + 5)],
                             STICHTAG, T0 + 10) == "erreicht"
    assert dha.abnahme_stand(iss, [k("Abnahme: erreicht", T0 - 5), start], STICHTAG, T0 + 10) \
        == "laeuft", "Urteil von vor der Startmarke zaehlt nicht"
    assert dha.abnahme_stand(iss, [start, k("Abnahme: erreicht", T0 + 5, rolle="NONE")],
                             STICHTAG, T0 + 10) == "laeuft", "ohne Schreibrecht zaehlt nicht"


def test_stand_zurueckgestellt_und_neu(dha):
    iss = issue(labels=["status:deferred"])
    assert dha.abnahme_stand(iss, [], STICHTAG, T0) is None
    assert dha.abnahme_stand(issue(), [k("Abnahme: zurückgestellt", T0 - 50)], STICHTAG, T0) is None
    neu = k("Abnahme: neu", T0 - 20)
    assert dha.abnahme_stand(issue(), [k("Abnahme: zurückgestellt", T0 - 50), neu],
                             STICHTAG, T0) == "pruefen"


def test_stand_nicht_erreicht_dann_laeuft_dann_po(dha):
    iss = issue(closed_at=T0 - 50)
    s1 = k("Abnahme: Start x", T0)
    v1 = k("Abnahme: nicht erreicht\nFehlt: Code", T0 + 5)
    assert dha.abnahme_stand(iss, [s1, v1], STICHTAG, T0 + 10) == "laeuft"
    w = k("Abnahme: wieder geöffnet", T0 + 20)
    zu2 = issue(closed_at=T0 + 100)
    s2, v2 = k("Abnahme: Start y", T0 + 110), k("Abnahme: nicht erreicht", T0 + 120)
    assert dha.abnahme_stand(zu2, [s1, v1, w, s2, v2], STICHTAG, T0 + 130) == "po"
    assert dha.abnahme_stand(zu2, [s1, v1, w], STICHTAG, T0 + 130) == "pruefen"
    # Kommentar geschrieben, Oeffnen gescheitert (Regel 8): nur das Oeffnen steht aus
    assert dha.abnahme_stand(iss, [s1, v1, k("Abnahme: wieder geöffnet", T0 + 20)],
                             STICHTAG, T0 + 30) == "laeuft"


def test_stand_po_neu_setzt_zaehler_zurueck_und_po_schliesst_selbst(dha):
    s1, v1 = k("Abnahme: Start x", T0), k("Abnahme: nicht erreicht", T0 + 5)
    w = k("Abnahme: wieder geöffnet", T0 + 20)
    s2, v2 = k("Abnahme: Start y", T0 + 110), k("Abnahme: nicht erreicht", T0 + 120)
    p = k("Abnahme: PO entscheidet", T0 + 130)
    zu = issue(closed_at=T0 + 100)
    assert dha.abnahme_stand(zu, [s1, v1, w, s2, v2, p], STICHTAG, T0 + 140) == "po"
    neu = k("Abnahme: neu", T0 + 150)
    assert dha.abnahme_stand(zu, [s1, v1, w, s2, v2, p, neu], STICHTAG, T0 + 160) == "pruefen"
    neu_ohne_recht = k("Abnahme: neu", T0 + 150, rolle="NONE")
    assert dha.abnahme_stand(zu, [s1, v1, w, s2, v2, p, neu_ohne_recht], STICHTAG, T0 + 160) \
        == "po"
    selbst = issue(closed_at=T0 + 200)
    assert dha.abnahme_stand(selbst, [s1, v1, w, s2, v2, p], STICHTAG, T0 + 210) is None


def test_stand_po_schliesst_waehrend_der_pruefung(dha):
    start = k("Abnahme: Start x", T0)
    assert dha.abnahme_stand(issue(closed_at=T0 + 50), [start], STICHTAG, T0 + 60) is None
    assert dha.abnahme_stand(issue(closed_at=T0 + 50, grund="not_planned"), [start],
                             STICHTAG, T0 + 60) is None


# --- AC-1 / AC-9: Pruefsitzung starten, Stichtag, Reihenfolge ------------------------

def test_ac1_pruefsitzung_mit_label_ohne_ticket_und_startmarke_vorher(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    gh.schliessen(11)
    runde(dh, hc, gh, {}, T0)
    assert len(pruef_runs(hc)) == 1 and umsetz_runs(hc) == [], "kein Umsetzungsstart daneben"
    t = hc.terminals[pruef_runs(hc)[0]]
    assert t["labels"]["openspec.dirigent_pruefung"] == f"{REPO}#11"
    assert t["labels"]["openspec.dirigent_epic"] == f"{REPO}#{EPIC}"
    assert "openspec.ticket" not in t["labels"]
    assert t["argv"][0] == "claude" and t["argv"][-1] == "ABNAHME-AUFTRAG 11"
    assert gh.texte(11) == [gh.texte(11)[0]] and gh.texte(11)[0].startswith("Abnahme: Start ")
    assert gh.namen() == ["kommentar"], "Startmarke kommt vor dem Start (und als Einziges)"


def test_ac1_genau_ein_start_auch_nach_neustart(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    gh.schliessen(11)
    runde(dh, hc, gh, {}, T0)
    hc.status(pruef_runs(hc)[0], "working")
    runde(dh, hc, gh, {}, T0 + 60)  # frischer Zustand = Neustart des Dirigenten
    runde(dh, hc, gh, {}, T0 + 120)
    assert len(pruef_runs(hc)) == 1
    assert sum(1 for t in gh.texte(11) if t.startswith("Abnahme: Start")) == 1


def test_stichtag_wird_beim_ersten_lauf_geschrieben_und_alles_davor_nie_geprueft(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    gh.komm[EPIC] = []
    gh.schliessen(11, zeit=T0 - 500)
    runde(dh, hc, gh, {}, T0)
    assert gh.anzahl(EPIC, gh.texte(EPIC)[0]) == 1 and gh.texte(EPIC)[0].startswith(
        "Abnahme: Stichtag ")
    assert pruef_runs(hc) == [] and gh.texte(11) == []
    assert hc.gestartet() == [f"{REPO}#13"] or hc.gestartet() == [f"{REPO}#12"]


def test_stichtag_nicht_schreibbar_heisst_nichts_pruefen(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    gh.komm[EPIC] = []
    gh.fehler.add("kommentieren")
    gh.schliessen(11, zeit=T0 + 1)
    runde(dh, hc, gh, {}, T0 + 5)
    assert pruef_runs(hc) == [] and gh.ereignisse == []


def test_ac2_vor_stichtag_und_nicht_geplant_gilt_als_erledigt(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    liste.eintraege = [aufgabe(11, status="closed"), aufgabe(12, vorgaenger=[11]),
                       aufgabe(13, status="closed")]
    gh.extra[11] = {"closed_at": STICHTAG - 5}
    gh.extra[13] = {"closed_at": T0 - 5, "grund": "not_planned"}
    runde(dh, hc, gh, {}, T0)
    assert pruef_runs(hc) == []
    assert hc.gestartet() == [f"{REPO}#12"]


def test_ac9_ruhende_umsetzungssitzung_endet_wie_bisher_und_pruefung_startet(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    adr = hc.neu(labels={"openspec.dirigent_ticket": f"{REPO}#11",
                         "openspec.epic": f"{REPO}#{EPIC}", "openspec.ticket": "11"},
                 status="done", seit=120, cwd=str(Path(os.environ["HOME"]) / "Developer" / REPO))
    runde(dh, hc, gh, {}, T0)
    assert adr in hc.kills()
    assert len(pruef_runs(hc)) == 1


# --- AC-3: erreicht --------------------------------------------------------------------

def test_ac3_erreicht_beendet_pruefsitzung_nach_ruhe_und_gibt_den_weg_frei(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, "Abnahme: erreicht\nBeleg: ok", T0 + 100)
    hc.status(adr, "idle", seit=10)
    runde(dh, hc, gh, z, T0 + 110)
    assert adr not in hc.kills(), "erst nach RUHE_S Ruhe"
    assert umsetz_runs(hc) == []
    hc.status(adr, "idle", seit=100)
    runde(dh, hc, gh, z, T0 + 200)
    assert adr in hc.kills()
    runde(dh, hc, gh, z, T0 + 260)
    assert [x for x in hc.gestartet() if x] == [f"{REPO}#12"]


# --- AC-4: erstes "nicht erreicht" -------------------------------------------------------

def test_ac4_erstes_nicht_erreicht_oeffnet_wieder_und_setzt_starts_zurueck(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, "Abnahme: nicht erreicht\nFehlt: Code", T0 + 100)
    hc.status(adr, "idle", seit=100)
    z["starts"] = {11: 2}
    z["aufgegeben"] = {11}
    runde(dh, hc, gh, z, T0 + 200)
    namen = [e for e in gh.ereignisse if e[1] == 11 and e[0] != "kommentar" or e[2:] ==
             ("Abnahme: wieder geöffnet",)]
    assert [e[0] for e in namen] == ["freigeben", "kommentar", "oeffnen"], gh.ereignisse
    assert adr in hc.kills()
    assert [x for x in hc.gestartet() if x] == [f"{REPO}#11"] and z["starts"][11] == 1
    assert 11 not in z["aufgegeben"]


# --- AC-5 / AC-6: zweites "nicht erreicht", PO entscheidet -------------------------------

def zweites_nicht_erreicht(dh, hc, liste, gh):
    nur_11_und_12(liste)
    gh.schliessen(11, zeit=T0 + 100)
    gh.add(11, "Abnahme: Start a", T0 - 50)
    gh.add(11, "Abnahme: nicht erreicht", T0 - 40)
    gh.add(11, "Abnahme: wieder geöffnet", T0 - 30)
    gh.add(11, "Abnahme: Start b", T0 + 110)
    gh.add(11, "Abnahme: nicht erreicht\nFehlt: Nachweis", T0 + 120)


def test_ac5_zweites_nicht_erreicht_fragt_den_po_und_oeffnet_nicht(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    zweites_nicht_erreicht(dh, hc, liste, gh)
    z = {}
    runde(dh, hc, gh, z, T0 + 200)
    runde(dh, hc, gh, z, T0 + 260)
    assert "oeffnen" not in gh.namen()
    assert gh.anzahl(11, "Abnahme: PO entscheidet") == 1
    assert len(z["gruende"]) == 1 and "#11" in z["gruende"][0]
    assert "Abnahme: neu" in z["gruende"][0]
    assert hc.runs() == [] and not z.get("fertig")


def test_ac6_neu_vom_po_startet_neuen_anlauf_nur_mit_schreibrecht(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    zweites_nicht_erreicht(dh, hc, liste, gh)
    z = {}
    runde(dh, hc, gh, z, T0 + 200)
    gh.add(11, "Abnahme: neu", T0 + 210, rolle="NONE")
    runde(dh, hc, gh, z, T0 + 220)
    assert pruef_runs(hc) == [], "ohne Schreibrecht wirkungslos"
    gh.add(11, "Abnahme: neu", T0 + 230)
    runde(dh, hc, gh, z, T0 + 240)
    assert len(pruef_runs(hc)) == 1
    assert z.get("gruende") == []


# --- AC-7: PO schliesst waehrend der Pruefung ---------------------------------------------

def test_ac7_po_schliesst_waehrend_der_pruefung_nichts_oeffnen_pruefung_beenden(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    hc.status(adr, "working")
    gh.schliessen(11, zeit=T0 + 50)  # PO schliesst nach der Startmarke
    runde(dh, hc, gh, z, T0 + 60)
    assert adr in hc.kills() and "oeffnen" not in gh.namen()
    assert z.get("gruende") == [] and gh.anzahl(11, "Abnahme: PO entscheidet") == 0


def test_ac7_nicht_geplant_waehrend_der_pruefung(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    hc.status(adr, "working")
    gh.schliessen(11, zeit=T0 - 100, grund="not_planned")
    runde(dh, hc, gh, z, T0 + 60)
    assert adr in hc.kills() and "oeffnen" not in gh.namen()


def test_ac7_issue_wird_vor_dem_oeffnen_neu_gelesen(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, "Abnahme: nicht erreicht", T0 + 100)
    hc.status(adr, "idle", seit=100)
    # beim zweiten Lesen hat der PO inzwischen (nach der Startmarke) selbst geschlossen
    gh.folge[11] = [issue(closed_at=T0 - 100), issue(closed_at=T0 + 150)]
    gh.lesen_n.clear()
    runde(dh, hc, gh, z, T0 + 200)
    assert gh.lesen_n.count(11) >= 2
    assert "oeffnen" not in gh.namen()


# --- AC-8: zurueckgestellt ----------------------------------------------------------------

def test_ac8_zurueckgestellt_label_und_kommentar_keine_pruefung_keine_frage(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    liste.eintraege = [aufgabe(11, status="closed"), aufgabe(13, status="closed")]
    gh.schliessen(11, labels=["status:deferred"])
    gh.schliessen(13)
    gh.add(13, "Abnahme: zurückgestellt", T0 - 50)
    z = {}
    runde(dh, hc, gh, z, T0)
    assert pruef_runs(hc) == [] and z.get("gruende") == []
    gh.add(13, "Abnahme: neu", T0 + 10)
    runde(dh, hc, gh, z, T0 + 20)
    assert len(pruef_runs(hc)) == 1
    assert hc.terminals[pruef_runs(hc)[0]]["labels"]["openspec.dirigent_pruefung"] == f"{REPO}#13"


# --- AC-10 / AC-11: Fehler, Neustart, ohne Ergebnis ---------------------------------------

def test_ac10_lesefehler_nichts_oeffnen_nichts_starten(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    gh.schliessen(11)
    gh.fehler.add("lesen")
    out = runde(dh, hc, gh, {}, T0)
    assert hc.runs() == [] and gh.ereignisse == []
    assert any("nicht prüfbar" in z for z in out)


def test_ac10_kommentieren_scheitert_dann_wird_nicht_geoeffnet(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, "Abnahme: nicht erreicht", T0 + 100)
    hc.status(adr, "idle", seit=100)
    gh.fehler.add("kommentieren")
    runde(dh, hc, gh, z, T0 + 200)
    assert "oeffnen" not in gh.namen() and umsetz_runs(hc) == []


def test_ac10_oeffnen_scheitert_naechster_lauf_oeffnet_ohne_zweiten_kommentar(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, "Abnahme: nicht erreicht", T0 + 100)
    hc.status(adr, "idle", seit=100)
    gh.fehler.add("oeffnen")
    runde(dh, hc, gh, z, T0 + 200)
    assert gh.anzahl(11, "Abnahme: wieder geöffnet") == 1 and umsetz_runs(hc) == []
    gh.fehler.discard("oeffnen")
    runde(dh, hc, gh, z, T0 + 260)
    assert gh.anzahl(11, "Abnahme: wieder geöffnet") == 1
    assert gh.namen().count("oeffnen") == 1
    assert [x for x in hc.gestartet() if x] == [f"{REPO}#11"]


def test_ac10_freigeben_scheitert_dann_wird_nicht_geoeffnet(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, "Abnahme: nicht erreicht", T0 + 100)
    hc.status(adr, "idle", seit=100)
    gh.fehler.add("freigeben")
    runde(dh, hc, gh, z, T0 + 200)
    assert "oeffnen" not in gh.namen()


def test_ac11_ohne_urteil_nach_frist_grund_kein_oeffnen_kein_neustart(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    hc.beenden(adr)
    spaet = T0 + dha.ERGEBNIS_FRIST_S + 10
    runde(dh, hc, gh, z, spaet)
    runde(dh, hc, gh, z, spaet + 60)
    assert len(pruef_runs(hc)) == 1 and "oeffnen" not in gh.namen()
    assert any("#11" in g and "ohne Ergebnis" in g for g in z["gruende"]), z["gruende"]


def test_ac11_stumme_pruefsitzung_wird_beendet(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    runde(dh, hc, gh, z, T0 + dh.START_FRIST_S + 10)
    assert adr in hc.kills()


def test_ac10_pruefsitzung_wird_nach_neustart_ueber_das_label_wiedergefunden(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    runde(dh, hc, gh, {}, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, "Abnahme: erreicht", T0 + 50)
    hc.status(adr, "idle", seit=100)
    runde(dh, hc, gh, {}, T0 + 200)  # leerer Zustand = Neustart
    assert adr in hc.kills()


# --- AC-12: alter Weg unveraendert --------------------------------------------------------

def test_ac12_erledigt_und_bereit_bleiben_unveraendert(dha):
    import dirigent
    assert dirigent._erledigt({"status": "closed"}) is True
    assert dirigent._erledigt({"status": "closed", "abnahme": "erreicht"}) is True
    for st in ("pruefen", "laeuft", "po"):
        assert dirigent._erledigt({"status": "closed", "abnahme": st}) is False
    soll = [aufgabe(1, abnahme="po"), aufgabe(2)]
    assert dirigent._bereit(soll, set()) == [2]


# --- Adversary-Befunde F001-F005 ----------------------------------------------------------

def test_f001_stichtag_ist_github_zeit_nicht_lokale_uhr(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    gh.komm[EPIC] = []
    nur_11_und_12(liste)
    gh.schliessen(11, zeit=T0 + 3)
    lagebild(Path(os.environ["OPENSPEC_DIRIGENT_DIR"]), zeitpunkt=T0)
    hc.jetzt, gh.jetzt = T0, T0 + 7  # GitHub-Zeit des Kommentars weicht von der Uhr ab
    z = {}
    dh.runde(REPO, EPIC, z, T0)
    assert z["stichtag"] == T0 + 7
    assert pruef_runs(hc) == [], "vor dem GitHub-Stichtag geschlossen: nie pruefen"


def test_f001_stichtag_nach_dem_schreiben_unlesbar_heisst_nicht_pruefbar(umgebung, monkeypatch):
    dh, dha, hc, liste, gh, _ = umgebung
    gh.komm[EPIC] = []
    gh.schliessen(11, zeit=T0 + 1)
    monkeypatch.setattr(dha, "kommentieren", lambda repo, n, text: True)  # landet nicht
    out = runde(dh, hc, gh, {}, T0 + 5)
    assert hc.runs() == [] and any("nicht prüfbar" in x for x in out)


def test_f002_startmarke_gleichzeitig_mit_schliessung_zaehlt_als_pruefung(dha):
    start = k("Abnahme: Start x", T0)
    erreicht = k("Abnahme: erreicht", T0 + 5)
    assert dha.abnahme_stand(issue(closed_at=T0), [start, erreicht], STICHTAG, T0 + 10) \
        == "erreicht"
    assert dha.abnahme_stand(issue(closed_at=T0), [start], STICHTAG, T0 + 10) == "laeuft"


def test_f003_label_zurueckgestellt_bleibt_trotz_neu(dha):
    iss = issue(labels=["status:deferred"])
    assert dha.abnahme_stand(iss, [k("Abnahme: neu", T0 - 10)], STICHTAG, T0) is None


@pytest.mark.parametrize("antwort", [{}, {"state": "CLOSED", "stateReason": "COMPLETED"}])
def test_f005_unvollstaendige_gh_antwort_wirft(antwort, monkeypatch):
    dha = importlib.import_module("dirigent_herdr_abnahme")
    importlib.reload(dha)  # echte issue_lesen (autouse-Ersatz aus conftest umgehen)
    monkeypatch.setattr(dha.da, "_gh_json", lambda args, repo: dict(antwort))
    with pytest.raises(RuntimeError):
        dha.issue_lesen(REPO, 11)


def test_f005_vollstaendige_gh_antwort(monkeypatch):
    dha = importlib.import_module("dirigent_herdr_abnahme")
    importlib.reload(dha)
    monkeypatch.setattr(dha.da, "_gh_json", lambda args, repo: {
        "state": "CLOSED", "stateReason": "NOT_PLANNED", "closedAt": iso(T0),
        "labels": [{"name": "status:deferred"}]})
    assert dha.issue_lesen(REPO, 11) == {"state": "closed", "grund": "not_planned",
                                         "closed_at": T0, "labels": ["status:deferred"]}


# --- #1189: Abnahme kann mit „warten bis <Zeitpunkt>“ enden -------------------------------

BIS = T0 + 7200
WARTEN = f"Abnahme: warten bis {iso(BIS)}"
START = k(f"Abnahme: Start {iso(T0)}", T0)
ZU = issue(closed_at=T0 - 50)


def stand_1189(dha, komm, jetzt, iss=ZU):
    return dha.abnahme_stand(iss, [START, *komm], STICHTAG, jetzt)


def test_1189_ac1_ac2_stand_vor_und_ab_dem_zeitpunkt(dha):
    w = k(WARTEN, T0 + 60)
    assert stand_1189(dha, [w], BIS - 1) == "wartet"
    assert stand_1189(dha, [w], BIS) == "pruefen"
    assert stand_1189(dha, [w], BIS + 5) == "pruefen"


def test_1189_ac2_neue_startmarke_entwertet_den_warte_kommentar(dha):
    w = k(WARTEN, T0 + 60)
    neu = k(f"Abnahme: Start {iso(BIS)}", BIS)
    assert dha.abnahme_stand(ZU, [START, w, neu], STICHTAG, BIS + 5) == "laeuft"


def test_1189_ac4_ungueltiger_warte_kommentar_wird_ignoriert(dha):
    for text, rolle in ((WARTEN, "NONE"), ("Abnahme: warten bis 2099-01-01T07:45:00", "OWNER"),
                        ("Abnahme: warten bis morgen frueh", "OWNER"),
                        (f"Kommentar\n{WARTEN}", "OWNER")):
        assert stand_1189(dha, [k(text, T0 + 60, rolle)], T0 + 100) == "laeuft", text


def test_1189_ac5_urteil_schlaegt_warten(dha):
    w = k(WARTEN, T0 + 60)
    assert stand_1189(dha, [w, k("Abnahme: erreicht\nok", T0 + 70)], T0 + 100) == "erreicht"
    assert stand_1189(dha, [w, k("Abnahme: nicht erreicht\nnein", T0 + 70)], T0 + 100) == "laeuft"
    assert stand_1189(dha, [k("Abnahme: erreicht\nok", T0 + 50), w], T0 + 100) == "erreicht"


def test_1189_ac1_ac3_runde_vor_dem_zeitpunkt_kein_start_keine_meldung(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, WARTEN, T0 + 60)
    hc.status(adr, "working", seit=0)
    runde(dh, hc, gh, z, T0 + 70)
    assert adr not in hc.kills(), "nicht ruhende Sitzung bleibt unberuehrt"
    hc.status(adr, "idle", seit=100)
    spaet = T0 + dha.ERGEBNIS_FRIST_S + 100
    runde(dh, hc, gh, z, spaet)
    assert adr in hc.kills(), "ruhende Sitzung endet als Urteil liegt vor"
    runde(dh, hc, gh, z, spaet + 60)
    assert len(pruef_runs(hc)) == 1 and "oeffnen" not in gh.namen()
    assert gh.anzahl(11, gh.texte(11)[0]) == 1 and sum(
        1 for t in gh.texte(11) if t.startswith("Abnahme: Start")) == 1
    texte = " ".join(z["gruende"])
    assert "ohne Ergebnis" not in texte and "keine Aufgabe startbar" not in texte.lower()
    assert f"Abnahme von #11 wartet bis {iso(BIS)}" in z["gruende"]
    assert not z.get("fertig"), "das Epic endet nicht"


def test_1189_ac2_runde_ab_dem_zeitpunkt_neue_startmarke_und_eine_pruefsitzung(umgebung):
    dh, dha, hc, liste, gh, _ = umgebung
    nur_11_und_12(liste)
    gh.schliessen(11)
    z = {}
    runde(dh, hc, gh, z, T0)
    adr = pruef_runs(hc)[0]
    gh.add(11, WARTEN, T0 + 60)
    hc.beenden(adr)
    runde(dh, hc, gh, z, BIS - 10)
    assert len(pruef_runs(hc)) == 1
    runde(dh, hc, gh, z, BIS + 10)
    assert len(pruef_runs(hc)) == 2
    assert sum(1 for t in gh.texte(11) if t.startswith("Abnahme: Start")) == 2
    runde(dh, hc, gh, z, BIS + 70)
    assert len(pruef_runs(hc)) == 2, "keine weitere Sitzung"


def test_1189_ac6_auftrag_nennt_die_option_und_basistext_bleibt(dha, monkeypatch):
    import dirigent_abnahme as da
    monkeypatch.setattr(da, "auftrag_text", lambda repo, n, kein_pr, hinweis="": f"BASIS {n}")
    text = dha.auftrag(REPO, 7)
    assert text.startswith("BASIS 7")
    assert "Abnahme: warten bis <ISO-Zeit mit Zone>" in text
    assert da.auftrag_text(REPO, 7, False) == "BASIS 7"
