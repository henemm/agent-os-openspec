"""Bewaehrte Start- und Zuordnungsregeln im neuen Dirigenten (#1174, Teil von #1149).

Spec: docs/specs/fast/fix-1174-startregeln.md. Ersatz-`hc`, Aufgabenliste und Ersatz-GitHub
kommen aus tests/test_dirigent_herdr_1150.py, _1152.py und _1153.py; alle Daten sind erfunden.

Angenommene Schnittstelle:
- `dirigent.vorgaenger_refs(text) -> [(Repo, Nummer)]` (AC-3).
- `dirigent_herdr._aufgaben` ruft `dirigent._soll` mit einem Schalter, mit dem eine nicht
  lesbare Voraussetzung ausserhalb des Epics als offen gilt; der alte Weg (`dirigent._soll`
  ohne Schalter) bleibt unveraendert (AC-2). Geprueft wird nur das Verhalten, nicht der Name.
"""
import importlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_dirigent_herdr_1150 import (  # noqa: E402,F401
    EPIC, REPO, T0, Liste, aufgabe, lagebild, umgebung)
from test_dirigent_herdr_1152 import FakeGh  # noqa: E402
from test_dirigent_herdr_1153 import L_PRUEF, u  # noqa: E402,F401
from test_dirigent_herdr_1153 import runde as runde53  # noqa: E402

dirigent = importlib.import_module("dirigent")
ns_mod = importlib.import_module("next_suggestion")
dl = importlib.import_module("dirigent_limit")
DH = importlib.import_module("dirigent_herdr")
ECHT_AUFGABEN = DH._aufgaben  # vor jedem monkeypatch der Fixtures festgehalten
HOOKS = Path(__file__).resolve().parents[1] / "core" / "hooks"

FREMD_REPO = "anderes-repo"
L_TICKET = "openspec.dirigent_ticket"


# --- Hilfen -----------------------------------------------------------------------

@pytest.fixture
def welt(umgebung, monkeypatch):
    """1150-Umgebung plus Ersatz-GitHub fuer die Abnahme (keine echten gh-Aufrufe) und ein
    erfundener eigener Rechner mit 2 Plaetzen (ein fremdes Terminal belegt dann keinen
    Platz, den die eigene Aufgabe braucht)."""
    dh, hc, liste, dienst, home = umgebung
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Testrechner")
    (dienst / "rechner.json").write_text(json.dumps(
        {"Testrechner": {"plaetze": 2, "zugang": "lokal"}}), encoding="utf-8")
    dha = importlib.import_module("dirigent_herdr_abnahme")
    gh = FakeGh(liste)
    for name in ("issue_lesen", "kommentare_lesen", "kommentieren", "oeffnen", "freigeben",
                 "auftrag"):
        monkeypatch.setattr(dha, name, getattr(gh, name))
    return dh, hc, liste, gh, dienst, home


def runde(welt_, z, jetzt):
    dh, hc, _liste, gh, dienst, _home = welt_
    lagebild(dienst, zeitpunkt=jetzt)
    hc.jetzt = gh.jetzt = jetzt
    return dh.runde(REPO, EPIC, z, jetzt)


def fremd_teil(n, status="closed"):
    """Teil des Epics aus einem anderen Repo, wie ihn `dirigent._soll` liefert (#982)."""
    return {"n": n, "status": status, "repo": FREMD_REPO, "fremd": True, "labels": [],
            "vorgaenger": []}


def umsetz_n(hc):
    return [int(lab.split("#")[1]) for lab in hc.gestartet() if lab]


# --- AC-1: Repo und Nummer (#1090) ------------------------------------------------------

def _ac1_welt(welt_):
    dh, hc, liste, _gh, _dienst, home = welt_
    (home / "Developer" / FREMD_REPO).mkdir(parents=True, exist_ok=True)
    liste.eintraege = [aufgabe(5), fremd_teil(5, "closed")]
    fremd_term = hc.neu(cwd=str(home / "Developer" / FREMD_REPO),
                        labels={L_TICKET: f"{FREMD_REPO}#5", "openspec.ticket": "5"},
                        status="working")
    return fremd_term


def test_ac1_eigene_nummer_startet_genau_einmal_trotz_fremdem_terminal(welt):
    dh, hc, liste, _gh, _dienst, _home = welt
    fremd_term = _ac1_welt(welt)
    z = {}
    runde(welt, z, T0)
    assert hc.gestartet() == [f"{REPO}#5"], \
        "eigene #5 muss genau einmal starten; das Terminal mit anderes-repo#5 blockiert sie nicht"
    eigen = hc.run_ids[0]
    hc.status(eigen, "working")
    for k in range(1, 4):
        runde(welt, z, T0 + 60 * k)
    assert hc.gestartet() == [f"{REPO}#5"], "kein zweiter Start der eigenen #5"
    assert fremd_term not in hc.kills(), "das fremde Terminal wird nie beendet"


def test_ac1_beenden_liest_den_eintrag_der_eigenen_nummer(welt):
    """Eigene #5 offen, fremde anderes-repo#5 geschlossen: die ruhende eigene Sitzung ist
    nicht fertig und darf nicht beendet werden (sonst Start erneut)."""
    dh, hc, liste, _gh, _dienst, _home = welt
    _ac1_welt(welt)
    z = {}
    runde(welt, z, T0)
    eigen = hc.run_ids[0]
    hc.jetzt = T0 + 30
    hc.status(eigen, "idle")
    for k in range(2, 6):
        runde(welt, z, T0 + 60 * k)
    assert eigen not in hc.kills(), \
        ("eigene Sitzung zu offener #5 wurde als fertig beendet: Beenden las den Eintrag der "
         "fremden, geschlossenen anderes-repo#5")
    assert hc.gestartet() == [f"{REPO}#5"], "eigene #5 darf nicht ein zweites Mal starten"


def test_ac1_gruende_lesen_den_eintrag_der_eigenen_nummer(welt):
    """Ruht die eigene Sitzung zu offener #5 lange, nennt der Grund #5 als noch offen."""
    dh, hc, liste, _gh, _dienst, _home = welt
    _ac1_welt(welt)
    z = {}
    runde(welt, z, T0)
    eigen = hc.run_ids[0]
    hc.jetzt = T0 + 30
    hc.status(eigen, "idle")
    runde(welt, z, T0 + 60)
    runde(welt, z, T0 + 60 + 16 * 60)
    gruende = z.get("gruende") or []
    assert any("#5 ruht seit 15 Minuten" in g for g in gruende), \
        f"Gruende lesen nicht den Eintrag der eigenen offenen #5: {gruende}"


def test_ac1_start_befehl_und_bereit_nutzen_eigene_nummer(welt):
    dh, hc, liste, _gh, _dienst, _home = welt
    _ac1_welt(welt)
    runde(welt, {}, T0)
    assert len(hc.runs()) == 1
    lab = hc.terminals[hc.run_ids[0]]["labels"]
    assert lab.get(L_TICKET) == f"{REPO}#5" and lab.get("openspec.ticket") == "5"


# --- AC-2: Unbekannt ist nicht frei (#1164) ----------------------------------------------

def _gh_ersatz(m, subs, pulls_fehler=False, extern="fehler"):
    """Ersatz fuer die gh-Stellen von `dirigent._soll`; `extern`: Ausgang von `gh api` je
    Voraussetzung ausserhalb des Epics ("fehler", "ausnahme", "offen")."""
    m.setattr(shutil, "which", lambda *_a, **_k: "gh")
    m.setattr(ns_mod, "_fetch_session",
              lambda *_a, **_k: {"epic": EPIC, "busy": [], "sub_issues": [dict(s) for s in subs]})

    def gh_json(_gh, path, _root, _deadline):
        if pulls_fehler:
            raise RuntimeError("gh api Exit 1")
        return []

    m.setattr(ns_mod, "_gh_json", gh_json)

    def run(args, *_a, **_k):
        if extern == "ausnahme":
            raise subprocess.TimeoutExpired(args, 1)
        if extern == "offen":
            return subprocess.CompletedProcess(args, 0, '{"state": "open"}', "")
        return subprocess.CompletedProcess(args, 1, "", "HTTP 502: Bad Gateway")

    m.setattr(subprocess, "run", run)


def _sub(n, body="", state="open"):
    return {"number": n, "state": state, "title": f"Aufgabe {n}", "body": body, "labels": []}


SUBS_EXTERN = [_sub(5, "wartet auf #77"), _sub(6)]


@pytest.mark.parametrize("extern", ["fehler", "ausnahme"])
def test_ac2_neuer_dirigent_wertet_unlesbare_voraussetzung_als_offen(umgebung, monkeypatch,
                                                                    extern):
    with monkeypatch.context() as m:
        _gh_ersatz(m, SUBS_EXTERN, extern=extern)
        soll = ECHT_AUFGABEN(REPO, EPIC)
    assert soll is not None, "Aufgabenliste selbst war lesbar"
    bereit = dirigent._bereit(soll, set())
    assert 5 not in bereit, \
        ("#5 wartet auf #77 ausserhalb des Epics, die Abfrage scheiterte: unbekannt ist nicht "
         f"frei, der neue Dirigent darf #5 nicht als bereit sehen (bereit={bereit})")
    assert 6 in bereit


def test_ac2_runde_startet_aufgabe_mit_unlesbarer_voraussetzung_nicht(welt, monkeypatch):
    dh, hc, liste, _gh, _dienst, _home = welt

    def aufgaben(repo, epic):
        with monkeypatch.context() as m:
            _gh_ersatz(m, [_sub(5, "wartet auf #77")])
            return ECHT_AUFGABEN(repo, epic)

    monkeypatch.setattr(dh, "_aufgaben", aufgaben)
    z = {}
    runde(welt, z, T0)
    runde(welt, z, T0 + 60)
    assert 5 not in umsetz_n(hc), \
        "#5 mit nicht lesbarer Voraussetzung ausserhalb des Epics wurde gestartet"


def test_ac2_scheitert_die_pr_abfrage_startet_die_runde_nichts(welt, monkeypatch):
    dh, hc, liste, _gh, _dienst, _home = welt

    def aufgaben(repo, epic):
        with monkeypatch.context() as m:
            _gh_ersatz(m, [_sub(6)], pulls_fehler=True)
            return ECHT_AUFGABEN(repo, epic)

    monkeypatch.setattr(dh, "_aufgaben", aufgaben)
    meldungen = runde(welt, {}, T0)
    assert hc.runs() == [], meldungen
    assert any("nicht lesbar" in x for x in meldungen), meldungen


def test_ac2_alter_dirigent_behaelt_sein_verhalten(umgebung, monkeypatch):
    """#938: im alten Dirigenten blockiert eine gescheiterte Abfrage nicht."""
    _dh, _hc, _liste, _dienst, home = umgebung
    with monkeypatch.context() as m:
        _gh_ersatz(m, SUBS_EXTERN, extern="fehler")
        soll = dirigent._soll(home / "Developer" / REPO, EPIC)
    eintrag = next(s for s in soll if s["n"] == 5)
    assert not eintrag.get("vorgaenger_extern_offen")
    assert 5 in dirigent._bereit(soll, set())


def test_ac2_lesbare_offene_voraussetzung_blockiert_wie_bisher(umgebung, monkeypatch):
    with monkeypatch.context() as m:
        _gh_ersatz(m, SUBS_EXTERN, extern="offen")
        soll = ECHT_AUFGABEN(REPO, EPIC)
    assert 5 not in dirigent._bereit(soll, set())


# --- AC-3: Voraussetzungen lesen (#1166) -------------------------------------------------

def _refs(text):
    fn = getattr(dirigent, "vorgaenger_refs", None)
    if fn is None:
        pytest.fail("dirigent.vorgaenger_refs fehlt (AC-3, #1166)")
    return sorted(int(v) for _r, v in fn(text))


@pytest.mark.parametrize("text, soll", [
    ("Voraussetzung: #12", [12]),
    ("Voraussetzung: **#12**", [12]),
    ("**Voraussetzung:** #12", [12]),
    ("Voraussetzung: [#12](https://example.invalid/o/r/pull/7#55)", [12]),
    ("Voraussetzung: Issue #12", [12]),
    ("Voraussetzungen: #12, #13", [12, 13]),
    ("Voraussetzungen: #12 + #13", [12, 13]),
    ("Voraussetzungen: #12 und #13", [12, 13]),
    ("Voraussetzungen: #12 sowie #13", [12, 13]),
    ("Voraussetzungen: #12 & #13", [12, 13]),
    ("Voraussetzungen: #12, #13 und #14 sowie #15 & #16 + #17", [12, 13, 14, 15, 16, 17]),
    ("Voraussetzungen: #69 (Modell `foo()`) + #70", [69, 70]),
    ("Voraussetzung: #12 (ersetzt #40)", [12]),
    ("wartet auf #8", [8]),
    ("blocked by #9", [9]),
])
def test_ac3_aufgefuehrte_nummern_zaehlen(text, soll):
    assert _refs(text) == soll, f"Verweise aus {text!r}"


@pytest.mark.parametrize("text", [
    "Keine Voraussetzung: #12",
    "**Keine Voraussetzung:** #12",
    "**Keine** Voraussetzung: #12",
    "Keine offene Voraussetzung: #12",
    "Keine weiteren Voraussetzungen: #12, #13",
])
def test_ac3_keine_voraussetzung_zaehlt_nicht(text):
    assert _refs(text) == [], f"{text!r} nennt keine Voraussetzung"


def test_ac3_soll_nutzt_die_voraussetzung_zeile(umgebung, monkeypatch):
    """Die Erkennung gilt auch fuer `dirigent._soll` (alter und neuer Dirigent)."""
    _dh, _hc, _liste, _dienst, home = umgebung
    subs = [_sub(11), _sub(12, "Voraussetzung: #11")]
    with monkeypatch.context() as m:
        _gh_ersatz(m, subs)
        soll = dirigent._soll(home / "Developer" / REPO, EPIC)
    eintrag = next(s for s in soll if s["n"] == 12)
    assert eintrag["vorgaenger"] == [11], \
        f"'Voraussetzung: #11' muss als Vorgaenger im Epic zaehlen: {eintrag['vorgaenger']}"
    assert dirigent._bereit(soll, set()) == [11]


# --- AC-4: Arbeitsordner (#1111) ---------------------------------------------------------

LOKAL_ORDNER = "~/Beispiel/kassenbuch-lokal"
IMAC_ORDNER_X = "~/Beispiel/kassenbuch-imac"


def _im_ordner(cwd, soll) -> bool:
    return cwd in (soll, os.path.expanduser(soll))


def _lokal_mit_ordner(u_, ordner):
    Path(os.path.expanduser(LOKAL_ORDNER)).mkdir(parents=True, exist_ok=True)
    u_.cfg(eigen={"plaetze": 1, "ordner": ordner}, imac={"plaetze": 0},
           server={"plaetze": 0}, eigen_zuerst=True)


def test_ac4_lokale_aufgabensitzung_startet_im_eingestellten_ordner(u):
    _lokal_mit_ordner(u, {REPO: LOKAL_ORDNER})
    u.liste.eintraege = [aufgabe(11)]
    runde53(u, {}, T0)
    assert u.hc.starts() == [(None, 11)], "lokaler Start erwartet"
    ok = _im_ordner(u.hc.terminals[u.hc.run_ids[0]]["cwd"], LOKAL_ORDNER)
    assert ok, ("lokale Aufgabensitzung startet nicht im Ordner aus rechner.json (`ordner`), "
                "sondern ersatzweise im Repo-Ordner")


def test_ac4_lokale_pruefsitzung_startet_im_eingestellten_ordner(u):
    _lokal_mit_ordner(u, {REPO: LOKAL_ORDNER})
    u.liste.eintraege = [aufgabe(11), aufgabe(13)]
    u.gh.schliessen(11)
    runde53(u, {}, T0)
    assert [p for p in u.hc.pruef_starts()] == [(None, f"{REPO}#11")]
    pruef = next(a for a in u.hc.run_ids if L_PRUEF in u.hc.terminals[a]["labels"])
    ok = _im_ordner(u.hc.terminals[pruef]["cwd"], LOKAL_ORDNER)
    assert ok, ("Pruefsitzung startet nicht im Ordner aus rechner.json (`ordner`), sondern "
                "ersatzweise im Repo-Ordner")


def test_ac4_entfernte_aufgabensitzung_startet_im_eingestellten_ordner(u):
    u.cfg(imac={"ordner": {REPO: IMAC_ORDNER_X}}, server={"plaetze": 0})
    u.liste.eintraege = [aufgabe(11)]
    runde53(u, {}, T0)
    assert u.hc.starts() == [("imac", 11)]
    ok = _im_ordner(u.hc.terminals[u.hc.run_ids[0]]["cwd"], IMAC_ORDNER_X)
    assert ok, "entfernte Sitzung startet nicht im Ordner aus rechner.json"


def test_ac4_ordner_ohne_dieses_repo_lokal_kein_start(u):
    _lokal_mit_ordner(u, {"anderes": "~/Beispiel/anderes"})
    u.liste.eintraege = [aufgabe(11), aufgabe(13)]
    u.gh.schliessen(11)
    runde53(u, {}, T0)
    assert u.hc.starts() == [], "Rechner hat `ordner`, aber keinen fuer das Repo: kein Start"
    assert u.hc.pruef_starts() == [], "auch keine Pruefsitzung"


def test_ac4_ordner_ohne_dieses_repo_entfernt_kein_start(u):
    u.cfg(imac={"ordner": {"anderes": "~/Beispiel/anderes"}}, server={"plaetze": 0})
    u.liste.eintraege = [aufgabe(11)]
    runde53(u, {}, T0)
    assert u.hc.starts() == []


def test_ac4_ohne_ordner_einstellung_gilt_der_standardordner(u):
    u.cfg(eigen={"plaetze": 1}, imac={"plaetze": 0}, server={"plaetze": 0}, eigen_zuerst=True)
    u.liste.eintraege = [aufgabe(11)]
    runde53(u, {}, T0)
    assert u.hc.starts() == [(None, 11)]
    ok = u.hc.terminals[u.hc.run_ids[0]]["cwd"] == str(u.home / "Developer" / REPO)
    assert ok, "ohne `ordner`-Einstellung startet die Sitzung im Standardordner des Repos"


def test_ac4_hc_run_nur_an_zwei_stellen():
    """Der neue Dirigent startet nur Aufgaben-, Abnahme- und Epic-Pruefsitzungen (#1188)."""
    fund = {}
    for datei in sorted(HOOKS.glob("dirigent_herdr*.py")):
        n = len(re.findall(r"_hc\(\s*\[\s*[\"']run[\"']", datei.read_text(encoding="utf-8")))
        if n:
            fund[datei.name] = n
    assert fund == {"dirigent_herdr.py": 1, "dirigent_herdr_abnahme.py": 1,
                    "dirigent_herdr_epic.py": 1}, fund


# --- AC-5: voller Befehlsname (#1110) ----------------------------------------------------

_SLASH_RE = re.compile(r"(?:(?<=\s)|^)/[\w:.-]+")
_KURZ_RE = re.compile(r"(?<![\w:])/\d{2}-[\w-]+")


def _slash_kurz(text):
    return [t for t in _SLASH_RE.findall(str(text)) if not t.startswith("/agent-os-openspec:")]


def test_ac5_startauftrag_mit_vollem_befehlsnamen():
    auftrag = DH.start_befehl(REPO, EPIC, 5, None)[-1]
    assert auftrag.startswith("/agent-os-openspec:00-intake #5"), \
        f"Startauftrag muss mit /agent-os-openspec:00-intake #5 beginnen: {auftrag[:60]!r}"
    assert _slash_kurz(auftrag) == [] and _KURZ_RE.findall(auftrag) == []


def test_ac5_gestartete_sitzung_bekommt_vollen_befehlsnamen(welt):
    dh, hc, liste, _gh, _dienst, _home = welt
    runde(welt, {}, T0)
    argv = hc.terminals[hc.run_ids[0]]["argv"]
    assert argv[-1].startswith("/agent-os-openspec:klaeren #11"), argv[-1][:60]  # #1159


def test_ac5_andere_gesendete_texte_ohne_kurzform():
    dha = importlib.import_module("dirigent_herdr_abnahme")
    texte = {"Pruefauftrag": dha.auftrag(REPO, 5), "Fortsetzen": dl.FORTSETZEN}
    for name, text in texte.items():
        assert _KURZ_RE.findall(text) == [], f"{name} enthaelt eine Kurzform"
        assert _slash_kurz(text) == [], f"{name} enthaelt einen Slash-Befehl ohne Vorsilbe"


def test_ac5_quelltext_des_neuen_dirigenten_ohne_kurzform():
    fund = []
    for datei in sorted(HOOKS.glob("dirigent_herdr*.py")):
        for nr, zeile in enumerate(datei.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"[\"'][^\"']*(?<![\w:])/\d{2}-[\w-]+", zeile):
                fund.append(f"{datei.name}:{nr}")
    assert fund == [], f"Kurzform eines Slash-Befehls im gesendeten Text: {fund}"


# --- AC-6: von Hand zugeordnet (#1088) ---------------------------------------------------

@pytest.mark.parametrize("labels", [{"openspec.ticket": "5"}, {L_TICKET: f"{REPO}#5"}])
def test_ac6_hand_terminal_belegt_und_wird_nie_beendet(welt, labels):
    dh, hc, liste, gh, _dienst, home = welt
    liste.eintraege = [aufgabe(5), aufgabe(6)]
    hand = hc.neu(cwd=str(home / "Developer" / REPO), labels=dict(labels), status="working")
    z = {}
    for k in range(4):
        runde(welt, z, T0 + 60 * k)
    assert 5 not in umsetz_n(hc), "von Hand belegte #5 wurde gestartet"
    hc.jetzt = T0 + 240
    hc.status(hand, "idle", seit=0)
    gh.schliessen(5, zeit=T0 + 240)
    for k in range(5, 12):
        runde(welt, z, T0 + 60 * k)
    assert hand not in hc.kills(), "von Hand gestartetes Terminal wurde beendet"
    assert hc.live(hand)
    assert 5 not in umsetz_n(hc)


# --- AC-7: wartende Sitzung (#1146) ------------------------------------------------------

@pytest.mark.parametrize("state", ["idle", "blocked"])
def test_ac7_wartende_eigene_sitzung_bleibt_und_startet_nicht_doppelt(welt, state):
    dh, hc, liste, _gh, _dienst, _home = welt
    liste.eintraege = [aufgabe(5)]
    z = {}
    runde(welt, z, T0)
    eigen = hc.run_ids[0]
    hc.jetzt = T0 + 20
    hc.status(eigen, state)
    for k in range(1, 12):
        runde(welt, z, T0 + 60 * k)  # weit ueber Startfrist + Ruhezeit
    assert eigen not in hc.kills(), f"wartende Sitzung ({state}) wurde beendet"
    assert hc.gestartet() == [f"{REPO}#5"], "kein zweiter Start"
    assert z.get("starts", {}).get(5) == 1, "zaehlt nicht als Fehlstart"
    assert 5 not in (z.get("aufgegeben") or set())


def test_ac7_offene_voraussetzung_im_epic_startet_nicht(welt):
    dh, hc, liste, _gh, _dienst, _home = welt
    liste.eintraege = [aufgabe(4, pr_offen=True), aufgabe(5, vorgaenger=[4])]
    z = {}
    for k in range(3):
        runde(welt, z, T0 + 60 * k)
    assert 5 not in umsetz_n(hc)


# --- Gegenpruefung (F001-F003) -----------------------------------------------------------

@pytest.mark.parametrize("text", [
    "Es gibt keine Einwände.\n\nVoraussetzung: #12",
    "## Keine Frage\nVoraussetzung: #12",
    "Das ist keine gute Voraussetzung: #12",
])
def test_f001_keine_greift_nur_direkt_davor_in_derselben_zeile(text):
    assert _refs(text) == [12], f"Verweise aus {text!r}"


def test_f002_limit_liest_nicht_den_fremden_eintrag(monkeypatch):
    """Eigene #5 geschlossen, fremde anderes-repo#5 offen: kein Limit, kein Fortsetzen."""
    dhl = importlib.import_module("dirigent_herdr_limit")
    monkeypatch.setenv("OPENSPEC_DIRIGENT_RECHNER", "Testrechner")
    monkeypatch.setattr(dhl.dl, "auswerten", lambda _t, j: (j + 3600, "Limit-Zeile"))
    gesendet = []

    class Dh:
        @staticmethod
        def _hc(argv):
            gesendet.append(argv)
            return (0, "", "")

    info = {"address": "t1", "status": {"state": "idle"}, "screen": "x", "labels": {}}
    soll = [{"n": 5, "status": "closed", "labels": [], "vorgaenger": []}, fremd_teil(5, "open")]
    zustand, out = {}, []
    dhl.beobachten(Dh, [(info, 5)], soll, {"Testrechner": {"plaetze": 1}}, zustand, T0, out)
    assert zustand["limit"] == {} and gesendet == [], (zustand, gesendet, out)


def test_f003_abnahme_schritt_ueberspringt_fremde_eintraege(monkeypatch):
    dha = importlib.import_module("dirigent_herdr_abnahme")
    lage = {11: {"stand": "po", "wert": True, "start": None, "komm": []}}
    monkeypatch.setattr(dha, "anhaengen", lambda *_a: lage)
    monkeypatch.setattr(dha, "_sitzungen", lambda *_a: set())
    kommentare = []
    monkeypatch.setattr(dha, "kommentieren", lambda r, n, t: kommentare.append((n, t)) or True)
    soll = [{"n": 11, "status": "closed", "abnahme": "po", "labels": [], "vorgaenger": []},
            dict(fremd_teil(11, "closed"), abnahme="pruefen")]
    zustand = {"abnahme_fest": {}}
    ergebnis = dha.schritt(None, REPO, EPIC, soll, [], set(), lambda: True, zustand, T0, [])
    assert kommentare == [(11, "Abnahme: PO entscheidet")], kommentare
    assert ergebnis is False, "fremder Eintrag startet keine Pruefsitzung"
