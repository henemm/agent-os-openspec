"""Dirigent-Abbau 5/6 (#1618): Lagebild und Label `openspec.dirigent` aus Ticket-Spalte, Leiste „Projekte“ und Cockpit.

Spec: docs/specs/fast/dirigent-abbau-5-1618.md (AC-1 bis AC-6; AC-7 ist Suite, Handabnahme und Release).

Reine Funktionen (`gliedern`, `beauftragt`) laufen ueber node wie in den bestehenden Herdr-App-Tests; der Rest ist
Quelltext-Pruefung. Solange `lagebild.js` noch existiert, legen die Hilfen sie daneben, damit die Tests am heutigen
Stand an der Assertion scheitern und nicht am Import.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "core" / "herdr-app"
SCRIPTS = ROOT / "scripts"
TICKETS, PROJEKTE, COCKPIT = CORE / "openspec-tickets", CORE / "openspec-projekte", CORE / "openspec-cockpit"
LAGEBILD_JS = TICKETS / "lagebild.js"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
MIN = 60_000
JETZT = 100 * 24 * 60 * MIN
HOME = "/Users/erika"
DEV = HOME + "/Developer"
RECHNERLISTE = ".openspec/dirigent/rechner.json"
EINRICHTE_SKRIPTE = ("herdr_app_leiste.py", "herdr_app_projekte.py", "herdr_app_cockpit.py")


def quelltexte(*ordner):
    """{relativer Pfad: Text} aller Textdateien unter den Ordnern (ohne __pycache__)."""
    erg = {}
    for o in ordner:
        for p in sorted(o.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and p.suffix in {".js", ".py", ".json", ".sh", ".md", ".mjs"}:
                erg[str(p.relative_to(ROOT))] = p.read_text(encoding="utf-8", errors="replace")
    return erg


def lies(pfad):
    return pfad.read_text(encoding="utf-8")


def node_lauf(ordner, skript, daten):
    (ordner / "lauf.mjs").write_text(skript, encoding="utf-8")
    r = subprocess.run([NODE, str(ordner / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                       timeout=30, env=dict(os.environ, TZ="UTC"))
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def skript_modul(name):
    """Einrichte-Skript per Dateipfad laden (sein eigener sys.path-Eintrag findet die Nachbarmodule)."""
    spec = importlib.util.spec_from_file_location(f"_t1618_{name}", SCRIPTS / f"{name}.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


# --- AC-1: lagebild.js und Lagebild-Pfad sind weg ---------------------------------------------------

def test_ac1_lagebild_js_existiert_nicht():
    # GIVEN der Mod-Ordner der Ticket-Spalte  WHEN man nach lagebild.js sucht  THEN gibt es die Datei nicht
    assert not LAGEBILD_JS.exists(), f"{LAGEBILD_JS.relative_to(ROOT)} existiert noch"


@pytest.mark.parametrize("muster", ["lagebild.js", "LAGEBILD", "dirigent/lagebild.json"])
def test_ac1_kein_lagebild_im_quelltext(muster):
    # GIVEN alle Quelltexte unter core/herdr-app und scripts
    texte = quelltexte(CORE, SCRIPTS)
    # WHEN man nach dem Muster sucht
    treffer = sorted(pfad for pfad, text in texte.items() if muster in text)
    # THEN kommt es nirgends vor
    assert treffer == [], f"„{muster}“ steht noch in: {treffer}"


def test_ac1_ordnername_dirigent_bleibt():
    # GIVEN die Leiste „Projekte“ und das Cockpit  THEN lesen sie die Rechnerliste weiter unter .openspec/dirigent/
    for main in (PROJEKTE / "main.js", COCKPIT / "main.js"):
        assert RECHNERLISTE in lies(main), f"{main.relative_to(ROOT)} nennt {RECHNERLISTE} nicht als Standard"


# --- AC-2: Ticket-Spalte ohne Lagebild und ohne Einklappen ------------------------------------------

def test_ac2_main_js_liest_kein_lagebild():
    # GIVEN main.js der Ticket-Spalte
    main = lies(TICKETS / "main.js")
    # THEN importiert sie lagebild.js nicht, liest keine Datei und zeichnet keinen Lagebild-Abschnitt
    assert "./lagebild.js" not in main, "main.js importiert noch ./lagebild.js"
    assert "readTextFile(" not in main, "main.js liest noch eine Datei (Lagebild des Dirigenten)"
    assert not re.search(r"lagebild", main, re.IGNORECASE), "main.js nennt noch das Lagebild"


def test_ac2_kein_einklappen_der_karten():
    # GIVEN Modell und main.js der Ticket-Spalte
    modell, main = lies(TICKETS / "modell.js"), lies(TICKETS / "main.js")
    # THEN gibt es weder teile() noch fokusKarte() noch die Zeile „N weitere Sitzungen“
    for name in ("teile", "fokusKarte"):
        assert not re.search(rf"export function {name}\b", modell), f"modell.js exportiert noch {name}()"
        assert not re.search(rf"\b{name}\b", main), f"main.js nutzt noch {name}"
    assert "weitere Sitzungen" not in modell + main, "„weitere Sitzungen“ steht noch in der Ticket-Spalte"


def test_ac2_gruppen_und_auswahl_bleiben():
    # Sicherung des Unveraenderten (heute schon gruen): Gruppen und Auswahl der Leiste bleiben erhalten
    modell, main = lies(TICKETS / "modell.js"), lies(TICKETS / "main.js")
    assert re.search(r"export function gruppen\b", modell) and re.search(r"export function nachAuswahl\b", modell)
    assert "nachAuswahl(gruppen(" in main


# --- AC-3: gliedern ohne Lagebild --------------------------------------------------------------------

def sitzung(adresse, status="idle", seit=5, cwd=DEV + "/projekt-a", **labels):
    agent = {"address": adresse, "pane": "p-" + adresse, "app": "claude-code", "status": status,
             "title": "Titel " + adresse, "since": None if seit is None else JETZT - seit * MIN, "focused": False,
             "pane_name": None, "tab": "tab-" + adresse, "tab_name": "1", "space": "s", "space_name": "Raum " + adresse}
    terminal = {"address": adresse, "parent": None, "cwd": cwd, "state": "live",
                "labels": {"openspec." + k: v for k, v in labels.items()}}
    return {"agent": agent, "terminal": terminal}


def gliedern(tmp_path, *sitzungen, rechner=None):
    """gliedern(sitzungen, rechnerJson, home, jetzt, repoVon) aus openspec-projekte/modell.js."""
    shutil.copy(PROJEKTE / "modell.js", tmp_path / "modell.js")
    if LAGEBILD_JS.exists():  # nur bis GREEN: heute scheitert der Test an der Assertion, nicht am Import
        shutil.copy(LAGEBILD_JS, tmp_path / "lagebild.js")
    skript = ("import fs from 'node:fs'; import { gliedern } from './modell.js';\n"
              "const e = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
              "console.log(JSON.stringify(gliedern(e.sitzungen, e.rechner, e.home, e.jetzt, () => null)));\n")
    return node_lauf(tmp_path, skript, {"sitzungen": list(sitzungen),
                                        "rechner": None if rechner is None else json.dumps(rechner),
                                        "home": HOME, "jetzt": JETZT})


def test_ac3_modell_importiert_kein_lagebild():
    # GIVEN modell.js der Leiste „Projekte“  THEN importiert es ./lagebild.js nicht und gliedert ohne Lagebild-Parameter
    modell = lies(PROJEKTE / "modell.js")
    assert "./lagebild.js" not in modell, "openspec-projekte/modell.js importiert noch ./lagebild.js"
    assert re.search(r"export function gliedern\(sitzungen, rechnerJson, home, ", modell), \
        "gliedern() hat nicht die Signatur (sitzungen, rechnerJson, home, jetzt, repoVon)"


@braucht_node
def test_ac3_leitstand_zuerst_dann_wartendes_vor_laufendem(tmp_path):
    # GIVEN Sitzungen eines Projekts: laufend, wartend, Leitstand, an zwei verschiedenen Tickets
    erg = gliedern(tmp_path,
                   sitzung("t1", status="working", seit=9, ticket="12"),
                   sitzung("t2", status="blocked", seit=2, ticket="22"),
                   sitzung("t3", status="idle", seit=1, rolle="leitstand"))
    # WHEN gliedern mit (sitzungen, rechnerJson, home, jetzt, repoVon) laeuft
    namen = [p["name"] for p in erg]
    # THEN steht das Projekt aus dem Ordner unter home, Leitstand zuerst, dann Wartendes vor Laufendem
    assert namen == ["projekt-a"], f"Projekte {namen}: home wird nicht als dritter Parameter gelesen"
    eintraege = erg[0]["eintraege"]
    assert [e.get("address") for e in eintraege] == ["t3", "t2", "t1"], eintraege
    assert erg[0]["anzahl"] == 3


@braucht_node
def test_ac3_keine_epic_zeilen(tmp_path):
    # GIVEN Sitzungen zweier Projekte mit Tickets
    erg = gliedern(tmp_path,
                   sitzung("t1", status="working", ticket="11"),
                   sitzung("t2", status="blocked", ticket="21"),
                   sitzung("t3", cwd=DEV + "/projekt-b", ticket="31"))
    # THEN gibt es nur Sitzungszeilen, keine der Art epic oder ohne-epic
    arten = {e["art"] for p in erg for e in p["eintraege"]}
    assert arten == {"sitzung"}, f"Arten {arten}"
    assert [p["name"] for p in erg] == ["projekt-a", "projekt-b"]


def test_ac3_main_js_ruft_gliedern_ohne_lagebild():
    # GIVEN main.js der Leiste „Projekte“  THEN laedt sie kein Lagebild und uebergibt keins an gliedern()
    main = lies(PROJEKTE / "main.js")
    assert not re.search(r"lagebild", main, re.IGNORECASE), "openspec-projekte/main.js nennt noch das Lagebild"
    assert re.search(r"gliedern\([^;]*this\.rechnerJson, home\(\), Date\.now\(\)", main), \
        "gliedern() wird nicht als (sitzungen, rechnerJson, home, jetzt, repoVon) aufgerufen"


# --- AC-4: Cockpit beauftragt() nur Leitstand; Pfad der Rechnerliste --------------------------------

@pytest.fixture
def cockpit(tmp_path):
    for name, quelle in {"entscheidungen.js": COCKPIT / "entscheidungen.js", "modell.js": COCKPIT / "modell.js",
                         "backlog.js": COCKPIT / "backlog.js", "balken.js": COCKPIT / "balken.js",
                         "projekte.js": PROJEKTE / "modell.js"}.items():
        shutil.copy(quelle, tmp_path / name)
    if LAGEBILD_JS.exists():  # nur bis GREEN: heute scheitert der Test an der Assertion, nicht am Import
        shutil.copy(LAGEBILD_JS, tmp_path / "lagebild.js")

    def beauftragt(terminals):
        skript = ("import fs from 'node:fs'; import * as m from './modell.js';\n"
                  "console.log(JSON.stringify(m.beauftragt(JSON.parse(fs.readFileSync(0, 'utf8')))));\n")
        return node_lauf(tmp_path, skript, terminals)
    return beauftragt


def leitstand(stand, adresse="imac/t6s", projekt="shop"):
    return {"address": adresse, "state": "live",
            "labels": {"openspec.rolle": "leitstand", "openspec.stand": stand, "openspec.projekt": projekt}}


def dirigent(ziel, adresse="t9"):
    return {"address": adresse, "state": "live", "labels": {"openspec.dirigent": ziel}}


@braucht_node
def test_ac4_dirigent_label_ergibt_keinen_eintrag(cockpit):
    # GIVEN ein lebendes Terminal nur mit Label openspec.dirigent  WHEN beauftragt()  THEN kein Eintrag
    assert cockpit([dirigent("shop#30")]) == []


@braucht_node
def test_ac4_nur_leitstand_zaehlt(cockpit):
    # GIVEN Leitstand und Dirigent-Terminal nebeneinander
    erg = cockpit([leitstand("20"), dirigent("wetter#70"), leitstand("10, 11", adresse="t3")])
    # THEN zaehlen nur die Nummern des Leitstands
    assert sorted(x["nr"] for x in erg) == ["10", "11", "20"], erg


@braucht_node
def test_ac4_leitstand_bleibt(cockpit):
    # Sicherung des Unveraenderten (heute schon gruen): Leitstand mit Rolle + Stand wird weiter gezaehlt
    erg = cockpit([leitstand("20")])
    assert [(x["nr"], x["projekt"]) for x in erg] == [("20", "shop")]


def test_ac4_cockpit_modell_liest_kein_dirigent_label():
    # GIVEN modell.js des Cockpits  THEN wertet es das Label openspec.dirigent nicht mehr aus
    assert "openspec.dirigent" not in lies(COCKPIT / "modell.js")


@pytest.mark.parametrize("main", [COCKPIT / "main.js", PROJEKTE / "main.js"], ids=["cockpit", "projekte"])
def test_ac4_rechnerliste_standard_direkt(main):
    # GIVEN main.js von Cockpit und Leiste „Projekte“
    text = lies(main)
    # THEN ist der Standard direkt die Rechnerliste, kein Lagebild-Pfad, und ein alter Pfad endet bei rechner.json
    assert "dirigent/lagebild.json" not in text, f"{main.relative_to(ROOT)} leitet die Rechnerliste noch vom Lagebild ab"
    assert RECHNERLISTE in text, f"{main.relative_to(ROOT)} nennt {RECHNERLISTE} nicht als Standard"
    assert '"rechner.json")' in text, f"{main.relative_to(ROOT)} fuehrt einen gespeicherten Pfad nicht auf rechner.json"


def test_ac4_einrichten_traegt_rechnerliste_ein(tmp_path, monkeypatch):
    # GIVEN keine Ticket-Spalte installiert (leerer App-Ordner)
    projekte = skript_modul("herdr_app_projekte")
    monkeypatch.setattr(projekte, "HOME", tmp_path)
    # WHEN die Leiste „Projekte“ ihren Dirigent-Ort bestimmt
    ort = projekte.dirigent()
    # THEN steht dort der Pfad der Rechnerliste statt des Lagebilds
    assert ort == {"rechner": None, "pfad": RECHNERLISTE}, ort


def test_ac4_ticket_spalte_traegt_rechnerliste_ein():
    # GIVEN das Einrichte-Skript der Ticket-Spalte  THEN traegt es den Rechnerlisten-Pfad ein
    assert RECHNERLISTE in lies(SCRIPTS / "herdr_app_leiste.py"), "herdr_app_leiste.py traegt rechner.json nicht ein"


# --- AC-5: Einrichte-Skripte kopieren kein lagebild.js ----------------------------------------------

@pytest.mark.parametrize("skript", EINRICHTE_SKRIPTE)
def test_ac5_skript_kopiert_kein_lagebild(skript):
    # GIVEN das Einrichte-Skript  THEN nennt es lagebild.js nicht (kopiert die Datei also nicht in den Mod-Ordner)
    text = lies(SCRIPTS / skript)
    assert "lagebild.js" not in text and "LAGEBILD_JS" not in text, f"{skript} kopiert noch lagebild.js"


def test_ac5_dateilisten_ohne_lagebild():
    # GIVEN die Dateilisten, die Ticket-Spalte und Cockpit in ihren Mod-Ordner schreiben
    leiste, cockpit = skript_modul("herdr_app_leiste"), skript_modul("herdr_app_cockpit")
    # THEN fehlt lagebild.js darin
    assert "lagebild.js" not in leiste.DATEIEN, leiste.DATEIEN
    assert "lagebild.js" not in cockpit.DATEIEN, sorted(cockpit.DATEIEN)
    assert not hasattr(skript_modul("herdr_app_projekte"), "LAGEBILD_JS")


# --- AC-6: Anleitung ---------------------------------------------------------------------------------

def test_ac6_bedienung_ohne_lagebild_epic_gruppen_und_dirigent_label():
    # GIVEN docs/bedienung.md
    text = lies(ROOT / "docs" / "bedienung.md")
    # THEN beschreibt sie keinen Lagebild-Abschnitt, keine Epic-Gruppen der Leiste und kein Dirigent-Label
    assert "LAGEBILD" not in text and "Lagebild in der Ticket-Spalte" not in text, "Lagebild-Abschnitt beschrieben"
    assert "Epic #N · x/y" not in text, "Epic-Gruppierung der Leiste „Projekte“ beschrieben"
    assert "openspec.dirigent" not in text and "Leitstand oder Dirigent des Epics" not in text, \
        "Dirigent als Auftraggeber im Cockpit beschrieben"


def test_ac6_architektur_ohne_lagebild_js():
    # GIVEN docs/architektur.md  THEN nennt sie lagebild.js nicht mehr
    assert "lagebild.js" not in lies(ROOT / "docs" / "architektur.md")
