"""Ansicht „Produkte“ in der Ticket-Spalte (#1137): Produkt -> Epic -> Sitzungen, Daten direkt aus GitHub (GraphQL)."""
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
from test_herdr_app_lagebild_1118 import JETZT, NODE, braucht_node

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


def gh_epic(repo, n, titel, total, completed, teile=()):
    return {"number": n, "title": titel, "repository": {"name": repo},
            "subIssuesSummary": {"total": total, "completed": completed},
            "subIssues": {"nodes": [{"number": t} for t in teile]}}


def gh(*epics):
    """Antworttext von `gh api graphql` (Suche nach offenen Epics)."""
    return json.dumps({"data": {"search": {"nodes": list(epics)}}})


def lies(text):
    return modul("return m.epicsAusAntwort(e.text);", text=text)


def produkte(epics, karten, fehler=False, jetzt=JETZT):
    return modul("return m.produkte(e.stand, e.karten, e.jetzt);",
                 stand={"epics": epics, "fehler": fehler}, karten=karten, jetzt=jetzt)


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
    return lies(gh(gh_epic("kassenbuch", 200, "Belege", 6, 3, teile=(213, 214, 215, 216, 217, 218)),
                   gh_epic("wetter", 5, "Radar", 2, 1, teile=(6, 7))))


# --- AC-1: GitHub-Antwort -> Epics je Produkt --------------------------------------

@braucht_node
def test_antwort_wird_zu_epics_mit_n_von_m_und_prozent():
    epics = zwei_repos()
    assert [(e["repo"], e["nr"], e["titel"], e["fortschritt"], e["prozent"]) for e in epics] == [
        ("kassenbuch", "#200", "Belege", "3 von 6", 50), ("wetter", "#5", "Radar", "1 von 2", 50)]
    assert lies(gh(gh_epic("a", 1, "x", 3, 1)))[0]["prozent"] == 33, "gerundet"


@braucht_node
def test_epic_ohne_teilaufgaben_hat_null_prozent():
    (e,) = lies(gh(gh_epic("kassenbuch", 7, "Leer", 0, 0)))
    assert (e["fortschritt"], e["prozent"]) == ("0 von 0", 0)


@braucht_node
def test_prozent_ist_auf_100_begrenzt():
    (e,) = lies(gh(gh_epic("kassenbuch", 8, "Mehr fertig als da", 2, 5)))
    assert (e["fortschritt"], e["prozent"]) == ("5 von 2", 100)


@braucht_node
def test_produkte_ohne_sitzung_erscheinen_mit_ihren_epics():
    erg = produkte(zwei_repos(), [])
    assert sorted(namen(erg)) == ["kassenbuch", "wetter"]
    assert [(e["nr"], e["fortschritt"], e["prozent"]) for e in produkt(erg, "wetter")["epics"]] == [("#5", "1 von 2", 50)]
    assert erg["meldungen"] == [] and erg["blass"] is False and isinstance(erg["kopf"], str)


# --- AC-2: Zuordnung der Karten -----------------------------------------------------

@braucht_node
def test_karte_unter_epic_ueber_epic_oder_teilaufgabe_nummer():
    karten = [karte("k1", "213"), karte("k2", "6", projekt="wetter"), karte("k3", "200"), karte("k4", "217")]
    erg = produkte(zwei_repos(), karten)
    assert adressen(produkt(erg, "kassenbuch")["epics"][0]["karten"]) == ["k1", "k3", "k4"]
    assert adressen(produkt(erg, "wetter")["epics"][0]["karten"]) == ["k2"]
    assert produkt(erg, "kassenbuch")["karten"] == []


@braucht_node
def test_gleiche_nummer_anderes_produkt_gehoert_nicht_dazu():
    erg = produkte(zwei_repos(), [karte("k1", "213", projekt="wetter")])
    assert adressen(produkt(erg, "wetter")["karten"]) == ["k1"]
    assert produkt(erg, "wetter")["epics"][0]["karten"] == []


@braucht_node
def test_einzelsitzung_unter_produkt_und_ohne_produkt():
    karten = [karte("einzel", "58"), karte("gespraech", "", titel="Gespräch"), karte("leer", "1", projekt=""),
              karte("nichts", "", projekt=None), karte("epic", "213")]
    erg = produkte(zwei_repos(), karten)
    assert adressen(produkt(erg, "kassenbuch")["karten"]) == ["einzel", "gespraech"]
    assert adressen(produkt(erg, "kassenbuch")["epics"][0]["karten"]) == ["epic"]
    assert adressen(produkt(erg, "Ohne Produkt")["karten"]) == ["leer", "nichts"]
    assert produkt(erg, "Ohne Produkt")["epics"] == []


# --- AC-3 / AC-4: wartend, Reihenfolge ---------------------------------------------

@braucht_node
def test_wartende_karte_markiert_epic_und_produkt_und_steht_zuerst():
    epics = lies(gh(gh_epic("kassenbuch", 200, "A", 2, 0, teile=(201,)), gh_epic("kassenbuch", 30, "B", 1, 0, teile=(31,)),
                    gh_epic("wetter", 9, "C", 1, 0, teile=(10,)), gh_epic("agenda", 1, "D", 1, 0)))
    erg = produkte(epics, [])
    assert namen(erg) == ["agenda", "kassenbuch", "wetter"] and [p["wartet"] for p in erg["produkte"]] == [False] * 3
    assert [e["nr"] for e in produkt(erg, "kassenbuch")["epics"]] == ["#30", "#200"], "numerisch"
    erg = produkte(epics, [karte("k", "201", id="du", zusatz="Rückfrage")])
    assert namen(erg) == ["kassenbuch", "agenda", "wetter"]
    kb = produkt(erg, "kassenbuch")
    assert kb["wartet"] is True and [(e["nr"], e["wartet"]) for e in kb["epics"]] == [("#200", True), ("#30", False)]
    erg = produkte(epics, [karte("z", "", projekt="wetter", id="du")])
    assert namen(erg)[0] == "wetter" and produkt(erg, "wetter")["wartet"] is True
    assert [e["wartet"] for e in produkt(erg, "wetter")["epics"]] == [False], "nur das Produkt wartet"


@braucht_node
def test_reihenfolge_stabil_und_deterministisch():
    epics = lies(gh(gh_epic("kassenbuch", 200, "x", 2, 0, teile=(213, 214)), gh_epic("wetter", 5, "y", 1, 0, teile=(6,))))
    karten = [karte("a", "213"), karte("b", "58"), karte("c", "214"), karte("d", "")]
    erg = produkte(epics, karten)
    assert produkte(epics, karten) == erg
    assert produkte(list(reversed(epics)), karten) == erg
    kb = produkt(erg, "kassenbuch")
    assert adressen(kb["epics"][0]["karten"]) == ["a", "c"] and adressen(kb["karten"]) == ["b", "d"]


# --- AC-5: laden, Fehler, unlesbar ---------------------------------------------------

@braucht_node
def test_unlesbare_antworten_ergeben_none():
    for text in (None, "", "kein json", "[]", "{}", json.dumps({"data": None}), json.dumps({"errors": [{}]}),
                 json.dumps({"data": {"search": {"nodes": "x"}}})):
        assert lies(text) is None, text


@braucht_node
def test_kaputte_knoten_werden_uebersprungen():
    text = gh(None, 5, "x", {"number": 1}, {"number": 2, "repository": {}}, gh_epic("kassenbuch", 3, None, 2, 1))
    (e,) = lies(text)
    assert (e["nr"], e["titel"], e["fortschritt"]) == ("#3", "", "1 von 2")


@braucht_node
def test_laedt_noch_und_nicht_erreichbar_zeigen_sitzungen_ohne_epic_ebene():
    karten = [karte("k1", "213"), karte("k2", "6", projekt="wetter"), karte("k3", "", projekt="")]
    for epics, fehler, meldung in ((None, False, "Epics werden geladen …"), (None, True, "GitHub nicht erreichbar")):
        erg = produkte(epics, karten, fehler=fehler)
        assert erg["meldungen"] == [meldung] and erg["blass"] is False
        assert sorted(namen(erg)) == ["Ohne Produkt", "kassenbuch", "wetter"]
        assert all(p["epics"] == [] for p in erg["produkte"])
        assert adressen(produkt(erg, "kassenbuch")["karten"]) == ["k1"]


@braucht_node
def test_fehler_nach_gutem_stand_zeigt_alten_stand_abgeblasst():
    erg = produkte(zwei_repos(), [karte("k1", "213")], fehler=True)
    assert erg["meldungen"] == ["GitHub nicht erreichbar"] and erg["blass"] is True
    assert adressen(produkt(erg, "kassenbuch")["epics"][0]["karten"]) == ["k1"]


@braucht_node
def test_kein_absturz_bei_muell():
    for stand_, karten in ((None, None), ({}, None), ({"epics": None}, []), ({"epics": "x"}, []), ({"epics": [1, None]}, [])):
        erg = modul("return m.produkte(e.stand, e.karten, e.jetzt);", stand=stand_, karten=karten, jetzt=JETZT)
        assert erg["produkte"] == [] and isinstance(erg["meldungen"], list), (stand_, karten)
    erg = produkte(zwei_repos(), [None, 5, "x", karte("k", "213")])
    assert adressen(produkt(erg, "kassenbuch")["epics"][0]["karten"]) == ["k"]


# --- Abruf (github.js) und Zeichnung (main.js), quelltextnah -----------------------

GH = MOD / "github.js"


def test_abruf_ist_eine_einzige_lesende_graphql_suche():
    quelle = GH.read_text(encoding="utf-8")
    assert re.search(r"\bexec\(", quelle) and len(re.findall(r"\bexec\(", quelle)) == 1
    assert "gh" in quelle and "graphql" in quelle
    assert "user:henemm label:epic state:open is:issue" in quelle
    for feld in ("number", "title", "repository", "name", "subIssuesSummary", "total", "completed", "subIssues"):
        assert feld in quelle, feld
    assert not re.search(r"\bmutation\b|--method|-X\s|\bPOST\b|\bwriteTextFile\b|\bfetch\b|\bsetShared\b|\bhc\b", quelle)


def test_main_ruft_abruf_nur_bei_sichtbarem_fenster_und_nie_im_check():
    main = (MOD / "main.js").read_text(encoding="utf-8")
    assert re.search(r'^import \{[^}]*\}\s*from "\./github\.js";', main, re.M)
    assert re.search(r"cx\.timer\.every\(60000", main), "alle 60 s"
    assert "checking()" in main and "window()?.visible" in main
    assert "lagebild.json" not in (MOD / "produkte.js").read_text(encoding="utf-8")
    assert not re.search(r"\b(exec|fetch|writeTextFile)\b", main), "Abruf nur in github.js"


def test_main_zeichnet_balken_und_roten_indikator_und_laesst_tickets_unveraendert():
    main = (MOD / "main.js").read_text(encoding="utf-8")
    epiczeile = main.split("epiczeile(t, e)")[1].split("\n  produkt(")[0]
    assert re.search(r"\bprozent\b", epiczeile), "Balkenbreite aus Prozent"
    assert re.search(r"e\.wartet[^\n]*t\.blocked|t\.blocked[^\n]*e\.wartet", epiczeile), "Epic-Nummer rot"
    produktzeile = main.split("\n  produkt(")[1].split("\n  produktliste(")[0]
    assert re.search(r"p\.wartet[^\n]*t\.blocked|t\.blocked[^\n]*p\.wartet", produktzeile), "Produktname rot"
    assert re.search(r'ansicht === "Produkte"', main) and re.search(r"\bprodukte\(", main)
    for teil in ("teile(", "this.weitere(", "this.lagebild(", "abschnitt(", "this.gruppe("):
        assert teil in main, teil


def test_module_rein_und_mod_json_unveraendert():
    produkte_js = (MOD / "produkte.js").read_text(encoding="utf-8")
    quelle = "".join((MOD / n).read_text(encoding="utf-8") for n in ("main.js", "modell.js", "lagebild.js", "produkte.js"))
    assert not re.search(r"\b(setAgentOrder|hc|exec|writeTextFile|fetch|setShared|readTextFile|run)\b", produkte_js)
    assert set(re.findall(r'\brun\("([^"]+)"', quelle)) == {"pane.focus"}
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle), "Farben nur aus theme()"
    assert re.search(r"^export function produkte\(stand, karten, jetzt\)", produkte_js, re.M)
    assert re.search(r"^export function epicsAusAntwort\(", produkte_js, re.M)
    assert (MOD / "mod.json").read_text(encoding="utf-8").strip() == '{ "place": "none" }'


def test_skript_installiert_produkte_und_github_js(app):  # noqa: F811
    lauf = subprocess.run([sys.executable, str(SKRIPT), "einrichten"], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stderr
    for name in ("produkte.js", "github.js"):
        assert stand(app).get(f"mods/openspec-tickets/{name}") == (MOD / name).read_bytes(), name
