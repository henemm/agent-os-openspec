"""Ansicht „Produkte“ in der Ticket-Spalte (#1137): Produkt -> Epic -> Sitzungen, reine Funktionen ueber node."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from test_herdr_app_ticketspalte_1117 import MOD, SKRIPT, app, stand  # noqa: F401
from test_herdr_app_lagebild_1118 import JETZT, NODE, T0, braucht_node, datei, epic, zeile

MIN = 60_000


def modul(ausdruck, **e):
    """Wertet `ausdruck` in einer Kopie des Mod-Ordners aus; `m` = produkte.js, `l` = lagebild.js."""
    with tempfile.TemporaryDirectory() as tmp:
        kopie = shutil.copytree(MOD, Path(tmp) / "openspec-tickets")
        (kopie / "auswertung.mjs").write_text(
            "import * as m from './produkte.js'; import * as l from './lagebild.js'; import fs from 'node:fs';\n"
            "const e = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            f"console.log(JSON.stringify((() => {{ {ausdruck} }})() ?? null));\n", encoding="utf-8")
        lauf = subprocess.run([NODE, str(kopie / "auswertung.mjs")], input=json.dumps(e), capture_output=True,
                              text=True, timeout=30, cwd=kopie, env=dict(os.environ, TZ="UTC"))
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def produkte(daten, karten, fehler=None, jetzt=JETZT):
    return modul("return m.produkte(e.stand, e.karten, e.jetzt);",
                 stand={"daten": daten, "fehler": fehler}, karten=karten, jetzt=jetzt)


def karte(address, nr="", projekt="kassenbuch", id="claude", titel=None, zusatz=""):
    """Karte wie aus modell.js (nur die Felder, die die Ansicht braucht)."""
    return {"id": id, "address": address, "pane": "p-" + address, "focused": False, "nr": nr,
            "titel": titel if titel is not None else f"Aufgabe {address}", "dauer": "3m", "projekt": projekt,
            "phase": 0, "zusatz": zusatz, "schritt": "", "symbol": id}


def namen(erg):
    return [p["name"] for p in erg["produkte"]]


def produkt(erg, name):
    treffer = [p for p in erg["produkte"] if p["name"] == name]
    assert len(treffer) == 1, (name, namen(erg))
    return treffer[0]


def adressen(karten):
    return [k["address"] for k in karten]


def zwei_repos():
    return datei(
        epic(200, zeile(213, "arbeitet"), zeile(214, "fertig"), zeile(215, "fertig"), zeile(216, "wartet"),
             zeile(217, "als_naechstes"), zeile(218, "fertig"), titel="Belege"),
        epic(5, zeile(6, "arbeitet", repo="wetter"), zeile(7, "fertig", repo="wetter"), repo="wetter",
             titel="Radar"),
    )


# --- AC-1 / AC-2: Gruppierung ---------------------------------------------------

@braucht_node
def test_gruppierung_produkt_epic_karten_zwei_repos():
    karten = [karte("k1", "213"), karte("k2", "6", projekt="wetter"), karte("k3", "200"),
              karte("k4", "217")]
    erg = produkte(zwei_repos(), karten)
    assert sorted(namen(erg)) == ["kassenbuch", "wetter"]
    kb = produkt(erg, "kassenbuch")
    assert [ep["nr"] for ep in kb["epics"]] == ["#200"]
    ep = kb["epics"][0]
    assert (ep["titel"], ep["fortschritt"]) == ("Belege", "3 von 6 fertig")
    assert adressen(ep["karten"]) == ["k1", "k3", "k4"], "Zeilen des Epics und das Epic selbst, Reihenfolge bleibt"
    assert kb["karten"] == [], "keine Karte ohne Epic"
    we = produkt(erg, "wetter")
    assert [(e["nr"], e["titel"], e["fortschritt"]) for e in we["epics"]] == [("#5", "Radar", "1 von 2 fertig")]
    assert adressen(we["epics"][0]["karten"]) == ["k2"]
    assert erg["meldungen"] == [] and erg["blass"] is False
    assert isinstance(erg["kopf"], str)


@braucht_node
def test_produkt_ist_repo_des_epics():
    """Zeile aus kassenbuch in einem Epic von wetter: die Karte steht unter wetter."""
    daten = datei(epic(9, zeile(41, "arbeitet", repo="kassenbuch"), repo="wetter"))
    erg = produkte(daten, [karte("k1", "41", projekt="kassenbuch")])
    assert namen(erg) == ["wetter"]
    assert adressen(produkt(erg, "wetter")["epics"][0]["karten"]) == ["k1"]


@braucht_node
def test_sitzung_ohne_epic_direkt_unter_produkt_und_ohne_produkt():
    karten = [karte("einzel", "58"), karte("gespraech", "", titel="Gespräch"),
              karte("fremd", "300", projekt="wetter"), karte("leer", "1", projekt=""),
              karte("nichts", "", projekt=None), karte("epic", "213")]
    erg = produkte(zwei_repos(), karten)
    kb = produkt(erg, "kassenbuch")
    assert adressen(kb["karten"]) == ["einzel", "gespraech"]
    assert adressen(kb["epics"][0]["karten"]) == ["epic"]
    we = produkt(erg, "wetter")
    assert adressen(we["karten"]) == ["fremd"], "Epic fehlt in der Datei: direkt unter dem Ordner"
    assert adressen(produkt(erg, "Ohne Produkt")["karten"]) == ["leer", "nichts"]
    assert produkt(erg, "Ohne Produkt")["epics"] == []


@braucht_node
def test_nur_art_epic_zaehlt():
    daten = datei(epic(200, zeile(213), art="kette", titel="Kette"), epic(300, zeile(301), titel="Echt"))
    erg = produkte(daten, [karte("k1", "213")])
    kb = produkt(erg, "kassenbuch")
    assert [e["nr"] for e in kb["epics"]] == ["#300"]
    assert adressen(kb["karten"]) == ["k1"]


# --- AC-3: Epic ohne Sitzung, Wartezahl, Ausfall --------------------------------

@braucht_node
def test_epic_ohne_sitzung_mit_fortschritt_wartezahl_und_ausfall():
    daten = datei(
        epic(200, zeile(1, "wartet_auf_po"), zeile(2, "wartet_auf_po"), zeile(3, "fertig"), titel="A"),
        epic(300, zeile(4, "wartet_auf_po"), zeile(5, "arbeitet"), titel="B"),
        epic(400, zeile(6, "arbeitet"), ausfall=True, titel="C"),
        epic(500, titel="D"),
    )
    erg = produkte(daten, [])
    epics = {e["nr"]: e for e in produkt(erg, "kassenbuch")["epics"]}
    assert set(epics) == {"#200", "#300", "#400", "#500"}
    a, b, c, d = (epics[n] for n in ("#200", "#300", "#400", "#500"))
    assert (a["fortschritt"], a["wartetAufPo"], a["hinweis"], a["wartet"]) == ("1 von 3 fertig", 2, "2 warten auf dich", True)
    assert (b["wartetAufPo"], b["hinweis"]) == (1, "1 wartet auf dich")
    assert (c["wartetAufPo"], c["hinweis"], c["ausfall"], c["wartet"]) == (0, "", "Ausfall", False)
    assert a["ausfall"] == "" and d["ausfall"] == ""
    assert (d["fortschritt"], d["karten"]) == ("0 von 0 fertig", [])
    assert all(e["karten"] == [] for e in epics.values())


# --- AC-4: Reihenfolge ----------------------------------------------------------

@braucht_node
def test_reihenfolge_wartendes_zuerst_dann_name_und_nummer():
    daten = datei(
        epic(200, zeile(201), titel="x"), epic(30, zeile(31), titel="y"), epic(1000, zeile(1001), titel="z"),
        epic(7, zeile(8), repo="wetter"), epic(9, zeile(10, "wartet_auf_po", repo="wetter"), repo="wetter"),
        epic(1, zeile(2), repo="agenda"),
    )
    erg = produkte(daten, [])
    assert namen(erg) == ["wetter", "agenda", "kassenbuch"]
    assert [p["wartet"] for p in erg["produkte"]] == [True, False, False]
    assert [e["nr"] for e in produkt(erg, "wetter")["epics"]] == ["#9", "#7"]
    assert [e["nr"] for e in produkt(erg, "kassenbuch")["epics"]] == ["#30", "#200", "#1000"], "numerisch"
    # Sitzung mit Rückfrage/Freigabe (id "du") hebt Epic und Produkt nach vorn
    erg = produkte(daten, [karte("k", "1001", id="du", zusatz="Rückfrage")])
    assert namen(erg) == ["kassenbuch", "wetter", "agenda"]
    kb = produkt(erg, "kassenbuch")
    assert kb["wartet"] is True and [e["nr"] for e in kb["epics"]] == ["#1000", "#30", "#200"]
    assert kb["epics"][0]["wartet"] is True
    # Einzelsitzung, die auf den PO wartet, hebt ihr Produkt
    erg = produkte(daten, [karte("z", "", projekt="agenda", id="du")])
    assert namen(erg)[:2] == ["agenda", "wetter"] and produkt(erg, "agenda")["wartet"] is True


@braucht_node
def test_reihenfolge_stabil_und_deterministisch():
    daten = datei(epic(200, zeile(213), zeile(214)), epic(5, zeile(6), repo="wetter"))
    karten = [karte("a", "213"), karte("b", "58"), karte("c", "214"), karte("d", "")]
    erg = produkte(daten, karten)
    assert produkte(daten, karten) == erg
    kb = produkt(erg, "kassenbuch")
    assert adressen(kb["epics"][0]["karten"]) == ["a", "c"] and adressen(kb["karten"]) == ["b", "d"]
    gedreht = produkte(datei(*reversed(daten["vorhaben"])), karten)
    assert [(p["name"], [e["nr"] for e in p["epics"]]) for p in gedreht["produkte"]] == \
        [(p["name"], [e["nr"] for e in p["epics"]]) for p in erg["produkte"]]


# --- AC-5: Datei fehlt, unlesbar, veraltet, weg -----------------------------------

@braucht_node
def test_fehlt_und_unlesbar_ohne_epic_ebene_alle_karten_nach_produkt():
    karten = [karte("k1", "213"), karte("k2", "6", projekt="wetter"), karte("k3", "", projekt="")]
    for daten, fehler, meldung in ((None, "fehlt", "Kein Lagebild vorhanden"),
                                   (None, "unlesbar", "Lagebild nicht lesbar"),
                                   (zwei_repos(), "fehlt", "Kein Lagebild vorhanden"),
                                   (zwei_repos(), "unlesbar", "Lagebild nicht lesbar")):
        erg = produkte(daten, karten, fehler=fehler)
        assert erg["meldungen"] == [meldung], fehler
        assert sorted(namen(erg)) == ["Ohne Produkt", "kassenbuch", "wetter"]
        assert all(p["epics"] == [] for p in erg["produkte"]), "keine Epic-Ebene"
        assert adressen(produkt(erg, "kassenbuch")["karten"]) == ["k1"]
        assert adressen(produkt(erg, "wetter")["karten"]) == ["k2"]
        assert adressen(produkt(erg, "Ohne Produkt")["karten"]) == ["k3"]


@braucht_node
def test_meldungen_veraltet_dienst_steht_und_weg_wie_lagebild():
    gut = zwei_repos()
    for sekunden, meldungen in ((5 * 60 + 59, []), (6 * 60, ["VERALTET, Stand vor 6 Min"]),
                                (15 * 60, ["Dienst steht, Stand vor 15 Min"])):
        erg = produkte(gut, [karte("k1", "213")], jetzt=JETZT + sekunden * 1000)
        assert erg["meldungen"] == meldungen, sekunden
        assert erg["blass"] == bool(meldungen)
        assert [e["nr"] for e in produkt(erg, "kassenbuch")["epics"]] == ["#200"], "Epics bleiben sichtbar"
    erg = produkte(gut, [karte("k1", "213")], fehler="weg", jetzt=JETZT + 7 * MIN)
    assert erg["meldungen"] == ["Rechner des Dirigenten nicht erreichbar", "VERALTET, Stand vor 7 Min"]
    assert adressen(produkt(erg, "kassenbuch")["epics"][0]["karten"]) == ["k1"], "letzter Stand bleibt"
    erg = produkte(None, [karte("k1", "213")], fehler="weg")
    assert erg["meldungen"] == ["Rechner des Dirigenten nicht erreichbar"]
    assert adressen(produkt(erg, "kassenbuch")["karten"]) == ["k1"]


@braucht_node
def test_meldungen_gleich_wie_abschnitt():
    gut = zwei_repos()
    for daten, fehler, jetzt in ((None, "fehlt", JETZT), (None, "unlesbar", JETZT), (gut, "weg", JETZT + 20 * MIN),
                                 (gut, None, JETZT + 9 * MIN), (gut, None, JETZT)):
        e = {"stand": {"daten": daten, "fehler": fehler}, "jetzt": jetzt}
        erg = modul("const a = l.abschnitt(e.stand, null, e.jetzt), p = m.produkte(e.stand, [], e.jetzt);"
                    "return [a.meldungen, p.meldungen, a.blass, p.blass];", **e)
        assert erg[0] == erg[1] and erg[2] == erg[3], (fehler, jetzt)


@braucht_node
def test_kein_absturz_bei_muell():
    leer = {"daten": None, "fehler": None}
    for stand_, karten in ((None, None), (leer, None), (leer, []), (None, []), ({}, [])):
        erg = modul("return m.produkte(e.stand, e.karten, e.jetzt);", stand=stand_, karten=karten, jetzt=JETZT)
        assert erg["produkte"] == [] and isinstance(erg["meldungen"], list), (stand_, karten)
    daten = datei(None, 5, "x", [1], epic(100, zeilen="nein"), {"art": "epic", "schluessel": 7},
                  {"art": "epic"}, epic(200, None, "y", zeile(1), zeile(2, "fertig"), titel=None))
    erg = produkte(daten, [karte("k1", "1"), karte("k2", "", projekt=None, titel=None)])
    kb = produkt(erg, "kassenbuch")
    ep = [e for e in kb["epics"] if e["nr"] == "#200"]
    assert len(ep) == 1 and ep[0]["fortschritt"] == "1 von 2 fertig" and ep[0]["titel"] == ""
    assert adressen(ep[0]["karten"]) == ["k1"]
    assert [e for e in kb["epics"] if e["nr"] == "#100"][0]["fortschritt"] == "0 von 0 fertig"
    assert adressen(produkt(erg, "Ohne Produkt")["karten"]) == ["k2"]


# --- Wiederverwendung aus lagebild.js -------------------------------------------

@braucht_node
def test_lagebild_exportiert_alter_und_zeilenvon():
    erg = modul("return [typeof l.alter, typeof l.zeilenVon, l.alter({ zeitpunkt: e.t0 }, e.jetzt),"
                " l.zeilenVon({ zeilen: [null, 1, { n: 1 }] })];", t0=T0, jetzt=JETZT + 6 * MIN)
    assert erg == ["function", "function", "VERALTET, Stand vor 6 Min", [{"n": 1}]]


# --- AC-6: Umschalter, quelltextnah ------------------------------------------------

def test_main_umschalter_und_import():
    main = (MOD / "main.js").read_text(encoding="utf-8")
    assert re.search(r'^import \{[^}]*\bprodukte\b[^}]*\} from "\./produkte\.js";', main, re.M)
    assert '"Tickets"' in main and '"Produkte"' in main, "Umschalter am Kopf der Spalte"
    assert re.search(r"\bprodukte\(", main), "Ansicht Produkte wird berechnet"
    assert re.search(r"cx\.notify\(\)", main), "Umschalten zeichnet ohne Neustart neu"
    # „Tickets“ bleibt: Gruppen, weitere Sitzungen und Lagebild werden weiter gezeichnet
    for teil in ("teile(", "this.weitere(", "this.lagebild(", "abschnitt(", "this.gruppe("):
        assert teil in main, teil


def test_produkte_ohne_verbotene_aufrufe_und_mod_json_unveraendert():
    produkte_js = (MOD / "produkte.js").read_text(encoding="utf-8")
    quelle = "".join((MOD / n).read_text(encoding="utf-8")
                     for n in ("main.js", "modell.js", "lagebild.js", "produkte.js"))
    assert not re.search(r"\b(setAgentOrder|hc|exec|writeTextFile|fetch|setShared|readTextFile|run)\b", produkte_js)
    assert set(re.findall(r'\brun\("([^"]+)"', quelle)) == {"pane.focus"}
    assert not re.search(r"\b(setAgentOrder|hc|exec|writeTextFile|fetch|setShared)\b", quelle)
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle), "Farben nur aus theme()"
    importe = re.findall(r'^\s*import .* from "([^"]+)"', produkte_js, re.M)
    assert importe == ["./lagebild.js"], "reine Funktionen, nur lagebild.js"
    assert re.search(r"^export function produkte\(stand, karten, jetzt\)", produkte_js, re.M)
    assert (MOD / "mod.json").read_text(encoding="utf-8").strip() == '{ "place": "none" }'


def test_skript_installiert_produkte_js(app):  # noqa: F811
    lauf = subprocess.run([sys.executable, str(SKRIPT), "einrichten"], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stderr
    assert stand(app).get("mods/openspec-tickets/produkte.js") == (MOD / "produkte.js").read_bytes()
