"""Lagebild in der Ticket-Spalte (#1118): reine Funktionen ueber node, Skript gegen Wegwerf-Ordner."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from test_herdr_app_ticketspalte_1117 import MOD, SKRIPT, app, sitzung, stand  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
T0 = 1_780_000_000  # zeitpunkt der Datei in Sekunden
JETZT = T0 * 1000   # Uhr des Lesers in Millisekunden


def js(modul, ausdruck, **e):
    """Wertet `ausdruck` hinter dem Quelltext des Moduls aus; Eingaben liegen in `e`."""
    code = ((MOD / modul).read_text(encoding="utf-8")
            + "\nimport fs from 'node:fs'; const e = JSON.parse(fs.readFileSync(0, 'utf8'));"
              f"console.log(JSON.stringify((() => {{ {ausdruck} }})() ?? null));")
    lauf = subprocess.run([NODE, "--input-type=module", "-e", code], input=json.dumps(e),
                          capture_output=True, text=True, timeout=30, env=dict(os.environ, TZ="UTC"))
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def zeile(n, zustand="arbeitet", repo="kassenbuch", **kw):
    return dict({"repo": repo, "n": n, "titel": f"Aufgabe {n}", "kennung": f"A{n}", "zustand": zustand,
                 "phase": None, "modell": None, "rechner": None, "seit": None, "grund": "", "wartet_auf": []}, **kw)


def epic(n, *zeilen, repo="kassenbuch", **kw):
    return dict({"schluessel": f"epic:{repo}#{n}", "art": "epic", "zeitpunkt": T0, "ausfall": False,
                 "zeilen": list(zeilen)}, **kw)


def datei(*vorhaben, zeitpunkt=T0):
    return {"version": 1, "zeitpunkt": zeitpunkt, "vorhaben": list(vorhaben)}


def abschnitt(daten, nr="200", repo="kassenbuch", jetzt=JETZT, fehler=None):
    return js("lagebild.js", "return abschnitt({ daten: e.daten, fehler: e.fehler }, e.bezug, e.jetzt);",
              daten=daten, fehler=fehler, bezug={"repo": repo, "nr": nr}, jetzt=jetzt)


def gefunden(daten, nr, repo="kassenbuch"):
    return js("lagebild.js", "return epicVon(e.daten, e.bezug)?.schluessel;",
              daten=daten, bezug={"repo": repo, "nr": nr})


@braucht_node
def test_epic_zuordnung_mehrfachtreffer_und_epic_selbst():
    zu = epic(100, zeile(213, "fertig"))
    offen = epic(200, zeile(213, "arbeitet"))
    assert gefunden(datei(zu), "213") == "epic:kassenbuch#100"
    assert gefunden(datei(zu, offen), "213") == "epic:kassenbuch#200", "offene Zeile vor erledigter"
    assert gefunden(datei(zu, epic(150, zeile(213, "fertig"))), "213") == "epic:kassenbuch#100", "sonst das erste"
    assert gefunden(datei(offen, epic(213)), "213") == "epic:kassenbuch#213", "das Epic selbst zuerst"
    assert gefunden(datei(dict(offen, art="kette")), "213") is None
    assert gefunden(datei(offen), "213", repo="wetter") is None
    # Nummer: Label, sonst „#N“ am Anfang des Namens
    bezug = "return bezugVon(e.karte);"
    assert js("lagebild.js", bezug, karte={"nr": "58", "titel": "x", "projekt": "a"}) == {"repo": "a", "nr": "58"}
    assert js("lagebild.js", bezug, karte={"nr": "", "titel": "#200 Belege", "projekt": "a"})["nr"] == "200"
    assert js("lagebild.js", bezug, karte={"nr": "", "titel": "Suche #3", "projekt": "a"})["nr"] == ""


@braucht_node
def test_kein_epic_texte_und_alle_karten():
    daten = datei(epic(200, zeile(213)))
    for nr, text in (("58", "Kein Epic für #58"), ("", "Kein Epic für diese Sitzung")):
        a = abschnitt(daten, nr=nr)
        assert a["kein"] == text
        assert a["zeilen"] == [] and not a["epic"]
    gruppen = [{"id": "du", "label": "Du bist dran", "karten": [{"nr": "1"}, {"nr": "2"}]}]
    erg = js("modell.js", "return teile(e.gruppen, null, false);", gruppen=gruppen)
    assert erg == {"gruppen": gruppen, "weitere": None}


@braucht_node
def test_kartenfilter_weitere_sitzungen_auf_und_zuklappen():
    def teile(offen, *gruppen):
        return js("modell.js", "return teile(e.gruppen, k => k.im, e.offen);", gruppen=list(gruppen), offen=offen)

    def gruppe(gid, *im):
        return {"id": gid, "label": gid, "karten": [{"address": f"{gid}{i}", "im": v} for i, v in enumerate(im)]}

    def adressen(erg):
        return [k["address"] for g in erg["gruppen"] for k in g["karten"]]

    alle = (gruppe("du", False), gruppe("claude", True, False), gruppe("ohne", False, False))
    zu = teile(False, *alle)
    assert adressen(zu) == ["claude0"] and [g["id"] for g in zu["gruppen"]] == ["claude"]
    assert zu["weitere"] == {"text": "4 weitere Sitzungen", "wartet": "1 wartet auf dich"}
    auf = teile(True, *alle)
    assert adressen(auf) == ["du0", "claude0", "claude1", "ohne0", "ohne1"]
    assert auf["weitere"] == zu["weitere"], "die Zeile bleibt zum Zuklappen stehen"
    assert teile(False, gruppe("du", False, False))["weitere"]["wartet"] == "2 warten auf dich"
    assert teile(False, gruppe("claude", False))["weitere"] == {"text": "1 weitere Sitzung", "wartet": ""}
    assert teile(False, gruppe("du", True))["weitere"] is None
    main = (MOD / "main.js").read_text(encoding="utf-8")
    assert "teile(" in main and re.search(r"this\.offen = !this\.offen", main)


@braucht_node
def test_zeilentexte_aller_zustaende():
    def text(zustand, seit=12, **kw):
        kw.setdefault("seit", None if seit is None else T0 - seit * 60)
        return js("lagebild.js", "return zeilenText(e.z, e.jetzt);", z=zeile(1, zustand, **kw), jetzt=JETZT)

    voll = {"phase": "phase6_implement", "modell": "Opus", "rechner": "iMac"}
    assert text("wartet_auf_po", phase="phase3_spec", modell="Opus") == "wartet auf dich · Spezifikation · 12m"
    assert text("wartet_auf_po", seit=None) == "wartet auf dich"
    assert text("haengt_fest", wartet_auf=["kassenbuch#7", "wetter#9"],
                fremde_vorgaenger=["wetter#9"]) == "hängt fest · wartet auf wetter#9"
    assert text("haengt_fest", wartet_auf=["kassenbuch#7"]) == "hängt fest · wartet auf #7"
    assert text("haengt_fest") == "hängt fest"
    assert text("steht", grund="egal", **voll) == "steht · Umsetzung · Opus · iMac · 12m"
    assert text("steht", grund="keine Sitzung sichtbar") == "steht · keine Sitzung sichtbar · 12m"
    assert text("arbeitet", **voll) == "Umsetzung · Opus · iMac · 12m"
    assert text("arbeitet", rechner="iMac") == "arbeitet · iMac · 12m"
    assert text("ausgeliefert", grund="PR offen", **voll) == "ausgeliefert"
    assert text("als_naechstes") == "als Nächstes"
    assert text("wartet", wartet_auf=["kassenbuch#221", "kassenbuch#223", "wetter#4"]) == \
        "wartet auf #221, #223, wetter#4"
    assert text("wartet", grund="zurückgestellt") == "wartet · zurückgestellt"
    assert text("wartet") == "wartet"
    assert text("ganz_neu") == "ganz_neu"
    namen = {"phase1_context": "Kontext", "phase2_analyse": "Analyse", "phase3_spec": "Spezifikation",
             "phase4_approved": "Freigegeben", "phase5_tdd_red": "Tests", "phase6_implement": "Umsetzung",
             "phase6b_adversary": "Gegenprüfung", "phase7_validate": "Abnahme", "phase8_complete": "Auslieferung"}
    for phase, name in namen.items():
        assert text("arbeitet", seit=None, phase=phase) == name
    assert text("arbeitet", seit=None, phase="phase9_neu") == "arbeitet"


@braucht_node
def test_reihenfolge_n_fertig_und_ausfall():
    zustaende = ["wartet", "neu", "arbeitet", "fertig", "als_naechstes", "steht", "fertig", "ausgeliefert",
                 "haengt_fest", "arbeitet", "wartet_auf_po", "fertig"]
    zeilen = [zeile(i, z) for i, z in enumerate(zustaende, 1)]
    a = abschnitt(datei(epic(200, *zeilen)))
    assert [z["nr"] for z in a["zeilen"]] == ["#11", "#9", "#6", "#3", "#10", "#8", "#5", "#1", "#2"]
    assert [z["symbol"] for z in a["zeilen"]] == ["du", "du", "du", "arbeitet", "arbeitet", "ring", "ring",
                                                  "wartet", "wartet"]
    assert (a["zeilen"][0]["titel"], a["zeilen"][0]["kennung"]) == ("Aufgabe 11", "A11")
    assert (a["kopf"], a["epic"], a["repo"], a["fertig"]) == (
        "LAGEBILD · Stand " + time.strftime("%H:%M", time.gmtime(T0)), "Epic #200", "kassenbuch", "3 fertig")
    assert not a["ausfall"] and not a["kein"] and a["meldungen"] == [] and not a["blass"]
    a = abschnitt(datei(epic(200, zeile(1), ausfall=True, zeitpunkt=T0 - 1800)))
    assert a["fertig"] == ""
    assert a["ausfall"] == "Ausfall, Stand " + time.strftime("%H:%M", time.gmtime(T0 - 1800))


@braucht_node
def test_meldungen_und_schwellen_an_den_grenzen():
    def lies(text):
        return js("lagebild.js", "return liesDatei(e.text);", text=text)

    assert lies(None)["fehler"] == "fehlt"
    for kaputt in ("{", "[1]", "3", "null", '{"vorhaben": []}', '{"zeitpunkt": "1", "vorhaben": []}',
                   '{"zeitpunkt": 1, "vorhaben": {}}'):
        assert lies(kaputt)["fehler"] == "unlesbar", kaputt
    gut = datei(epic(200, zeile(1)))
    assert lies(json.dumps(gut)) == {"daten": gut, "fehler": None}
    for fehler, meldung in (("fehlt", "Kein Lagebild vorhanden"), ("unlesbar", "Lagebild nicht lesbar"),
                            ("weg", "Rechner des Dirigenten nicht erreichbar")):
        a = abschnitt(None, fehler=fehler)
        assert a["meldungen"] == [meldung] and a["zeilen"] == []
    for sekunden, meldungen in ((5 * 60 + 59, []), (6 * 60, ["VERALTET, Stand vor 6 Min"]),
                                (14 * 60 + 59, ["VERALTET, Stand vor 14 Min"]),
                                (15 * 60, ["Dienst steht, Stand vor 15 Min"])):
        a = abschnitt(gut, jetzt=JETZT + sekunden * 1000)
        assert a["meldungen"] == meldungen, sekunden
        assert a["blass"] == bool(meldungen)


@braucht_node
def test_nicht_erreichbar_zeigt_letzten_stand():
    gut = datei(epic(200, zeile(1)))
    kopf = "LAGEBILD · Stand " + time.strftime("%H:%M", time.gmtime(T0))
    a = abschnitt(gut, fehler="weg", jetzt=JETZT + 60_000)
    assert a["meldungen"] == ["Rechner des Dirigenten nicht erreichbar"]
    assert a["kopf"] == kopf and [z["nr"] for z in a["zeilen"]] == ["#1"]
    a = abschnitt(gut, fehler="weg", jetzt=JETZT + 7 * 60_000)
    assert a["meldungen"] == ["Rechner des Dirigenten nicht erreichbar", "VERALTET, Stand vor 7 Min"]
    for fehler in ("fehlt", "unlesbar"):
        a = abschnitt(gut, fehler=fehler)
        assert a["zeilen"] == [] and not a["epic"]


@braucht_node
def test_laden_ohne_ueberlappung_und_zeitablauf_60s():
    erg = js("lagebild.js", """
        const l = neuerLader(), aus = {};
        aus.unsichtbar = takt(l, 0, false, false);
        aus.pruefen = takt(l, 0, true, true);
        const a = takt(l, 0, true, false);
        aus.zweite = takt(l, 30000, true, false);
        aus.kurz_davor = takt(l, 59999, true, false);
        const b = takt(l, 60000, true, false);
        aus.neu = a !== null && b !== null && a !== b;
        aus.nach_ablauf = l.stand.fehler;
        antwort(l, a, { text: e.alt });
        aus.verspaetet = l.stand;
        aus.belegt = takt(l, 61000, true, false);
        antwort(l, b, { text: e.gut });
        aus.stand = l.stand;
        antwort(l, takt(l, 90000, true, false), { abgelehnt: true });
        aus.weg = l.stand;
        antwort(l, takt(l, 120000, true, false), { text: null });
        aus.fehlt = l.stand;
        return aus;""", alt=json.dumps(datei(zeitpunkt=1)), gut=json.dumps(datei()))
    assert [erg[k] for k in ("unsichtbar", "pruefen", "zweite", "kurz_davor", "belegt")] == [None] * 5
    assert erg["neu"] is True and erg["nach_ablauf"] == "weg"
    assert erg["verspaetet"] == {"daten": None, "fehler": "weg"}, "alte Antwort wird verworfen"
    assert erg["stand"] == {"daten": datei(), "fehler": None}
    assert erg["weg"] == {"daten": datei(), "fehler": "weg"}, "letzter Stand bleibt"
    assert erg["fehlt"] == {"daten": None, "fehler": "fehlt"}


@braucht_node
def test_kaputte_eintraege_werden_uebersprungen():
    daten = datei(None, 5, "x", epic(100, zeilen="nein"), {"art": "epic", "schluessel": 7},
                  epic(200, None, "y", [1], zeile(1, wartet_auf="kaputt"), zeile(2, "wartet", wartet_auf=[3, None])))
    a = abschnitt(daten)
    assert [z["nr"] for z in a["zeilen"]] == ["#1", "#2"]
    assert gefunden(datei(None, epic(100, zeilen=None), epic(200, None, zeile(1))), "1") == "epic:kassenbuch#200"


@braucht_node
def test_fokus_ausserhalb_und_helfer():
    paare = [sitzung("t1", ticket="200"), sitzung("t2", "working", parent="t1"),
             sitzung("t3", "working", parent="t2"), sitzung("t4"), sitzung("t5", app="codex")]

    def fokus(adresse, letzte=None, ohne=()):
        da = [(a, t) for a, t in paare if a["address"] not in ohne]
        return js("modell.js", "return fokusKarte(e.agents, e.terminals, e.fokus, e.letzte);",
                  agents=[a for a, _ in da], terminals=[t for _, t in da], fokus=adresse, letzte=letzte)

    assert fokus("t4", "t1") == "t4"
    assert fokus("t2") == fokus("t3") == "t1", "Helfer zaehlen zur obersten Elternsitzung"
    for draussen in ("t5", "t99", None):
        assert fokus(draussen, "t4") == "t4"
    assert fokus("t5", "t4", ohne=("t4",)) is None
    assert fokus(None) is None
    a = abschnitt(datei(epic(200)), nr="", repo="")
    assert a["kein"] == "Kein Epic für diese Sitzung"


def test_skript_dirigent_schreibt_behaelt_und_standard(app):  # noqa: F811
    def einrichten(*args):
        lauf = subprocess.run([sys.executable, str(SKRIPT), "einrichten", *args],
                              capture_output=True, text=True, timeout=60)
        assert lauf.returncode == 0, lauf.stderr
        return json.loads((app / "mods/openspec-tickets/installation.json").read_text())["dirigent"]

    eigen = einrichten()
    assert set(eigen) == {"rechner", "pfad"} and eigen["rechner"] is None
    assert eigen["pfad"].endswith(".openspec/dirigent/lagebild.json")
    fern = einrichten("--dirigent", "testrechner")
    assert fern["rechner"] == "testrechner" and fern["pfad"].endswith(".openspec/dirigent/lagebild.json")
    assert einrichten() == fern, "frueherer Wert bleibt"
    assert stand(app)["mods/openspec-tickets/lagebild.js"] == (MOD / "lagebild.js").read_bytes()


def test_mod_ohne_verbotene_aufrufe_und_check_gruen(tmp_path):
    quelle = "".join((MOD / n).read_text(encoding="utf-8") for n in ("main.js", "modell.js", "lagebild.js"))
    assert not re.search(r"\b(setAgentOrder|hc|exec|writeTextFile|fetch|setShared)\b", quelle)
    assert re.findall(r'\brun\("([^"]+)"', quelle) == ["pane.focus"]
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle), "Farben nur aus theme()"
    assert not re.search(r"^\s*import ", (MOD / "lagebild.js").read_text(encoding="utf-8"), re.M)
    assert "readTextFile" in quelle
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    kopie = shutil.copytree(MOD, tmp_path / "openspec-tickets")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


@braucht_node
def test_gleichstand_feld_und_datei(tmp_path):
    zeilen = [zeile(1, "arbeitet"), zeile(2, "wartet_auf_po"), zeile(3, "fertig"), zeile(4, "wartet")]
    (tmp_path / "lagebild.json").write_text(json.dumps(datei(epic(200, *zeilen))), encoding="utf-8")
    lauf = subprocess.run([sys.executable, str(ROOT / "core/hooks/dirigent.py"), "lage", "--json"],
                          capture_output=True, text=True, timeout=60,
                          env=dict(os.environ, OPENSPEC_DIRIGENT_DIR=str(tmp_path)))
    assert lauf.returncode == 0, lauf.stderr
    cli = json.loads(lauf.stdout)
    feld = js("lagebild.js", "return abschnitt(liesDatei(e.text), e.bezug, e.jetzt);",
              text=(tmp_path / "lagebild.json").read_text(), bezug={"repo": "kassenbuch", "nr": "200"}, jetzt=JETZT)
    offen = {(f"#{z['n']}", z["kennung"]) for z in cli["vorhaben"][0]["zeilen"] if z["zustand"] != "fertig"}
    assert {(z["nr"], z["kennung"]) for z in feld["zeilen"]} == offen
    erwartet = {"#1": "arbeitet", "#2": "wartet auf dich", "#4": "wartet"}
    assert {z["nr"]: z["text"] for z in feld["zeilen"]} == erwartet
    assert feld["fertig"] == "1 fertig"
    assert feld["kopf"].endswith(time.strftime("%H:%M", time.gmtime(cli["zeitpunkt"])))


@braucht_node
def test_ausfall_ohne_zeitpunkt_und_zustand_wie_objektschluessel():
    """Gegenpruefung F001/F002: kein erfundener Stand, Namen wie `constructor` brechen nichts."""
    for kw in ({"zeitpunkt": None}, {}):
        ep = epic(200, zeile(1), ausfall=True, **kw)
        ep.pop("zeitpunkt", None) if not kw else None
        assert abschnitt(datei(ep))["ausfall"] == "Ausfall, Stand ?"
    for name in ("constructor", "toString", "__proto__", "hasOwnProperty"):
        assert js("lagebild.js", "return zeilenText(e.z, e.jetzt);",
                  z=zeile(1, name, phase=name, seit=None), jetzt=JETZT) == name
        a = abschnitt(datei(epic(200, zeile(1, name, phase=name))))
        assert [(z["text"], z["symbol"]) for z in a["zeilen"]] == [(name, "wartet")], name
