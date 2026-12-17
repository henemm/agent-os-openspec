"""#1095: Lagebild, eine Quelle fuer Dienst, Stand und Seitenleiste.

Spec: docs/specs/fast/feat-1095-lagebild-quelle.md (AC-1 bis AC-8, `bereich` aus AC-11).

Vertraege, die diese Tests festlegen:
- `lagebild.json` im Ordner des Dienstes: Kopf `version`, `zeitpunkt`, `rechner` (Liste je
  {name, erreichbar, plaetze, frei}), `ereignisse` (hoechstens 50, je {zeitpunkt, art,
  kennung, aufgabe, vorhaben, von, zu}), `vorhaben` (Liste je {schluessel, art, titel,
  bereich, zeitpunkt, ausfall, zeilen}); Zeile je {kennung, repo, n, titel, zustand, phase,
  modell, rechner, seit, wartet_auf, grund}.
- `dirigent_lagebild.zeilen(soll, ist, frisch)` ist die eine Zuordnung; `dirigent.plan`
  startet nur Zeilen mit Zustand `als_naechstes`.
- `dirigent.py lage [--json]` liest nur die Datei.

Alles ueber Attrappen: kein echtes gh/herdr/ssh, erfundene Repos, Nummern und Titel.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_dienst_895 import DIRIGENT_PY, JETZT, _umgebung  # noqa: E402

REPO = "repo-alpha"
ZUSTAENDE = {"arbeitet", "steht", "wartet_auf_po", "ausgeliefert", "als_naechstes", "wartet",
             "haengt_fest", "fertig"}
ZEILE = {"kennung", "repo", "n", "titel", "zustand", "phase", "modell", "rechner", "seit",
         "wartet_auf", "grund"}


def _statusabfrage(tabelle: dict, texte: "dict | None" = None):
    """{n: "open" | "closed"}; "closed" = nicht geplant (ohne Abnahme erledigt)."""
    def abfrage(repo, n):
        wert = tabelle[int(n)]
        return {"status": wert, "pr_offen": False, "labels": [],
                "grund": "not_planned" if wert == "closed" else None,
                "titel": f"Aufgabe {n}", "text": (texte or {}).get(int(n), "")}
    return abfrage


def _welt(tmp_path, monkeypatch, tabelle, ist=None, texte=None):
    """Dienst mit echtem Plan; Abnahme-, Epic- und Abschluss-Lauf ohne Wirkung; Starts
    werden nur aufgezeichnet."""
    import dirigent_abnahme
    import dirigent_abschluss
    import dirigent_epic
    import herdr_bridge
    dd, ordner, _log = _umgebung(tmp_path, monkeypatch)
    monkeypatch.setattr(dd, "issue_status", _statusabfrage(tabelle, texte))
    lage = {"ist": dict(ist or {})}

    def ist_sammeln(auftrag, soll, jetzt):
        return {"sitzungen": [], "claims": [], "erreichbar": {}, "besetzt": [],
                **json.loads(json.dumps(lage["ist"]))}
    monkeypatch.setattr(dd, "ist_sammeln", ist_sammeln)
    starts = []

    def starten(prompt, cwd, label, machine, **k):
        starts.append((label, machine))
        return True, "ok"
    monkeypatch.setattr(herdr_bridge, "start_session_remote", starten)
    monkeypatch.setattr(dirigent_abnahme, "lauf", lambda *a, **k: (True, [], set()))
    monkeypatch.setattr(dirigent_epic, "lauf", lambda *a, **k: (True, []))
    monkeypatch.setattr(dirigent_abschluss, "lauf", lambda *a, **k: (True, []))
    return dd, ordner, lage, starts


def _lagebild(ordner: Path) -> dict:
    pfad = ordner / "lagebild.json"
    assert pfad.is_file(), "lagebild.json fehlt"
    daten = json.loads(pfad.read_text())
    assert isinstance(daten, dict)
    return daten


def _vorhaben(ordner: Path, schluessel: str) -> dict:
    treffer = [v for v in _lagebild(ordner)["vorhaben"] if v["schluessel"] == schluessel]
    assert len(treffer) == 1, treffer
    return treffer[0]


def _zeile(vorhaben: dict, n: int) -> dict:
    treffer = [z for z in vorhaben["zeilen"] if z["n"] == n]
    assert len(treffer) == 1, treffer
    return treffer[0]


def _sitzung(n, pane, status="working", zustand="arbeitet", rechner="iMac"):
    return {"issue": n, "rechner": rechner, "phase": "phase6_implement", "zustand": zustand,
            "agent_status": status, "seit": JETZT, "pane": pane, "repo": REPO,
            "next": "", "wartet": "", "hintergrund": False}


def _stand(ordner: Path, schluessel: str) -> dict:
    return json.loads((ordner / "stand.json").read_text())[schluessel]


def _nr(liste) -> list:
    return [int(str(x).rsplit("#", 1)[-1]) for x in liste]


# --- AC-1 -------------------------------------------------------------------

def test_ac1_lagebild_kopf_und_zeilen(tmp_path, monkeypatch):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"},
                                      ist={"sitzungen": [_sitzung(11, "p1")]})
    kette = dd.auftrag_add(REPO, ["#11", "#12"])
    assert dd.run(jetzt=JETZT) == 0
    bild = _lagebild(ordner)
    assert bild["version"] >= 1 and bild["zeitpunkt"] == JETZT
    assert isinstance(bild["ereignisse"], list)
    imac = [r for r in bild["rechner"] if r["name"] == "iMac"]
    assert imac and {"name", "erreichbar", "plaetze", "frei"} <= set(imac[0])
    assert imac[0]["plaetze"] == 5 and 0 <= imac[0]["frei"] <= 5
    v = _vorhaben(ordner, kette["schluessel"])
    assert v["art"] == "kette" and v["titel"] and v["ausfall"] is False
    assert v["zeitpunkt"] == JETZT and "bereich" in v
    assert sorted(z["n"] for z in v["zeilen"]) == [11, 12]
    for z in v["zeilen"]:
        assert ZEILE <= set(z) and z["zustand"] in ZUSTAENDE and z["kennung"]
    z11 = _zeile(v, 11)
    assert (z11["zustand"], z11["phase"], z11["rechner"]) == ("arbeitet", "phase6_implement",
                                                              "iMac")
    assert z11["titel"] == "Aufgabe 11" and z11["seit"] == JETZT and z11["repo"] == REPO


def test_ac1_modell_aus_dem_bildschirm(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"},
                                      ist={"sitzungen": [_sitzung(11, "p1")]})
    monkeypatch.setenv("OPENSPEC_MODELL_LESEN", "1")
    monkeypatch.setattr(lu, "bildschirm", lambda pane, machine: "Kopf\n  Opus 4.5 | 20%\n")
    kette = dd.auftrag_add(REPO, ["#11", "#12"])
    assert dd.run(jetzt=JETZT) == 0
    v = _vorhaben(ordner, kette["schluessel"])
    assert _zeile(v, 11)["modell"] == "Opus 4.5"
    assert _zeile(v, 12)["modell"] is None


# --- AC-2 (#885) --------------------------------------------------------------

def test_ac2_885_sitzung_ohne_kennung_arbeitet(tmp_path, monkeypatch):
    """#885: Leiste zeigte „arbeitet", der Dienst fuehrte die Aufgabe „als Naechstes"."""
    ohne = dict(_sitzung(885, "p885"), ohne_token=True)
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, {885: "open", 886: "open"},
                                     ist={"besetzt": [ohne]})
    kette = dd.auftrag_add(REPO, ["#885", "#886"])
    assert dd.run(jetzt=JETZT) == 0
    assert starts == []
    stand = _stand(ordner, kette["schluessel"])
    assert 885 not in _nr(stand["als_naechstes"])
    assert 885 in _nr(stand["laeuft"])
    assert _zeile(_vorhaben(ordner, kette["schluessel"]), 885)["zustand"] == "arbeitet"


def test_ac2_885_nur_registrierung(tmp_path, monkeypatch):
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, {885: "open", 886: "open"},
                                     ist={"claims": [885]})
    kette = dd.auftrag_add(REPO, ["#885", "#886"])
    assert dd.run(jetzt=JETZT) == 0
    assert starts == []
    assert 885 not in _nr(_stand(ordner, kette["schluessel"])["als_naechstes"])
    z = _zeile(_vorhaben(ordner, kette["schluessel"]), 885)
    assert z["zustand"] != "als_naechstes"


# --- AC-3 -------------------------------------------------------------------

def test_ac3_gestartete_aufgabe_steht_als_arbeitet_mit_rechner(tmp_path, monkeypatch):
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, {21: "open", 22: "open"})
    kette = dd.auftrag_add(REPO, ["#21", "#22"])
    assert dd.run(jetzt=JETZT) == 0
    assert [s[0] for s in starts] == ["#21"]
    v = _vorhaben(ordner, kette["schluessel"])
    z = _zeile(v, 21)
    assert z["zustand"] == "arbeitet" and z["rechner"]
    zustand = json.loads((ordner / "zustand.json").read_text())
    assert zustand["gestartet"][f"{REPO}#21"]["rechner"] == z["rechner"]
    assert _zeile(v, 22)["zustand"] == "wartet"
    assert 21 not in _nr(_stand(ordner, kette["schluessel"])["als_naechstes"])


def test_ac3_plan_startet_nur_aus_der_zuordnung(tmp_path, monkeypatch):
    import dirigent_lagebild
    echt = dirigent_lagebild.zeilen
    gesehen = []

    def zeilen(soll, ist, frisch, *a, **k):
        out = echt(soll, ist, frisch, *a, **k)
        for z in out:
            if z["n"] == 31:
                z["zustand"] = "wartet"  # die Zuordnung sagt: nicht starten
        gesehen.append([(z["n"], z["zustand"]) for z in out])
        return out
    monkeypatch.setattr(dirigent_lagebild, "zeilen", zeilen)
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch,
                                     {31: "open", 32: "open", 33: "open", 34: "open"})
    dd.auftrag_add(REPO, ["#31", "#32"])
    dd.auftrag_add("repo-beta", ["#33", "#34"])
    assert dd.run(jetzt=JETZT) == 0
    assert gesehen
    assert [s[0] for s in starts] == ["#33"]


# --- AC-4 -------------------------------------------------------------------

def test_ac4_wartet_auf_und_haengt_fest(tmp_path, monkeypatch):
    import dirigent
    monkeypatch.setattr(dirigent, "_extern_offen", lambda gh, root, ref, n, dl: True)
    tabelle = {41: "open", 42: "open", 99: "open", 100: "open"}
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, tabelle,
                                     texte={41: "wartet auf repo-gamma#99"})
    kette = dd.auftrag_add(REPO, ["#41", "#42"])
    assert dd.run(jetzt=JETZT) == 0
    v = _vorhaben(ordner, kette["schluessel"])
    z41, z42 = _zeile(v, 41), _zeile(v, 42)
    assert z41["zustand"] == "haengt_fest" and z41["wartet_auf"] == ["repo-gamma#99"]
    assert z42["zustand"] == "wartet" and z42["wartet_auf"] == [f"{REPO}#41"]
    dd.auftrag_add("repo-gamma", ["#99", "#100"])
    assert dd.run(jetzt=JETZT + 60) == 0
    z41 = _zeile(_vorhaben(ordner, kette["schluessel"]), 41)
    assert z41["zustand"] == "wartet" and z41["wartet_auf"] == ["repo-gamma#99"]


# --- AC-5 -------------------------------------------------------------------

def _kennungen(ordner: Path) -> dict:
    return {f"{z['repo']}#{z['n']}": z["kennung"]
            for v in _lagebild(ordner)["vorhaben"] for z in v["zeilen"]}


def test_ac5_kennungen_bleiben_und_werden_nie_doppelt_vergeben(tmp_path, monkeypatch):
    tabelle = {51: "open", 52: "open", 53: "open", 54: "open"}
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, tabelle)
    erste = dd.auftrag_add(REPO, ["#51", "#52"])
    assert dd.run(jetzt=JETZT) == 0
    k1 = _kennungen(ordner)
    assert len(set(k1.values())) == 2
    assert dd.run(jetzt=JETZT + 60) == 0
    assert _kennungen(ordner) == k1
    dd.auftrag_remove(erste["schluessel"])
    dd.auftrag_add(REPO, ["#53", "#54"])
    assert dd.run(jetzt=JETZT + 120) == 0
    k2 = _kennungen(ordner)
    assert not set(k2.values()) & set(k1.values())
    dd.auftrag_add(REPO, ["#51", "#52"])
    assert dd.run(jetzt=JETZT + 180) == 0
    k3 = _kennungen(ordner)
    assert {k: k3[k] for k in k1} == k1
    assert len(set(k3.values())) == len(k3) == 4


# --- AC-6 -------------------------------------------------------------------

def _neu(ordner: Path, vorher: int) -> list:
    return _lagebild(ordner)["ereignisse"][vorher:]


def test_ac6_ein_ereignis_je_aenderung_keines_ohne(tmp_path, monkeypatch):
    tabelle = {61: "open", 62: "open"}
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, tabelle,
                                      ist={"sitzungen": [_sitzung(61, "p1")]})
    kette = dd.auftrag_add(REPO, ["#61", "#62"])
    assert dd.run(jetzt=JETZT) == 0
    n0 = len(_lagebild(ordner)["ereignisse"])
    assert dd.run(jetzt=JETZT + 60) == 0
    assert _neu(ordner, n0) == []
    lage["ist"] = {"sitzungen": [_sitzung(61, "p1", status="blocked",
                                          zustand="wartet_auf_dich")]}
    assert dd.run(jetzt=JETZT + 120) == 0
    neu = _neu(ordner, n0)
    assert len(neu) == 1 and neu[0]["art"] == "wartet_auf_po"
    assert neu[0]["aufgabe"] == f"{REPO}#61" and neu[0]["zeitpunkt"] == JETZT + 120
    assert neu[0]["kennung"] == _zeile(_vorhaben(ordner, kette["schluessel"]), 61)["kennung"]
    n1 = len(_lagebild(ordner)["ereignisse"])
    lage["ist"] = {}
    tabelle.update({61: "closed", 62: "closed"})
    assert dd.run(jetzt=JETZT + 180) == 0
    assert kette["schluessel"] not in {a["schluessel"] for a in dd.auftrag_list()}
    neu = _neu(ordner, n1)
    # F007: die zuletzt fertigen Aufgaben je einmal `fertig`, dazu genau ein `vorhaben_fertig`
    assert sorted((e["art"], e["aufgabe"]) for e in neu if e["art"] == "fertig") == [
        ("fertig", f"{REPO}#61"), ("fertig", f"{REPO}#62")]
    schluss = [e for e in neu if e["art"] == "vorhaben_fertig"]
    assert len(schluss) == 1 and len(neu) == 3
    assert schluss[0]["vorhaben"] == kette["schluessel"]
    assert _lagebild(ordner)["vorhaben"] == []


def test_ac6_hoechstens_50_ereignisse(tmp_path, monkeypatch):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {71: "open", 72: "open"})
    alt = [{"zeitpunkt": JETZT - 1000 + i, "art": "fertig", "kennung": f"X{i}",
            "aufgabe": f"repo-alt#{i}", "vorhaben": "kette:alt", "von": "arbeitet",
            "zu": "fertig"} for i in range(60)]
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "lagebild.json").write_text(json.dumps({"version": 1, "zeitpunkt": JETZT - 60,
                                                      "rechner": [], "vorhaben": [],
                                                      "ereignisse": alt}))
    dd.auftrag_add(REPO, ["#71", "#72"])
    assert dd.run(jetzt=JETZT) == 0
    ereignisse = _lagebild(ordner)["ereignisse"]
    assert len(ereignisse) == 50
    assert ereignisse[-1]["zeitpunkt"] == JETZT  # Start von #71 ist das neueste


# --- AC-7 -------------------------------------------------------------------

def test_ac7_ausfall_behaelt_zeilen_und_zeitpunkt(tmp_path, monkeypatch):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {81: "open", 82: "open"},
                                      ist={"sitzungen": [_sitzung(81, "p1")]})
    kette = dd.auftrag_add(REPO, ["#81", "#82"])
    andere = dd.auftrag_add("repo-beta", ["#83", "#84"])
    monkeypatch.setattr(dd, "issue_status", _statusabfrage(
        {81: "open", 82: "open", 83: "open", 84: "open"}))
    assert dd.run(jetzt=JETZT) == 0
    vorher = _vorhaben(ordner, kette["schluessel"])
    echt = dd.issue_status

    def gh_weg(repo, n):
        if repo == REPO:
            raise RuntimeError("gh nicht erreichbar")
        return echt(repo, n)
    monkeypatch.setattr(dd, "issue_status", gh_weg)
    assert dd.run(jetzt=JETZT + 60) == 1
    nachher = _vorhaben(ordner, kette["schluessel"])
    assert nachher["ausfall"] is True
    assert nachher["zeilen"] == vorher["zeilen"] and nachher["zeitpunkt"] == JETZT
    beta = _vorhaben(ordner, andere["schluessel"])
    assert beta["ausfall"] is False and beta["zeitpunkt"] == JETZT + 60
    assert _lagebild(ordner)["zeitpunkt"] == JETZT + 60


@pytest.mark.parametrize("inhalt", [
    "{kaputt", "[1, 2]", '{"vorhaben": 5, "ereignisse": "x"}',
    # F010: gueltiges JSON mit falschen Typen
    '{"vorhaben": [{"schluessel": ["x"], "zeilen": [{"kennung": ["y"], "zustand": {}}]},'
    ' {"schluessel": "kette:a", "zeilen": [{"kennung": ["y"], "zustand": []}]}],'
    ' "rechner": 7, "ereignisse": [{"art": []}]}'])
def test_ac7_unlesbare_alte_datei_bricht_nicht_ab(tmp_path, monkeypatch, inhalt):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {85: "open", 86: "open"})
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "lagebild.json").write_text(inhalt)
    kette = dd.auftrag_add(REPO, ["#85", "#86"])
    assert dd.run(jetzt=JETZT) == 0
    assert sorted(z["n"] for z in _vorhaben(ordner, kette["schluessel"])["zeilen"]) == [85, 86]


# --- AC-8 -------------------------------------------------------------------

def _attrappen(tmp_path: Path) -> "tuple[dict, Path]":
    """gh, herdr und ssh als Attrappen, die jeden Aufruf vermerken."""
    bin_dir, marker = tmp_path / "bin", tmp_path / "aufrufe.txt"
    bin_dir.mkdir()
    for name in ("gh", "herdr", "ssh"):
        p = bin_dir / name
        p.write_text(f"#!/bin/sh\necho {name} >> {marker}\nexit 1\n")
        p.chmod(0o755)
    env = {"PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
           "HERDR_BIN_PATH": str(bin_dir / "herdr"), "HERDR_BIN": str(bin_dir / "herdr")}
    return env, marker


def _bild(alter_s: float) -> dict:
    return {"version": 1, "zeitpunkt": time.time() - alter_s,
            "rechner": [{"name": "iMac", "erreichbar": True, "plaetze": 5, "frei": 4}],
            "ereignisse": [],
            "vorhaben": [{"schluessel": "kette:repo-alpha#91>repo-alpha#92", "art": "kette",
                          "titel": "Kette repo-alpha #91 > repo-alpha #92", "bereich": None,
                          "zeitpunkt": time.time() - alter_s, "ausfall": False,
                          "zeilen": [{"kennung": "A1", "repo": REPO, "n": 91,
                                      "titel": "Erfundene Aufgabe", "zustand": "arbeitet",
                                      "phase": "phase6_implement", "modell": "Opus 4.5",
                                      "rechner": "iMac", "seit": time.time() - 120,
                                      "wartet_auf": [], "grund": ""}]}]}


def _lage(tmp_path: Path, args: list, bild=None):
    ordner = tmp_path / "dirigent-lage"
    ordner.mkdir(exist_ok=True)
    if bild is not None:
        (ordner / "lagebild.json").write_text(json.dumps(bild, ensure_ascii=False))
    env, marker = _attrappen(tmp_path)
    env = dict(os.environ, OPENSPEC_DIRIGENT_DIR=str(ordner), **env)
    res = subprocess.run([sys.executable, str(DIRIGENT_PY), "lage"] + args,
                         capture_output=True, text=True, env=env, timeout=60,
                         cwd=str(tmp_path))
    assert not marker.exists(), "lage hat gh, herdr oder ssh aufgerufen"
    return res, ordner


def test_ac8_lage_zeigt_frisches_lagebild(tmp_path):
    res, _ = _lage(tmp_path, [], _bild(60))
    assert res.returncode == 0, res.stderr
    assert "A1" in res.stdout and "Erfundene Aufgabe" in res.stdout
    assert "arbeitet" in res.stdout and "Kette repo-alpha #91" in res.stdout
    assert "VERALTET" not in res.stdout and "Dienst steht" not in res.stdout


def test_ac8_lage_veraltet_ab_6_minuten(tmp_path):
    res, _ = _lage(tmp_path, [], _bild(7 * 60 + 5))
    assert "VERALTET, Stand vor 7 Min" in res.stdout
    assert "Dienst steht" not in res.stdout
    assert "Erfundene Aufgabe" in res.stdout


def test_ac8_lage_dienst_steht_ab_15_minuten(tmp_path):
    res, _ = _lage(tmp_path, [], _bild(16 * 60))
    assert "Dienst steht" in res.stdout
    assert "Erfundene Aufgabe" in res.stdout


def test_ac8_lage_ohne_datei(tmp_path):
    res, _ = _lage(tmp_path, [])
    assert "Kein Lagebild vorhanden" in res.stdout


def test_ac8_lage_json_ist_der_dateiinhalt(tmp_path):
    bild = _bild(60)
    res, ordner = _lage(tmp_path, ["--json"], bild)
    assert res.returncode == 0, res.stderr
    assert json.loads(res.stdout) == json.loads((ordner / "lagebild.json").read_text())


# --- AC-11: Bereich je Vorhaben ----------------------------------------------

def test_ac11_bereich_der_fuehrenden_sitzung(tmp_path, monkeypatch):
    tabelle = {111: "open", 112: "open", 113: "open", 114: "open", 115: "open", 116: "open"}
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, tabelle)
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "ws-erfunden-1")
    a = dd.auftrag_add(REPO, ["#111", "#112"])
    b = dd.auftrag_add("repo-beta", ["#113", "#114"])
    monkeypatch.delenv("HERDR_WORKSPACE_ID")
    c = dd.auftrag_add("repo-gamma", ["#115", "#116"])
    assert dd.run(jetzt=JETZT) == 0
    assert _vorhaben(ordner, a["schluessel"])["bereich"] == "ws-erfunden-1"
    assert _vorhaben(ordner, b["schluessel"])["bereich"] == "ws-erfunden-1"
    assert _vorhaben(ordner, c["schluessel"])["bereich"] is None


# --- Gegenpruefung (F001 bis F011) --------------------------------------------

def _arten(ordner: Path, ab: int = 0) -> list:
    return [(e["art"], e["aufgabe"]) for e in _lagebild(ordner)["ereignisse"][ab:]]


def test_f001_gesperrte_aufgabe_wartet_mit_grund(tmp_path, monkeypatch):
    """Echtes `dirigent_fehlstart.pruefen`: nach zwei Fehlstarts gesperrt, keine Sitzung."""
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"})
    ordner.mkdir(parents=True, exist_ok=True)
    (ordner / "fehlstart.json").write_text(json.dumps({f"{REPO}#11": {
        "repo": REPO, "n": 11, "rechner": "iMac", "pane": "p-alt", "ts": JETZT - 60,
        "fehl": 2, "gesperrt": True}}))
    kette = dd.auftrag_add(REPO, ["#11", "#12"])
    assert dd.run(jetzt=JETZT) in (0, 1)
    assert [s for s in starts if s[0].startswith("#")] == []  # Fragesitzung zur Stoerung ok
    z = _zeile(_vorhaben(ordner, kette["schluessel"]), 11)
    assert z["zustand"] == "wartet" and "Startsperre" in z["grund"]
    assert z["rechner"] is None
    assert ("gestartet", f"{REPO}#11") not in _arten(ordner)
    stand = _stand(ordner, kette["schluessel"])
    assert 11 not in _nr(stand["als_naechstes"]) and 11 not in _nr(stand["laeuft"])


def _echtes_ist(monkeypatch, antwort: dict):
    """Echtes `ist_sammeln` bis zur herdr-Antwort (`lu.collect_sessions`, ersetzt)."""
    import dirigent_dienst as dd
    import dirigent_rechner
    import lage_uebersicht as lu
    monkeypatch.setattr(dd, "ist_sammeln", ECHT_IST)

    def collect(repo, zusatz=None, alle=None):
        roh, weg = antwort["roh"], antwort["weg"]
        if alle is not None:
            alle.extend(dict(s) for s in roh)
        return [dict(s) for s in roh], list(weg)
    monkeypatch.setattr(lu, "collect_sessions", collect)
    monkeypatch.setattr(lu, "_github_info", lambda nummern, cwd: ({}, set()))
    monkeypatch.setattr(lu, "hintergrund_laeuft", lambda pane, machine: False)
    monkeypatch.setattr(dirigent_rechner, "bekannte_holen",
                        lambda: {"iMac", "Server", "MacBook Pro", "MacBook Air"})


import dirigent_dienst as _dd_modul  # noqa: E402
ECHT_IST = _dd_modul.ist_sammeln
ROH = {"issue": "11", "machine": "iMac", "status": "working", "phase": "6/8 IMPLEMENT",
       "pane": "p1", "repo": REPO, "next": "", "wartet": ""}


def test_f002_herdr_antwortet_nicht(tmp_path, monkeypatch):
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"})
    antwort = {"roh": [ROH], "weg": []}
    _echtes_ist(monkeypatch, antwort)
    kette = dd.auftrag_add(REPO, ["#11", "#12"])
    dd.run(jetzt=JETZT)
    vorher = _vorhaben(ordner, kette["schluessel"])
    assert _zeile(vorher, 11)["zustand"] == "arbeitet"
    n0 = len(_lagebild(ordner)["ereignisse"])
    antwort.update(roh=[], weg=["iMac"])  # herdr auf dem iMac antwortet nicht
    dd.run(jetzt=JETZT + 60)
    dd.run(jetzt=JETZT + 120)
    nachher = _vorhaben(ordner, kette["schluessel"])
    assert nachher["ausfall"] is True
    assert _zeile(nachher, 11) == _zeile(vorher, 11)
    assert starts == []  # nicht ein zweites Mal anderswo gestartet
    antwort.update(roh=[ROH], weg=[])
    dd.run(jetzt=JETZT + 180)
    wieder = _vorhaben(ordner, kette["schluessel"])
    assert wieder["ausfall"] is False and _zeile(wieder, 11)["zustand"] == "arbeitet"
    assert _arten(ordner, n0) == []  # kein Flattern, keine doppelten Ereignisse
    assert starts == []


def test_f003_vorgaenger_ist_epic_eines_laufenden_vorhabens(tmp_path, monkeypatch):
    import dirigent
    monkeypatch.setattr(dirigent, "_extern_offen", lambda gh, root, ref, n, dl: True)
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {41: "open", 42: "open"},
                                      texte={41: "wartet auf repo-gamma#50"})
    monkeypatch.setattr(dd, "epic_soll", lambda repo, epic: [
        {"n": 51, "status": "open", "labels": [], "pr_offen": False, "vorgaenger": []}])
    kette = dd.auftrag_add(REPO, ["#41", "#42"])
    dd.auftrag_add("repo-gamma", ["#50"])
    dd.run(jetzt=JETZT)
    z = _zeile(_vorhaben(ordner, kette["schluessel"]), 41)
    assert z["zustand"] == "wartet" and z["wartet_auf"] == ["repo-gamma#50"]
    assert ("stoerung", f"{REPO}#41") not in _arten(ordner)


def test_f003_vorgaenger_im_vorhaben_mit_ausfall(tmp_path, monkeypatch):
    import dirigent
    monkeypatch.setattr(dirigent, "_extern_offen", lambda gh, root, ref, n, dl: True)
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {41: "open", 42: "open"},
                                      texte={41: "wartet auf repo-gamma#99"})
    echt = dd.issue_status

    def status(repo, n):
        if repo == "repo-gamma":
            raise RuntimeError("gh nicht erreichbar")
        return echt(repo, n)
    monkeypatch.setattr(dd, "issue_status", status)
    kette = dd.auftrag_add(REPO, ["#41", "#42"])
    dd.auftrag_add("repo-gamma", ["#99", "#100"])
    dd.run(jetzt=JETZT)
    z = _zeile(_vorhaben(ordner, kette["schluessel"]), 41)
    assert z["zustand"] == "wartet"
    assert ("stoerung", f"{REPO}#41") not in _arten(ordner)


@pytest.mark.parametrize("kaputt", ["{kaputt", None])
def test_f004_kennungen_aus_dem_alten_lagebild(tmp_path, monkeypatch, kaputt):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {51: "open", 52: "open"})
    dd.auftrag_add(REPO, ["#51", "#52"])
    dd.run(jetzt=JETZT)
    vorher = _kennungen(ordner)
    if kaputt is None:
        (ordner / "kennungen.json").unlink()
    else:
        (ordner / "kennungen.json").write_text(kaputt)
    dd.run(jetzt=JETZT + 60)
    assert _kennungen(ordner) == vorher


def test_f005_rechner_ohne_frisches_ist(tmp_path, monkeypatch):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {61: "open", 62: "open"},
                                      ist={"erreichbar": {"Server": False}})
    dd.auftrag_add(REPO, ["#61", "#62"])
    dd.run(jetzt=JETZT)
    vorher = _lagebild(ordner)["rechner"]
    assert [r for r in vorher if r["name"] == "Server"][0]["erreichbar"] is False

    def weg(repo, n):
        raise RuntimeError("gh nicht erreichbar")
    monkeypatch.setattr(dd, "issue_status", weg)
    dd.run(jetzt=JETZT + 60)
    assert _lagebild(ordner)["rechner"] == vorher


def test_f005_ohne_vorhaben_und_ohne_alte_datei_unbekannt(tmp_path, monkeypatch):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {})
    dd.run(jetzt=JETZT)
    rechner = _lagebild(ordner)["rechner"]
    assert rechner and all(r["erreichbar"] is None and r["frei"] is None for r in rechner)


def test_f006_auftrag_remove_ist_nicht_fertig(tmp_path, monkeypatch):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {71: "open", 72: "open"})
    kette = dd.auftrag_add(REPO, ["#71", "#72"])
    dd.run(jetzt=JETZT)
    n0 = len(_lagebild(ordner)["ereignisse"])
    dd.auftrag_remove(kette["schluessel"])
    dd.run(jetzt=JETZT + 60)
    assert [a for a, _ in _arten(ordner, n0)] == []


def test_f008_bereich_bei_bestehendem_vorhaben(tmp_path, monkeypatch):
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch, {81: "open", 82: "open"})
    dd.auftrag_add(REPO, ["#81", "#82"])
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "ws-erfunden-2")
    rueck = dd.auftrag_add(REPO, ["#81", "#82"])
    gespeichert = dd.auftrag_list()
    assert rueck.get("bereich") == "ws-erfunden-2"
    assert len(gespeichert) == 1 and gespeichert[0].get("bereich") == "ws-erfunden-2"


@pytest.mark.parametrize("inhalt", [
    b"\xff\xfe\x00kaputt",
    json.dumps({"zeitpunkt": 1.0, "rechner": [{"name": 1, "frei": []}], "ereignisse": 3,
                "vorhaben": [{"titel": 5, "zeilen": [{"wartet_auf": 5, "zustand": "wartet",
                                                     "seit": "x"}, 7]}, "y"]}).encode()])
def test_f009_lage_ohne_absturz(tmp_path, inhalt):
    ordner = tmp_path / "dirigent-lage"
    ordner.mkdir()
    (ordner / "lagebild.json").write_bytes(inhalt)
    env = dict(os.environ, OPENSPEC_DIRIGENT_DIR=str(ordner))
    for args in ([], ["--json"]):
        res = subprocess.run([sys.executable, str(DIRIGENT_PY), "lage"] + args,
                             capture_output=True, text=True, env=env, timeout=60,
                             cwd=str(tmp_path))
        assert "Traceback" not in res.stderr + res.stdout, res.stderr


def test_f011_aufgabe_in_zwei_vorhaben(tmp_path, monkeypatch):
    import lage_uebersicht as lu
    dd, ordner, lage, _starts = _welt(tmp_path, monkeypatch,
                                      {11: "open", 12: "open", 13: "open"},
                                      ist={"sitzungen": [_sitzung(11, "p1")]})
    gelesen = []
    monkeypatch.setenv("OPENSPEC_MODELL_LESEN", "1")
    monkeypatch.setattr(lu, "bildschirm", lambda pane, m: gelesen.append(pane) or "Opus 4.5")
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.auftrag_add(REPO, ["#11", "#13"])
    dd.run(jetzt=JETZT)
    assert _arten(ordner).count(("gestartet", f"{REPO}#11")) == 1
    assert gelesen == ["p1"]


def test_f012_gehaltene_aufgabe_wird_geschlossen(tmp_path, monkeypatch):
    tabelle = {11: "open", 12: "open"}
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, tabelle)
    antwort = {"roh": [ROH], "weg": []}
    _echtes_ist(monkeypatch, antwort)
    kette = dd.auftrag_add(REPO, ["#11", "#12"])
    dd.run(jetzt=JETZT)
    antwort.update(roh=[], weg=["iMac"])
    tabelle[11] = "closed"  # geschlossen, waehrend der Rechner weg ist
    dd.run(jetzt=JETZT + 60)
    assert _zeile(_vorhaben(ordner, kette["schluessel"]), 11)["zustand"] == "fertig"
    stand = _stand(ordner, kette["schluessel"])
    assert stand["fertig"] == 1 and 11 not in _nr(stand["laeuft"])


@pytest.mark.parametrize("weg", [("pane",), ("pane", "wartet_auf", "titel", "grund", "seit")])
def test_f015_alte_zeile_ohne_felder_bricht_den_lauf_nicht_ab(tmp_path, monkeypatch, weg):
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"})
    antwort = {"roh": [ROH], "weg": []}
    _echtes_ist(monkeypatch, antwort)
    kette = dd.auftrag_add(REPO, ["#11", "#12"])
    dd.run(jetzt=JETZT)
    bild = _lagebild(ordner)
    for z in bild["vorhaben"][0]["zeilen"]:
        for feld in weg:
            z.pop(feld, None)
    (ordner / "lagebild.json").write_text(json.dumps(bild))
    antwort.update(roh=[], weg=["iMac"])
    dd.run(jetzt=JETZT + 60)  # darf nicht werfen
    v = _vorhaben(ordner, kette["schluessel"])
    assert v["ausfall"] is True and _zeile(v, 11)["zustand"] == "arbeitet"
    assert 11 in _nr(_stand(ordner, kette["schluessel"])["laeuft"])
    assert starts == []
