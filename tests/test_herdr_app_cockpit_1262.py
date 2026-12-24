"""#1262: Tabelle „Auslastung der Rechner“ im Cockpit. Logik über node; nur erfundene Daten."""
import json
import os
import shutil
import subprocess

import pytest

from test_herdr_app_cockpit_1229 import CORE, JETZT, MIN, NODE, SKRIPT, braucht_node, sitzung


@pytest.fixture
def jsa(tmp_path):
    for name, quelle in {"auslastung.js": "openspec-cockpit/auslastung.js", "modell.js": "openspec-cockpit/modell.js",
                         "entscheidungen.js": "openspec-cockpit/entscheidungen.js", "backlog.js": "openspec-cockpit/backlog.js",
                         "balken.js": "openspec-cockpit/balken.js", "projekte.js": "openspec-projekte/modell.js",
                         "lagebild.js": "openspec-tickets/lagebild.js"}.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as a from './auslastung.js'; import * as m from './modell.js';\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def r(plaetze, load=1.0, kerne=4, druck="normal", erreichbar=True, sperre=False):
    return {"plaetze": plaetze, "prozent": round(load / kerne * 100) if erreichbar else None, "load": load if erreichbar else None,
            "kerne": kerne if erreichbar else None, "druck": druck if erreichbar else None, "erreichbar": erreichbar, "sperre": sperre}


def s(rechner, status):
    return {**sitzung(adresse=f"{rechner}{status}", status=status), "rechner": rechner}


ZEILEN = "return a.zeilen(d.m, d.s, jetzt, d.l ?? {});"


@braucht_node
class TestZeilen:
    def test_zaehlt_sitzungen_und_zustaende(self, jsa):  # AC-3
        m = {"eigener": "Alpha", "rechner": {"Alpha": r(8), "Beta": r(2), "Gamma": r(4, load=5, sperre=True), "Delta": r(4)}}
        sit = [s("Alpha", "working"), s("Alpha", "working"), s("dieser Mac", "blocked"), s("Beta", "working"), s("Beta", "working"), s("Beta", "idle"), s("Beta", "idle"),
               s("Gamma", "working"), s("Delta", "working")]
        z = {x["name"]: x for x in jsa(ZEILEN, m=m, s=sit)}
        assert (z["Alpha"]["belegt"], z["Alpha"]["arbeiten"], z["Alpha"]["wartet"], z["Alpha"]["ruht"]) == (2, 2, 1, 0)  # „dieser Mac“ = eigener
        assert z["Alpha"]["zustand"] == "frei"
        assert (z["Beta"]["zustand"], z["Beta"]["ruht"], z["Beta"]["hinweis"]) == ("voll", 2, "2 ruhen zusätzlich")
        assert (z["Gamma"]["zustand"], z["Gamma"]["hinweis"]) == ("ausgelastet", "Prozessor über Grenze")  # vor „voll“
        assert z["Delta"]["zustand"] == "frei" and z["Delta"]["hinweis"] == ""

    def test_speicher_kritisch_text(self, jsa):
        m = {"eigener": "Alpha", "rechner": {"Alpha": r(4, druck="kritisch", sperre=True)}}
        [x] = jsa(ZEILEN, m=m, s=[])
        assert (x["zustand"], x["hinweis"]) == ("ausgelastet", "Speicher kritisch")

    def test_voll_ohne_ruhende_ohne_hinweis(self, jsa):
        m = {"eigener": "Alpha", "rechner": {"Alpha": r(1)}}
        [x] = jsa(ZEILEN, m=m, s=[s("Alpha", "working")])
        assert (x["zustand"], x["hinweis"]) == ("voll", "")

    def test_nicht_erreichbar_mit_letztem_stand(self, jsa):  # AC-4
        m = {"eigener": "Alpha", "rechner": {"Alpha": r(4), "Beta": r(4, erreichbar=False)}}
        l = {"Beta": {"zeit": JETZT - 14 * MIN, "stand": r(4, load=2, kerne=4)}}
        z = {x["name"]: x for x in jsa(ZEILEN, m=m, s=[], l=l)}
        assert (z["Beta"]["zustand"], z["Beta"]["alterMin"], z["Beta"]["prozent"]) == ("aus", 14, 50)
        assert z["Beta"]["hinweis"] == "nicht erreichbar, letzter Stand vor 14 Min."

    def test_nicht_erreichbar_ohne_letzten_stand(self, jsa):
        [x] = jsa(ZEILEN, m={"eigener": "A", "rechner": {"A": r(4, erreichbar=False)}}, s=[])
        assert x["zustand"] == "aus" and x["prozent"] is None and x["hinweis"] == "nicht erreichbar"

    def test_merken_behaelt_nur_erreichbare(self, jsa):
        m = {"eigener": "A", "rechner": {"A": r(4), "B": r(4, erreichbar=False)}}
        l = jsa("return a.merken(d.l, d.m, jetzt);", m=m, l={"B": {"zeit": 5, "stand": r(4)}})
        assert l["A"]["zeit"] == JETZT and l["B"]["zeit"] == 5

    def test_kaputte_messung_gibt_keine_zeilen(self, jsa):  # AC-5
        assert jsa("return [a.zeilen(null, [], jetzt, {}), a.zeilen({}, [], jetzt, {}), a.zeilen('x', null, jetzt, null)];") == [[], [], []]

    def test_rechner_filter_findet_sitzungen(self, jsa):
        p = [{"sitzungen": [{"rechner": "dieser Mac"}], "wartet": [], "laeuft": [], "heute": [], "epics": []},
             {"sitzungen": [{"rechner": "Beta"}], "wartet": [], "laeuft": [], "heute": [], "epics": []}]
        assert len(jsa("return m.gefiltert(d.p, 'rechner:Alpha|dieser Mac');", p=p)) == 1


def test_installation_traegt_pfad_und_datei(tmp_path):  # AC-5/AC-6
    text = SKRIPT.read_text(encoding="utf-8")
    assert '"auslastung.js"' in text and "dirigent_auslastung.py" in text


def test_main_js_bindet_nur_ein():  # AC-6
    main = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    assert 'from "./auslastung.js"' in main and "Auslastung der Rechner · gemessen vor" in main
    assert "dirigent_auslastung" not in main  # Pfad kommt aus installation.json
    leiste = (CORE / "openspec-cockpit/leiste.js").read_text(encoding="utf-8")
    assert "bild.rechner.map" not in main and "Es arbeiten:" in leiste  # #1334: die Zahlen je Rechner stehen immer in der Leiste „Jetzt gerade“


def test_messung_blockiert_nachladen_nicht():  # F003: eigener spawn mit Wiedereintrittsschutz
    main = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    assert "this.messt" in main and "auslastungMessen(cx)" in main
