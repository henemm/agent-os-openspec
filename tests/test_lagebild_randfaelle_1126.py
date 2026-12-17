"""#1126: Lagebild bleibt bei Ausfaellen und Sonderfaellen richtig (F013 bis F021).

Spec: docs/specs/fast/fix-1126-lagebild-randfaelle.md (AC-1 bis AC-7).

Alles ueber Attrappen aus tests/test_dirigent_lagebild_1095.py: kein echtes gh/herdr/ssh,
erfundene Repos, Nummern und Titel. Der Zielbefehl der Kopie (AC-6) laeuft lokal mit `sh`
und einem HOME im tmp-Ordner.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_dirigent_lagebild_1095 import (  # noqa: E402
    DIRIGENT_PY, JETZT, REPO, ROH, _echtes_ist, _lagebild, _sitzung, _vorhaben, _welt, _zeile)


def _kennungen(ordner: Path) -> dict:
    return {f"{z['repo']}#{z['n']}": z["kennung"]
            for v in _lagebild(ordner)["vorhaben"] for z in v["zeilen"]}


def _lage(ordner: Path, tmp_path: Path) -> str:
    env = dict(os.environ, OPENSPEC_DIRIGENT_DIR=str(ordner))
    res = subprocess.run([sys.executable, str(DIRIGENT_PY), "lage"], capture_output=True,
                         text=True, env=env, timeout=60, cwd=str(tmp_path))
    assert "Traceback" not in res.stderr + res.stdout, res.stderr
    return res.stdout


# --- AC-1 (F013) ------------------------------------------------------------

@pytest.mark.parametrize("art", ["leer", "scheitert"])
def test_ac1_vorhaben_ohne_aufgaben_verhindert_haengt_fest_nicht(tmp_path, monkeypatch, art):
    """Leeres Epic (ermittelt) bzw. dauerhaft scheiterndes Epic in repo-delta; Vorgaenger
    repo-gamma#99 gehoert zu keinem Vorhaben -> haengt_fest."""
    import dirigent
    monkeypatch.setattr(dirigent, "_extern_offen", lambda gh, root, ref, n, dl: True)
    dd, ordner, lage, _ = _welt(tmp_path, monkeypatch, {41: "open", 42: "open"},
                                texte={41: "wartet auf repo-gamma#99"})

    def epic(repo, e):
        if art == "scheitert":
            raise RuntimeError("gh nicht erreichbar")
        return []
    monkeypatch.setattr(dd, "epic_soll", epic)
    kette = dd.auftrag_add(REPO, ["#41", "#42"])
    dd.auftrag_add("repo-delta", ["#50"])
    dd.run(jetzt=JETZT)
    z = _zeile(_vorhaben(ordner, kette["schluessel"]), 41)
    assert z["zustand"] == "haengt_fest", z


def test_ac1_frueher_ermitteltes_leeres_epic_bleibt_nach_ausfall_keine_luecke(tmp_path,
                                                                             monkeypatch):
    """Gegenpruefung F001: leeres Epic in repo-gamma einmal ermittelt, danach faellt es aus;
    Vorgaenger repo-gamma#99 bleibt `haengt_fest`, kein Flattern, kein neues Ereignis."""
    import dirigent
    monkeypatch.setattr(dirigent, "_extern_offen", lambda gh, root, ref, n, dl: True)
    dd, ordner, lage, _ = _welt(tmp_path, monkeypatch, {41: "open", 42: "open"},
                                texte={41: "wartet auf repo-gamma#99"})
    zustand = {"aus": False}

    def epic(repo, e):
        if zustand["aus"]:
            raise RuntimeError("gh nicht erreichbar")
        return []
    monkeypatch.setattr(dd, "epic_soll", epic)
    kette = dd.auftrag_add(REPO, ["#41", "#42"])
    dd.auftrag_add("repo-gamma", ["#50"])
    dd.run(jetzt=JETZT)
    assert _zeile(_vorhaben(ordner, kette["schluessel"]), 41)["zustand"] == "haengt_fest"
    n0 = len(_lagebild(ordner)["ereignisse"])
    zustand["aus"] = True
    for i in (1, 2, 3):
        dd.run(jetzt=JETZT + 60 * i)
        z = _zeile(_vorhaben(ordner, kette["schluessel"]), 41)
        assert z["zustand"] == "haengt_fest", (i, z)
    zustand["aus"] = False
    dd.run(jetzt=JETZT + 240)
    assert _zeile(_vorhaben(ordner, kette["schluessel"]), 41)["zustand"] == "haengt_fest"
    neu = [e for e in _lagebild(ordner)["ereignisse"][n0:] if e.get("aufgabe") == f"{REPO}#41"]
    assert neu == []


# --- AC-2 (F013) ------------------------------------------------------------

def test_ac2_nie_ermitteltes_epic_im_selben_repo_bleibt_wartet(tmp_path, monkeypatch):
    """Schutz: Vorgaenger koennte Teil des nie ermittelten Epics sein -> weiter `wartet`."""
    import dirigent
    monkeypatch.setattr(dirigent, "_extern_offen", lambda gh, root, ref, n, dl: True)
    dd, ordner, lage, _ = _welt(tmp_path, monkeypatch, {41: "open", 42: "open"},
                                texte={41: "wartet auf repo-gamma#99"})

    def epic(repo, e):
        raise RuntimeError("gh nicht erreichbar")
    monkeypatch.setattr(dd, "epic_soll", epic)
    kette = dd.auftrag_add(REPO, ["#41", "#42"])
    dd.auftrag_add("repo-gamma", ["#50"])
    dd.run(jetzt=JETZT)
    dd.run(jetzt=JETZT + 60)
    z = _zeile(_vorhaben(ordner, kette["schluessel"]), 41)
    assert z["zustand"] == "wartet", z


def test_ac2_kette_ohne_zeilen_ist_keine_luecke(tmp_path, monkeypatch):
    """Kette in repo-gamma (#99, #100) ohne ermittelte Zeilen; Vorgaenger repo-gamma#77 ist
    kein Glied -> haengt_fest, die Glieder sind bekannt."""
    import dirigent
    monkeypatch.setattr(dirigent, "_extern_offen", lambda gh, root, ref, n, dl: True)
    dd, ordner, lage, _ = _welt(tmp_path, monkeypatch, {41: "open", 42: "open"},
                                texte={41: "wartet auf repo-gamma#77"})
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
    assert z["zustand"] == "haengt_fest", z


# --- AC-3 (F014) ------------------------------------------------------------

def test_ac3_schreibfehler_lagebild_behaelt_ereignisse_und_zeilen(tmp_path, monkeypatch):
    dd, ordner, lage, _ = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"},
                                ist={"sitzungen": [_sitzung(11, "p1")]})
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.run(jetzt=JETZT)
    vorher = _lagebild(ordner)
    n0 = len(vorher["ereignisse"])
    assert n0
    echt, zaehler = dd._schreiben, {"n": 0}

    def schreiben(name, daten):
        if name == "lagebild.json":
            zaehler["n"] += 1
            if zaehler["n"] == 1:
                raise OSError("Platte voll")
        return echt(name, daten)
    monkeypatch.setattr(dd, "_schreiben", schreiben)

    def aus(*a):
        raise RuntimeError("herdr aus")
    monkeypatch.setattr(dd, "ist_sammeln", aus)
    dd.run(jetzt=JETZT + 60)
    bild = _lagebild(ordner)
    assert bild["zeitpunkt"] == JETZT + 60
    assert bild["ereignisse"][:n0] == vorher["ereignisse"]
    assert len(bild["vorhaben"][0]["zeilen"]) == 2
    assert _kennungen(ordner) == {f"{z['repo']}#{z['n']}": z["kennung"]
                                  for v in vorher["vorhaben"] for z in v["zeilen"]}


def test_ac3_schreibfehler_kennungen_behaelt_ereignisse_zeilen_und_kennungen(tmp_path,
                                                                             monkeypatch):
    dd, ordner, lage, _ = _welt(tmp_path, monkeypatch, {11: "open", 12: "open", 21: "open",
                                                        22: "open"},
                                ist={"sitzungen": [_sitzung(11, "p1")]})
    kette = dd.auftrag_add(REPO, ["#11", "#12"])
    dd.run(jetzt=JETZT)
    vorher = _lagebild(ordner)
    k_vorher = _kennungen(ordner)
    n0 = len(vorher["ereignisse"])
    assert n0 and len(k_vorher) == 2
    echt_status, echt_schreiben, zaehler = dd.issue_status, dd._schreiben, {"n": 0}

    def status(repo, n):
        if repo == REPO:
            raise RuntimeError("gh nicht erreichbar")  # erstes Vorhaben faellt aus
        return echt_status(repo, n)

    def schreiben(name, daten):
        if name == "kennungen.json":
            zaehler["n"] += 1
            if zaehler["n"] == 1:
                raise OSError("Platte voll")
        return echt_schreiben(name, daten)
    monkeypatch.setattr(dd, "issue_status", status)
    monkeypatch.setattr(dd, "_schreiben", schreiben)
    dd.auftrag_add("repo-beta", ["#21", "#22"])  # neue Aufgaben -> neue Kennungen
    dd.run(jetzt=JETZT + 60)
    assert zaehler["n"] >= 1
    bild = _lagebild(ordner)
    assert bild["zeitpunkt"] == JETZT + 60
    assert bild["ereignisse"][:n0] == vorher["ereignisse"]
    v = _vorhaben(ordner, kette["schluessel"])
    assert v["ausfall"] is True and sorted(z["n"] for z in v["zeilen"]) == [11, 12]
    k = _kennungen(ordner)
    assert {a: k.get(a) for a in k_vorher} == k_vorher
    gespeichert = json.loads((ordner / "kennungen.json").read_text())["vergeben"]
    assert {a: gespeichert.get(a) for a in k} == k


def test_ac3_schutz_kaputte_alte_datei_ergibt_neues_lagebild(tmp_path, monkeypatch):
    """Schutz (F010): unlesbare alte Datei -> neues Lagebild."""
    dd, ordner, lage, _ = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"})
    kette = dd.auftrag_add(REPO, ["#11", "#12"])
    dd.run(jetzt=JETZT)
    (ordner / "lagebild.json").write_text("{kaputt")
    dd.run(jetzt=JETZT + 60)
    assert _lagebild(ordner)["zeitpunkt"] == JETZT + 60
    assert len(_vorhaben(ordner, kette["schluessel"])["zeilen"]) == 2


# --- AC-4 (F016) ------------------------------------------------------------

def test_ac4_gehaltene_offene_aufgabe_ist_kein_stillstand(tmp_path, monkeypatch):
    dd, ordner, lage, starts = _welt(tmp_path, monkeypatch, {11: "open", 12: "open"})
    antwort = {"roh": [ROH], "weg": []}
    _echtes_ist(monkeypatch, antwort)
    dd.auftrag_add(REPO, ["#11", "#12"])
    dd.run(jetzt=JETZT)
    antwort.update(roh=[], weg=["iMac"])  # Rechner mit #11 nicht erreichbar
    for i in range(1, 20):
        dd.run(jetzt=JETZT + 60 * i)
    assert starts == []


def _soll(status11):
    return [{"n": 11, "status": status11, "labels": [], "abnahme": None},
            {"n": 12, "status": "open", "labels": [], "abnahme": None}]


def _gehalten():
    return {"sitzungen": [], "claims": [], "gehalten": {11: {"n": 11, "zustand": "arbeitet"}}}


def test_ac4_steht_nicht_mit_gehaltener_offener_aufgabe():
    import dirigent_po
    assert dirigent_po._steht(_soll("open"), _gehalten(), []) is False


def test_ac4_schutz_geschlossene_gehaltene_aufgabe_verhindert_stillstand_nicht():
    import dirigent_po
    assert dirigent_po._steht(_soll("closed"), _gehalten(), []) is True


def test_ac4_schutz_stillstand_ohne_gehaltene_aufgaben():
    import dirigent_po
    assert dirigent_po._steht(_soll("open"), {"sitzungen": [], "claims": []}, []) is True


# --- AC-5 (F017) ------------------------------------------------------------

@pytest.mark.parametrize("erreichbar", [None, True])
def test_ac5_freie_plaetze_unbekannt(tmp_path, erreichbar):
    ordner = tmp_path / "dirigent-lage"
    ordner.mkdir()
    (ordner / "lagebild.json").write_text(json.dumps({
        "version": 1, "zeitpunkt": JETZT, "ereignisse": [], "vorhaben": [],
        "rechner": [{"name": "Rechner-Erfunden", "erreichbar": erreichbar, "plaetze": 5,
                     "frei": None}]}))
    zeile = [z for z in _lage(ordner, tmp_path).splitlines() if z.startswith("Rechner:")]
    assert zeile, "keine Rechnerzeile"
    assert "None" not in zeile[0] and "unbekannt" in zeile[0], zeile[0]


def test_ac5_schutz_bekannte_freie_plaetze(tmp_path):
    ordner = tmp_path / "dirigent-lage"
    ordner.mkdir()
    (ordner / "lagebild.json").write_text(json.dumps({
        "version": 1, "zeitpunkt": JETZT, "ereignisse": [], "vorhaben": [],
        "rechner": [{"name": "Rechner-Erfunden", "erreichbar": True, "plaetze": 5,
                     "frei": 3}]}))
    assert "Rechner-Erfunden 3 von 5 frei" in _lage(ordner, tmp_path)


# --- AC-6 (F019) ------------------------------------------------------------

def _zielbefehl_und_text():
    import dirigent_lagebild as dl
    aufrufe = []
    bild = {"version": 1, "zeitpunkt": JETZT, "ereignisse": [],
            "rechner": [{"name": n, "erreichbar": True, "plaetze": 2, "frei": 1}
                        for n in ("iMac", "Server", "MacBook Pro", "MacBook Air")],
            "vorhaben": [{"schluessel": "repo-alpha#1", "bereich": "w-1", "titel": "Erfunden",
                          "zeilen": [{"kennung": "A1", "n": 1, "titel": "x" * 400}]}]}
    dl.verteilen(bild, JETZT, lauf=lambda argv, eingabe: aufrufe.append((argv, eingabe)))
    assert aufrufe, "keine Kopie"
    return aufrufe[0][0][-1], aufrufe[0][1]


def _ziel(tmp_path, befehl, eingabe):
    env = {"HOME": str(tmp_path), "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    return subprocess.run(["sh", "-c", befehl], input=eingabe, capture_output=True, text=True,
                          env=env, timeout=30)


def test_ac6_abgebrochene_kopie_ersetzt_die_alte_datei_nicht(tmp_path):
    befehl, text = _zielbefehl_und_text()
    ziel = tmp_path / ".openspec" / "dirigent" / "lagebild.json"
    ziel.parent.mkdir(parents=True)
    ziel.write_text('{"alt": true}')
    _ziel(tmp_path, befehl, text[: len(text) // 2])  # Verbindung bricht mittendrin ab
    assert ziel.read_text() == '{"alt": true}'


def test_ac6_schutz_vollstaendige_kopie_wird_eingesetzt(tmp_path):
    befehl, text = _zielbefehl_und_text()
    ziel = tmp_path / ".openspec" / "dirigent" / "lagebild.json"
    ziel.parent.mkdir(parents=True)
    ziel.write_text('{"alt": true}')
    res = _ziel(tmp_path, befehl, text)
    assert res.returncode == 0, res.stderr
    assert json.loads(ziel.read_text())["zeitpunkt"] == JETZT


# --- AC-7 (F021) ------------------------------------------------------------

def test_ac7_nur_fremder_vorgaenger_gehoert_zu_keinem_vorhaben(tmp_path, monkeypatch):
    import dirigent
    monkeypatch.setattr(dirigent, "_extern_offen", lambda gh, root, ref, n, dl: True)
    dd, ordner, lage, _ = _welt(tmp_path, monkeypatch,
                                {41: "open", 42: "open", 99: "open", 100: "open"},
                                texte={41: "wartet auf repo-gamma#99\nwartet auf repo-zeta#7"})
    kette = dd.auftrag_add(REPO, ["#41", "#42"])
    dd.auftrag_add("repo-gamma", ["#99", "#100"])
    dd.run(jetzt=JETZT)
    z = _zeile(_vorhaben(ordner, kette["schluessel"]), 41)
    assert z["zustand"] == "haengt_fest"
    assert sorted(z["wartet_auf"]) == ["repo-gamma#99", "repo-zeta#7"]  # bleibt vollstaendig
    zeilen = [t for t in _lage(ordner, tmp_path).splitlines() if t.startswith("  ") and " #41 " in t]
    assert len(zeilen) == 1, zeilen
    assert "gehört zu keinem Vorhaben" in zeilen[0], zeilen[0]
    genannt = zeilen[0].split("gehört zu keinem Vorhaben")[0]
    assert "repo-zeta#7" in genannt and "repo-gamma#99" not in genannt, zeilen[0]
