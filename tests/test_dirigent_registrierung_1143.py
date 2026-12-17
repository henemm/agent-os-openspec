"""#1143: Dirigent gibt Registrierungen ohne lebende Sitzung frei.

Spec: docs/specs/fast/dirigent-verwaiste-registrierung-1143.md (AC-1 bis AC-8, plus
"der Probelauf schreibt die Uhr-Datei nicht").

Alle Tests laufen ueber den echten Dienstlauf `dirigent_dienst.run()` mit der Test-Welt aus
#966 (Test-gh, Test-herdr, erfundene Rechner und Issues). Ein offenes Kettenglied (#980)
hat eine aktive, eigene Registrierung, aber keine Sitzung. Nach 30 Minuten ohne Sitzung
entsteht der Vermerk aus #966, der naechste Lauf gibt frei und startet; ist die Freigabe
nicht sicher, meldet der Dienst die Aufgabe als Stoerung `registrierung_unsicher`
(Fragesitzung mit dem Label `Frage #980`).

Alles mit erfundenen Daten; kein echtes herdr, kein echtes gh.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_registrierung_966 import (  # noqa: E402
    CLAIM_ID, MASCHINEN, MIN, REPO, Welt, _ohne_kennung, _sitzung)
from test_dirigent_dienst_895 import JETZT  # noqa: E402

N = 980
T0 = JETZT
MOBIL = "MacBook Pro"
MIT_MOBIL = MASCHINEN + f"8fc8a2\t{MOBIL}\tmbp\tdefault\tenabled\n"
FRAGE = f"Frage #{N}"
FRAGE_PANE = f"pnew-{FRAGE}"


def _verwaist(w: Welt, reach="herdr", place="Mac"):
    """#980 offen in einer Kette, aktive Registrierung, keine Sitzung."""
    w.issue(N)
    w.claim(N, CLAIM_ID, reach=reach, place=place)
    w.kette(N)


def _patches(w: Welt) -> list:
    return [a for a in w.gh_aufrufe() if "PATCH" in a["args"]]


def _uhr(w: Welt) -> dict:
    import dirigent_registrierung
    pfad = w.ordner / dirigent_registrierung.UHR_DATEI
    return json.loads(pfad.read_text()) if pfad.exists() else {}


def _stoerungen(w: Welt) -> list:
    pfad = w.ordner / "stoerungen.json"
    daten = json.loads(pfad.read_text()) if pfad.exists() else {}
    return [k for k in daten if f"registrierung_unsicher|{N}" in k]


def _bleibt_und_gemeldet(w: Welt):
    assert w.status(N, CLAIM_ID) == "aktiv"
    assert not _patches(w), "nichts freigegeben"
    assert w.starts(f"#{N}") == [], "die Aufgabe gilt weiter als belegt"
    assert len(w.starts(FRAGE)) == 1, "die Aufgabe wird gemeldet (eine Klaerungssitzung)"
    assert _stoerungen(w), "Stoerung registrierung_unsicher abgelegt"


# --- AC-1: nach Ablauf der Frist freigegeben, genau einmal gestartet ----------------------

def test_ac1_nach_frist_freigegeben_und_einmal_gestartet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN, T0 + 30 * MIN, T0 + 31 * MIN):
        w.lauf(t)
    assert w.status(N, CLAIM_ID) == "freigegeben"
    assert len(w.starts(f"#{N}")) == 1
    w.lauf(T0 + 32 * MIN)
    w.lauf(T0 + 33 * MIN)
    assert len(w.starts(f"#{N}")) == 1, "genau einmal gestartet"
    assert w.starts(FRAGE) == [], "keine Meldung bei sicherer Freigabe"
    zeilen = [z for z in w.protokoll()
              if str((z.get("aktion") or {}).get("art", "")).startswith("registrierung")]
    assert zeilen, "Freigabe im Dienstprotokoll"


# --- AC-2: vor Ablauf nichts; Sitzung dazwischen -> Frist von vorn ------------------------

def test_ac2_vor_ablauf_nichts(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN, T0 + 29 * MIN, T0 + 29 * MIN + 30):
        w.lauf(t)
    assert w.status(N, CLAIM_ID) == "aktiv"
    assert not _patches(w)
    assert w.starts(f"#{N}") == [] and w.starts(FRAGE) == []
    assert not (w.ordner / "registrierung.json").exists() or \
        f"{REPO}#{N}" not in json.loads((w.ordner / "registrierung.json").read_text()), \
        "noch kein Vermerk"


def test_ac2_sitzung_dazwischen_frist_von_vorn(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    w.lauf(T0)
    w.agents("iMac", [_sitzung(N, "p1")])
    w.lauf(T0 + 20 * MIN)
    w.agents("iMac", [])
    w.lauf(T0 + 21 * MIN)
    w.lauf(T0 + 30 * MIN)
    w.lauf(T0 + 40 * MIN)  # 40 min seit dem ersten Lauf, aber nur 19 min ohne Sitzung
    w.lauf(T0 + 50 * MIN)
    w.lauf(T0 + 50 * MIN + 30)
    assert w.status(N, CLAIM_ID) == "aktiv", "Frist beginnt mit dem Verschwinden neu"
    assert not _patches(w)
    w.lauf(T0 + 51 * MIN)
    w.lauf(T0 + 52 * MIN)
    assert w.status(N, CLAIM_ID) == "freigegeben"
    assert len(w.starts(f"#{N}")) == 1


# --- AC-3: lebende Sitzung (mit/ohne Kennung) oder frischer Start -> nichts --------------

@pytest.mark.parametrize("fall", ["mit_kennung", "ohne_kennung"])
def test_ac3_lebende_sitzung_nichts_freigegeben(tmp_path, monkeypatch, fall):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    if fall == "mit_kennung":
        w.agents("iMac", [_sitzung(N, "p1")])
    else:
        w.agents("Server", [_ohne_kennung(N, "p2")])
    for m in (0, 10, 20, 30, 31, 40, 50, 60, 61, 62):  # Takt ohne Luecke (F008)
        w.lauf(T0 + m * MIN)
    assert w.status(N, CLAIM_ID) == "aktiv"
    assert not _patches(w)
    assert w.starts(FRAGE) == [], "keine Meldung, die Sitzung lebt"


def test_ac3_frischer_start_nichts_freigegeben(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN):
        w.lauf(t)
    w.zustand_start(N, "iMac", T0 + 29 * MIN)
    w.lauf(T0 + 30 * MIN)
    w.lauf(T0 + 31 * MIN)
    assert w.status(N, CLAIM_ID) == "aktiv"
    assert not _patches(w)
    assert w.starts(FRAGE) == []


# --- AC-4: gemerkter Rechner (auch mobil) nicht erreichbar -> bleibt, gemeldet ------------

def test_ac4_gemerkter_mobiler_rechner_weg_gemeldet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_MASCHINEN", MIT_MOBIL)
    _verwaist(w)
    w.agents(MOBIL, [_sitzung(N, "pm1")])
    w.lauf(T0)
    assert _uhr(w).get(f"{REPO}#{N}", {}).get("rechner") == MOBIL, "Rechner gemerkt"
    monkeypatch.setenv("FAKE_WEG", MOBIL)  # Laptop zugeklappt: Sitzung unsichtbar
    for t in (T0 + MIN, T0 + 11 * MIN, T0 + 21 * MIN, T0 + 31 * MIN, T0 + 32 * MIN,
              T0 + 33 * MIN):
        w.lauf(t)
    _bleibt_und_gemeldet(w)


# --- AC-5: ohne gemerkten Rechner nur, wenn alle bekannten Rechner antworten --------------

def test_ac5_ohne_gemerkten_rechner_mobil_weg_gemeldet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_MASCHINEN", MIT_MOBIL)
    monkeypatch.setenv("FAKE_WEG", MOBIL)
    _verwaist(w)
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN, T0 + 30 * MIN, T0 + 31 * MIN, T0 + 32 * MIN):
        w.lauf(t)
    _bleibt_und_gemeldet(w)


def test_ac5_ohne_gemerkten_rechner_alle_antworten_freigegeben(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_MASCHINEN", MIT_MOBIL)
    _verwaist(w)
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN, T0 + 30 * MIN, T0 + 31 * MIN):
        w.lauf(t)
    assert w.status(N, CLAIM_ID) == "freigegeben"
    assert len(w.starts(f"#{N}")) == 1


def test_ac5_rechnerliste_unlesbar_gemeldet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    w.lauf(T0)
    monkeypatch.setenv("FAKE_MASCHINEN", "kein lesbares Format\n")
    for t in (T0 + 10 * MIN, T0 + 20 * MIN, T0 + 30 * MIN, T0 + 31 * MIN, T0 + 32 * MIN):
        w.lauf(t)
    _bleibt_und_gemeldet(w)


# --- AC-6: Cloud unberuehrt; Terminal und Herdr-App gemeldet, nicht freigegeben -----------

def test_ac6_cloud_unberuehrt(tmp_path, monkeypatch):
    import issue_claim
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w, reach=issue_claim.CLOUD_REACH, place="Cloud")
    vorher = w.body(N, CLAIM_ID)
    for t in (T0, T0 + 30 * MIN, T0 + 31 * MIN, T0 + 32 * MIN):
        w.lauf(t)
    assert w.body(N, CLAIM_ID) == vorher
    assert not _patches(w)
    assert w.starts(f"#{N}") == [] and w.starts(FRAGE) == []
    assert f"{REPO}#{N}" not in _uhr(w), "keine Uhr fuer Cloud-Registrierungen"


@pytest.mark.parametrize("reach", ["Terminal", "Herdr-App Beispielterminal"])
def test_ac6_terminal_und_herdr_app_gemeldet(tmp_path, monkeypatch, reach):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w, reach=reach)
    vorher = w.body(N, CLAIM_ID)
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN, T0 + 30 * MIN, T0 + 31 * MIN, T0 + 32 * MIN):
        w.lauf(t)
    assert w.body(N, CLAIM_ID) == vorher
    _bleibt_und_gemeldet(w)


# --- AC-7: eine Meldung je Lage; sie entfaellt mit Sitzung oder freier Registrierung -----

@pytest.mark.parametrize("ende", ["sitzung_sichtbar", "registrierung_frei"])
def test_ac7_eine_meldung_und_sie_entfaellt(tmp_path, monkeypatch, ende):
    import issue_claim
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w, reach="Terminal")
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN, T0 + 30 * MIN, T0 + 31 * MIN, T0 + 32 * MIN,
              T0 + 40 * MIN):
        w.lauf(t)
    assert len(w.starts(FRAGE)) == 1, "dieselbe Lage: nur eine Meldung"
    assert _stoerungen(w)
    if ende == "sitzung_sichtbar":
        w.agents("iMac", [_sitzung(N, "p1")])
    else:  # die Sitzung hat ihre Registrierung selbst freigegeben
        welt = w._gh_lesen()
        for c in welt["issues"][str(N)]["comments"]:
            if c["id"] == CLAIM_ID:
                felder = issue_claim.parse_comment(c["body"])
                c["body"] = issue_claim.build_comment(dict(felder, status="freigegeben"))
        w._gh_schreiben(welt)
    monkeypatch.setenv("FAKE_GONE", FRAGE_PANE)  # Klaerungssitzung inzwischen beendet
    w.lauf(T0 + 41 * MIN)
    assert _stoerungen(w) == [], "die Meldung entfaellt"
    w.lauf(T0 + 42 * MIN)
    assert len(w.starts(FRAGE)) == 1, "keine neue Meldung"


# --- AC-8: irgendein fester Rechner antwortet nicht -> nichts, gemeldet --------------------

def test_ac8_anderer_fester_rechner_weg_gemeldet(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    w.agents("Server", [_sitzung(N, "ps1")])
    w.lauf(T0)
    assert _uhr(w).get(f"{REPO}#{N}", {}).get("rechner") == "Server", "Rechner gemerkt"
    w.agents("Server", [])
    monkeypatch.setenv("FAKE_WEG", "iMac")
    for t in (T0 + MIN, T0 + 11 * MIN, T0 + 21 * MIN, T0 + 31 * MIN, T0 + 32 * MIN,
              T0 + 33 * MIN):
        w.lauf(t)
    _bleibt_und_gemeldet(w)


# --- Uhr ueberlebt den Neustart; der Probelauf schreibt sie nicht --------------------------

def test_uhr_in_datei_des_dienstes(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    w.lauf(T0)
    eintrag = _uhr(w).get(f"{REPO}#{N}")
    assert eintrag and float(eintrag["seit"]) == T0, "Uhr in der Datei des Dienstes"


def test_probelauf_schreibt_uhr_nicht(tmp_path, monkeypatch, capsys):
    import dirigent_probe
    import dirigent_registrierung
    w = Welt(tmp_path, monkeypatch)
    w.issue(970, state="closed")
    w.issue(N)
    w.claim(N, CLAIM_ID)
    assert dirigent_probe.probe([REPO, f"#{N}"]) == 0
    capsys.readouterr()
    assert not (w.ordner / dirigent_registrierung.UHR_DATEI).exists()


# --- Adversary-Befunde F001-F006 -------------------------------------------------------------

def _vermerke(w: Welt) -> dict:
    pfad = w.ordner / "registrierung.json"
    return json.loads(pfad.read_text()) if pfad.exists() else {}


def test_f001_gemerkter_laptop_beim_freigeben_weg_nichts_freigegeben(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_MASCHINEN", MIT_MOBIL)
    _verwaist(w)
    w.agents(MOBIL, [_sitzung(N, "pm1")])
    w.lauf(T0)
    w.agents(MOBIL, [])
    for t in (T0 + MIN, T0 + 11 * MIN, T0 + 21 * MIN):
        w.lauf(t)
    w.lauf(T0 + 31 * MIN)  # sicher: Vermerk
    assert f"{REPO}#{N}" in _vermerke(w)
    monkeypatch.setenv("FAKE_WEG", MOBIL)  # vor dem Freigeben zugeklappt
    w.lauf(T0 + 33 * MIN)
    w.lauf(T0 + 34 * MIN)
    _bleibt_und_gemeldet(w)
    assert f"{REPO}#{N}" not in _vermerke(w), "Vermerk bei unsicherer Lage geloescht"


def test_f001_sitzung_zurueck_dann_laptop_zu_nichts_freigegeben(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_MASCHINEN", MIT_MOBIL)
    _verwaist(w)
    w.agents(MOBIL, [_sitzung(N, "pm1")])
    w.lauf(T0)
    w.agents(MOBIL, [])
    for t in (T0 + MIN, T0 + 11 * MIN, T0 + 21 * MIN, T0 + 31 * MIN):
        w.lauf(t)
    assert f"{REPO}#{N}" in _vermerke(w)
    w.agents(MOBIL, [_sitzung(N, "pm1")])  # Sitzung wieder da
    w.lauf(T0 + 32 * MIN)
    assert f"{REPO}#{N}" not in _vermerke(w), "Vermerk mit lebender Sitzung geloescht"
    monkeypatch.setenv("FAKE_WEG", MOBIL)
    w.lauf(T0 + 180 * MIN)
    w.lauf(T0 + 181 * MIN)
    assert w.status(N, CLAIM_ID) == "aktiv"
    assert not _patches(w)


def test_f002_wiederauftauchen_neue_frist(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN):
        w.lauf(t)
    w.lauf(T0 + 30 * MIN)  # Vermerk
    assert f"{REPO}#{N}" in _vermerke(w)
    w.agents("iMac", [_sitzung(N, "p1")])
    w.lauf(T0 + 31 * MIN)
    w.lauf(T0 + 300 * MIN)
    w.agents("iMac", [])
    w.lauf(T0 + 301 * MIN)
    w.lauf(T0 + 302 * MIN)
    assert w.status(N, CLAIM_ID) == "aktiv", "nach dem Verschwinden neue 30 Minuten"
    assert not _patches(w)
    for t in (311, 321, 331, 332):
        w.lauf(T0 + t * MIN)
    assert w.status(N, CLAIM_ID) == "freigegeben"


def test_f002_966_vermerk_bleibt(tmp_path, monkeypatch):
    import dirigent_registrierung
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    w.agents("iMac", [_sitzung(N, "p1")])
    w.lauf(T0)
    dirigent_registrierung.vormerken(REPO, N, T0 + MIN)  # Weg aus #966
    w.lauf(T0 + 2 * MIN)
    assert f"{REPO}#{N}" in _vermerke(w), "#966-Vermerk unangetastet"


def test_f003_gh_fehler_behaelt_uhr_und_meldung(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w, reach="Terminal")
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN, T0 + 30 * MIN):
        w.lauf(t)
    assert len(w.starts(FRAGE)) == 1
    w.fehler("issue view")
    w.lauf(T0 + 32 * MIN)
    assert float(_uhr(w)[f"{REPO}#{N}"]["seit"]) == T0, "Uhr bleibt bei gh-Fehler"
    assert _stoerungen(w), "Meldung bleibt bei gh-Fehler"
    assert _uhr(w)[f"{REPO}#{N}"].get("gemeldet"), "Grund der Meldung bleibt"
    # Nach der Stoerung: Der Plan (ausserhalb #1143) startet die Aufgabe, solange er die
    # Registrierung nicht lesen kann; der frische Start beendet die Beobachtung.
    w.fehler()
    w.lauf(T0 + 33 * MIN)
    w.lauf(T0 + 40 * MIN)
    assert len(w.starts(FRAGE)) == 1, "keine zweite Meldung"


def test_f004_nicht_mehr_offen_uhr_weg(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    w.lauf(T0)
    assert f"{REPO}#{N}" in _uhr(w)
    welt = w._gh_lesen()
    welt["issues"][str(N)]["state"] = "closed"
    w._gh_schreiben(welt)
    w.lauf(T0 + 5 * MIN)
    assert f"{REPO}#{N}" not in _uhr(w), "Uhr entfernt, Aufgabe nicht mehr offen"


def test_f005_luecke_frist_neu(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w)
    w.agents("iMac", [_sitzung(N, "p1")])
    w.lauf(T0)
    w.agents("iMac", [])
    w.lauf(T0 + MIN)
    w.lauf(T0 + 8 * 60 * MIN)  # Dienst lief 8 Stunden nicht
    w.lauf(T0 + 8 * 60 * MIN + MIN)
    assert w.status(N, CLAIM_ID) == "aktiv"
    assert f"{REPO}#{N}" not in _vermerke(w)
    eintrag = _uhr(w)[f"{REPO}#{N}"]
    assert float(eintrag["seit"]) == T0 + 8 * 60 * MIN, "Frist beginnt nach der Luecke neu"
    assert eintrag.get("rechner") == "iMac", "Rechner bleibt gemerkt"


def test_f006_gleiche_nummer_in_zwei_repos(tmp_path, monkeypatch):
    import dirigent_registrierung as dr
    import lage_uebersicht as lu
    Welt(tmp_path, monkeypatch)
    ordner = {"repo-a": str(tmp_path / "repo-a"), "repo-b": str(tmp_path / "repo-b")}
    reach = {ordner["repo-a"]: "herdr", ordner["repo-b"]: "Terminal"}
    monkeypatch.setattr(lu, "_gh_issue", lambda n, cwd: {
        "title": "Beispiel", "claim": {"status": "aktiv", "reach": reach[cwd]}})
    import dirigent_dienst
    monkeypatch.setattr(dirigent_dienst, "repo_ordner", lambda r: ordner[r])
    lu._github_info([N], ordner["repo-a"])  # Cache wie nach `_ist` fuer repo-a
    soll = [{"n": N, "repo": "repo-a", "status": "open"},
            {"n": N, "repo": "repo-b", "status": "open"}]
    ist = {"claims": [N], "sitzungen": [], "besetzt": [],
           "erreichbar": {"Server": True, "iMac": True}}
    for t in (T0, T0 + 10 * MIN, T0 + 20 * MIN):
        dr.beobachten(soll, ist, {}, t)
    out = dr.beobachten(soll, ist, {}, T0 + 30 * MIN)
    assert [a.get("repo") for a in out] == ["repo-b"], "repo-b: Terminal, gemeldet"
    assert list(dr._laden(T0 + 30 * MIN)) == [f"repo-a#{N}"], "nur repo-a vorgemerkt"


def test_f007_meldung_bleibt_ueber_luecke_anlauf_zaehlt_weiter(tmp_path, monkeypatch):
    w = Welt(tmp_path, monkeypatch)
    _verwaist(w, reach="Terminal")
    for m in (0, 10, 20, 30):
        w.lauf(T0 + m * MIN)
    assert len(w.starts(FRAGE)) == 1, "gemeldet (Anlauf 1)"
    monkeypatch.setenv("FAKE_GONE", FRAGE_PANE)  # Klaerungssitzung beendet ...
    w.lauf(T0 + 60 * MIN)  # ... und der Dienst lief 30 Minuten nicht
    daten = json.loads((w.ordner / "stoerungen.json").read_text())
    eintrag = next((v for k, v in daten.items() if f"registrierung_unsicher|{N}" in k), None)
    assert eintrag is not None, "Meldung bleibt ueber die Luecke"
    assert eintrag.get("geschlossen"), "erster Anlauf als beendet vermerkt"
    # Die Test-Pane des neuen Anlaufs traegt dieselbe Kennung: erst ohne FAKE_GONE startbar
    monkeypatch.delenv("FAKE_GONE")
    w.lauf(T0 + 61 * MIN)
    daten = json.loads((w.ordner / "stoerungen.json").read_text())
    eintrag = next(v for k, v in daten.items() if f"registrierung_unsicher|{N}" in k)
    assert int(eintrag.get("anlauf") or 1) == 2, "Anlauf-Zaehler beginnt nicht neu"
