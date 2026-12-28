"""Übersicht mit offenen Themen und „Für dich entschieden“, Ansicht „Entscheidungen“ entfällt (#1380).

Logik über node aus core/herdr-app/openspec-cockpit/themen.js (rein, ohne Import), erfundene Daten.

Vertrag von themen.js (diese Tests legen ihn fest):

    roh   = { <rechner>: [ { schluessel, text } ] }   text = Inhalt einer thema.json (String; unlesbar/null erlaubt)
    stand = { zeit: { <rechner>: ms des letzten Lesens }, roh }

    zeilen(roh, jetzt, vorn = null) -> { offen: [...], entschieden: [...] }
        offen:   nur Zustand „offen“ und vollständig (thema, ticket, mindestens eine Möglichkeit), ältestes
                 (`abgelegt`, Sekunden) zuerst; ein Thema mit Ticket `vorn` steht zuerst (AC-7).
                 Eintrag { schluessel, rechner, ticket, thema, seit (ms), wartet (ms = jetzt - seit), von,
                           moeglichkeiten: [ { id, titel, folge, stil, zusatz } ] }
                 von = "Thema x von y" passend zur Zeile, bei nur einem Thema "".
                 stil ist für alle Möglichkeiten gleich; zusatz = "Empfehlung: <grund>" nur bei der empfohlenen, sonst "".
        entschieden: Zustand „entschieden“, `entschieden` ("YYYY-MM-DD HH:MM", Ortszeit) höchstens 24 Stunden alt,
                 nur mit `entschieden_von` "Leitstand" (#1490), neueste zuerst, höchstens 5.
                 Eintrag { schluessel, rechner, ticket, thema, satz, um (ms) }
    nachfragenText(schluessel)  -> "[Thema <schluessel>] "
    wahlText(schluessel, titel) -> "[Thema <schluessel>] Ich wähle: <titel>"
    andersText(thema, ticket)   -> "Zu „<thema>“ (<ticket>) möchte ich es anders: "
    LESEABSTAND = 15000
    lesenGate(stand, rechner, jetzt, erreichbar) -> bool   erreichbar und zuletzt vor >= 15 s (oder nie) gelesen
    async lesen(stand, rechnerListe, jetzt, ausfuehren) -> stand
        rechnerListe = [ { rechner, erreichbar } ]; ausfuehren(rechner) -> Promise<[ { schluessel, text } ] | null>
        (Attrappe für `hc exec --on <rechner>`). Nur für Rechner mit lesenGate; null oder Fehler: alter Stand
        dieses Rechners bleibt; eine unlesbare Datei behält ihren letzten guten Text; fremde Rechner unberührt.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

WURZEL = Path(__file__).resolve().parents[1]
COCKPIT = WURZEL / "core/herdr-app/openspec-cockpit"
MAIN = COCKPIT / "main.js"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")

BERLIN = ZoneInfo("Europe/Berlin")
JETZT_DT = datetime(2026, 12, 22, 12, 0, tzinfo=BERLIN)
JETZT = int(JETZT_DT.timestamp() * 1000)
TICKET = "beispiel#812"
SCHLUESSEL_A = "beispiel-812-beetplan-teilen-a1b2c3"
SCHLUESSEL_B = "beispiel-812-link-gueltig-d4e5f6"


def moeglichkeiten():
    return [{"id": "link", "titel": "Per Link teilen", "folge": "Jeder mit dem Link sieht den Plan"},
            {"id": "konto", "titel": "Nur mit Konto", "folge": "Gäste müssen sich anmelden"}]


def offen(thema="Beetplan teilen", minuten=30, ticket=TICKET, **mehr):
    return {"ticket": ticket, "thema": thema, "zustand": "offen", "moeglichkeiten": moeglichkeiten(),
            "empfehlung": {"id": "link", "grund": "am einfachsten für Gäste"}, "grundlage": "g1",
            "abgelegt": JETZT / 1000 - minuten * 60, "verlauf": [], **mehr}


def entschieden(thema="Link gültig", vor=timedelta(hours=2), satz="Der Link gilt 30 Tage.", ticket=TICKET, von=None):
    um = (JETZT_DT - vor).strftime("%Y-%m-%d %H:%M")
    d = {**offen(thema, ticket=ticket), "zustand": "entschieden", "satz": satz, "entschieden": um}
    return {**d, "entschieden_von": von} if von else d  # ohne von: wie alle Themen vor #1490


def datei(schluessel, inhalt):
    return {"schluessel": schluessel, "text": inhalt if isinstance(inhalt, str) or inhalt is None else json.dumps(inhalt)}


@pytest.fixture
def js(tmp_path):
    def lauf(ausdruck, **daten):
        assert (COCKPIT / "themen.js").exists(), "core/herdr-app/openspec-cockpit/themen.js fehlt"
        shutil.copy(COCKPIT / "themen.js", tmp_path / "themen.js")
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as th from './themen.js';\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


LEITSTAND_LAEUFT = {"state": "running", "rolle": "leitstand"}


def wartend(roh):
    """#1502: Offene Themen gelten nur, solange ihre Grundlage wartet; hier als eigene Frage eines laufenden Leitstands."""
    def eins(f):
        try:
            d = json.loads(f["text"])
        except (TypeError, ValueError):
            return f
        if not isinstance(d, dict) or d.get("zustand") != "offen":
            return f
        return {**f, "text": json.dumps({"leitstand": "t6", **d}), "live": LEITSTAND_LAEUFT}
    if not isinstance(roh, dict):
        return roh
    return {r: [eins(f) if isinstance(f, dict) else f for f in liste] if isinstance(liste, list) else liste for r, liste in roh.items()}


def zeilen(js, roh, vorn=None):
    return js("return th.zeilen(d.roh, jetzt, d.vorn);", roh=wartend(roh), vorn=vorn)


@braucht_node
class TestOhneThemen:  # AC-2
    def test_leer_ohne_dateien(self, js):
        assert zeilen(js, {}) == {"offen": [], "entschieden": []}
        assert zeilen(js, {"imac": []}) == {"offen": [], "entschieden": []}

    def test_nur_alte_entscheidungen_und_erledigte_ergeben_nichts(self, js):
        roh = {"imac": [datei(SCHLUESSEL_B, entschieden(vor=timedelta(hours=25), von="Leitstand")),
                        datei(SCHLUESSEL_A, {**offen(), "zustand": "erledigt"})]}
        assert zeilen(js, roh) == {"offen": [], "entschieden": []}


@braucht_node
class TestOffeneThemen:  # AC-3
    def test_eine_zeile_mit_allen_teilen(self, js):
        x, = zeilen(js, {"imac": [datei(SCHLUESSEL_A, offen())]})["offen"]
        assert (x["schluessel"], x["rechner"], x["ticket"], x["thema"]) == (SCHLUESSEL_A, "imac", TICKET, "Beetplan teilen")
        assert x["wartet"] == 30 * 60 * 1000 and x["seit"] == JETZT - 30 * 60 * 1000
        assert x["von"] == ""
        assert [(m["id"], m["titel"], m["folge"]) for m in x["moeglichkeiten"]] == [
            (m["id"], m["titel"], m["folge"]) for m in moeglichkeiten()]

    def test_empfehlung_nie_anders_gezeichnet(self, js):
        link, konto = zeilen(js, {"imac": [datei(SCHLUESSEL_A, offen())]})["offen"][0]["moeglichkeiten"]
        assert set(link) == set(konto) and link["stil"] == konto["stil"]
        assert not re.search(r"(?i)dunkel|voll|gefuellt|gefüllt|primary", json.dumps(link["stil"]))
        assert link["zusatz"] == "Empfehlung: am einfachsten für Gäste" and konto["zusatz"] == ""

    def test_aeltestes_zuerst_und_thema_x_von_y(self, js):
        roh = {"imac": [datei(SCHLUESSEL_B, offen("Link gültig", minuten=5))],
               "mini": [datei(SCHLUESSEL_A, offen("Beetplan teilen", minuten=90))]}
        z = zeilen(js, roh)["offen"]
        assert [x["thema"] for x in z] == ["Beetplan teilen", "Link gültig"]
        assert [x["von"] for x in z] == ["Thema 1 von 2", "Thema 2 von 2"]
        assert [x["rechner"] for x in z] == ["mini", "imac"]

    def test_vorn_ticket_kommt_zuerst_und_zaehlt_passend(self, js):  # AC-7
        roh = {"imac": [datei(SCHLUESSEL_A, offen("Beetplan teilen", minuten=90, ticket="garten#3")),
                        datei(SCHLUESSEL_B, offen("Link gültig", minuten=5))]}
        z = zeilen(js, roh, vorn=TICKET)["offen"]
        assert [(x["thema"], x["von"]) for x in z] == [("Link gültig", "Thema 1 von 2"), ("Beetplan teilen", "Thema 2 von 2")]
        assert [x["thema"] for x in zeilen(js, roh, vorn="garten#99")["offen"]] == ["Beetplan teilen", "Link gültig"]


@braucht_node
class TestTexte:  # AC-4, AC-5
    def test_nachfragen_und_wahl(self, js):
        assert js("return [th.nachfragenText(d.s), th.wahlText(d.s, 'Per Link teilen')];", s=SCHLUESSEL_A) == [
            f"[Thema {SCHLUESSEL_A}] ", f"[Thema {SCHLUESSEL_A}] Ich wähle: Per Link teilen"]

    def test_anders_machen_ohne_marke(self, js):
        text = js("return th.andersText('Link gültig', d.t);", t=TICKET)
        assert text == f"Zu „Link gültig“ ({TICKET}) möchte ich es anders: " and "[Thema" not in text


@braucht_node
class TestFuerDichEntschieden:  # AC-5
    def test_eintrag_mit_satz_und_ticket(self, js):
        x, = zeilen(js, {"imac": [datei(SCHLUESSEL_B, entschieden(von="Leitstand"))]})["entschieden"]
        assert (x["schluessel"], x["rechner"], x["ticket"], x["thema"], x["satz"]) == (
            SCHLUESSEL_B, "imac", TICKET, "Link gültig", "Der Link gilt 30 Tage.")
        assert x["um"] == JETZT - 2 * 3600 * 1000

    def test_hoechstens_fuenf_neueste_zuerst_und_24_stunden(self, js):
        alt = [datei(f"beispiel-812-t{n}-000000", entschieden(f"Thema {n}", vor=timedelta(hours=4 * n), satz=f"Satz {n}.", von="Leitstand"))
               for n in range(1, 9)]
        z = zeilen(js, {"imac": list(reversed(alt))})["entschieden"]
        assert [x["thema"] for x in z] == ["Thema 1", "Thema 2", "Thema 3", "Thema 4", "Thema 5"]
        z = zeilen(js, {"imac": [d for d in alt if d["schluessel"] in ("beispiel-812-t6-000000", "beispiel-812-t8-000000")]})
        assert [x["thema"] for x in z["entschieden"]] == ["Thema 6"]

    def test_offene_und_entschiedene_getrennt(self, js):
        z = zeilen(js, {"imac": [datei(SCHLUESSEL_A, offen()), datei(SCHLUESSEL_B, entschieden(von="Leitstand"))]})
        assert [x["thema"] for x in z["offen"]] == ["Beetplan teilen"] and [x["thema"] for x in z["entschieden"]] == ["Link gültig"]


@braucht_node
class TestUnvollstaendig:  # AC-6
    @pytest.mark.parametrize("kaputt", [
        None, "", "kaputt{", "[]", "null",
        json.dumps({**offen(), "thema": ""}), json.dumps({**offen(), "ticket": ""}),
        json.dumps({**offen(), "moeglichkeiten": []}), json.dumps({k: v for k, v in offen().items() if k != "moeglichkeiten"}),
        json.dumps({**entschieden(von="Leitstand"), "thema": " "}),
    ])
    def test_wird_nie_angezeigt_die_uebrigen_schon(self, js, kaputt):
        z = zeilen(js, {"imac": [datei("beispiel-812-kaputt-000000", kaputt), datei(SCHLUESSEL_A, offen())]})
        assert [x["schluessel"] for x in z["offen"]] == [SCHLUESSEL_A] and z["entschieden"] == []


LESEN = """
const aufrufe = [];
const ausfuehren = async r => { aufrufe.push(r); const a = d.antworten[r];
  if (a === 'WIRFT') throw new Error('hc exec'); return a === undefined ? null : a; };
const neu = await th.lesen(d.stand, d.liste, d.jetzt, ausfuehren);
return { aufrufe, neu };
"""


@braucht_node
class TestLesen:  # AC-6
    def test_gate_fuenfzehn_sekunden_und_erreichbar(self, js):
        stand = {"zeit": {"imac": JETZT - 10_000, "mini": JETZT - 15_000}, "roh": {}}
        assert js("return [th.LESEABSTAND, th.lesenGate(d.s, 'imac', jetzt, true), th.lesenGate(d.s, 'mini', jetzt, true),"
                  " th.lesenGate(d.s, 'neu', jetzt, true), th.lesenGate(d.s, 'neu', jetzt, false)];", s=stand) == [
            15000, False, True, True, False]

    def test_liest_nur_faellige_erreichbare_rechner(self, js):
        stand = {"zeit": {"imac": JETZT - 5_000}, "roh": {"imac": [datei(SCHLUESSEL_A, offen())]}}
        liste = [{"rechner": "imac", "erreichbar": True}, {"rechner": "mini", "erreichbar": True},
                 {"rechner": "weg", "erreichbar": False}]
        erg = js(LESEN, stand=stand, liste=liste, jetzt=JETZT, antworten={"mini": [datei(SCHLUESSEL_B, offen("Link gültig"))]})
        assert erg["aufrufe"] == ["mini"]
        assert erg["neu"]["zeit"]["mini"] == JETZT and erg["neu"]["zeit"]["imac"] == JETZT - 5_000
        assert erg["neu"]["roh"]["imac"] == stand["roh"]["imac"] and [x["schluessel"] for x in erg["neu"]["roh"]["mini"]] == [SCHLUESSEL_B]
        # nach weiteren 15 s ist imac wieder fällig
        erg = js(LESEN, stand=erg["neu"], liste=liste, jetzt=JETZT + 15_000, antworten={"imac": [], "mini": []})
        assert sorted(erg["aufrufe"]) == ["imac", "mini"]

    @pytest.mark.parametrize("antwort", [None, "WIRFT"])
    def test_fehler_laesst_letzten_guten_stand(self, js, antwort):
        stand = {"zeit": {"imac": JETZT - 60_000}, "roh": {"imac": [datei(SCHLUESSEL_A, offen())],
                                                           "mini": [datei(SCHLUESSEL_B, offen("Link gültig"))]}}
        erg = js(LESEN, stand=stand, liste=[{"rechner": "imac", "erreichbar": True}], jetzt=JETZT,
                 antworten={} if antwort is None else {"imac": antwort})
        assert erg["aufrufe"] == ["imac"] and erg["neu"]["roh"] == stand["roh"]
        z = js("return th.zeilen(d.roh, jetzt);", roh=wartend(erg["neu"]["roh"]))
        assert sorted(x["schluessel"] for x in z["offen"]) == [SCHLUESSEL_A, SCHLUESSEL_B]

    def test_unlesbare_datei_behaelt_ihren_letzten_guten_text(self, js):
        gut = datei(SCHLUESSEL_A, offen())
        stand = {"zeit": {}, "roh": {"imac": [gut]}}
        erg = js(LESEN, stand=stand, liste=[{"rechner": "imac", "erreichbar": True}], jetzt=JETZT,
                 antworten={"imac": [datei(SCHLUESSEL_A, "kaputt{"), datei(SCHLUESSEL_B, offen("Link gültig"))]})
        z = js("return th.zeilen(d.roh, jetzt);", roh=wartend(erg["neu"]["roh"]))
        assert sorted(x["schluessel"] for x in z["offen"]) == [SCHLUESSEL_A, SCHLUESSEL_B]


# --- main.js und Einrichtung (Textprüfungen) ----------------------------------------------------------
def main_text():
    return MAIN.read_text(encoding="utf-8")


def methode(text, name):
    start = text.index(f"\n  {name}(")
    ende = text.index("\n  }\n", start)
    return text[start:ende]


def test_umschalter_nur_drei_ansichten_ohne_zaehler():  # AC-1
    m = re.search(r"ANSICHTEN = (\[\[.*?\]\]);", main_text())
    assert m, "ANSICHTEN fehlt"
    assert json.loads(m.group(1)) == [["cockpit", "Cockpit", "⌘1"], ["klassisch", "Klassisch", "⌘2"], ["backlog", "Backlog", "⌘3"]]
    assert 'id === "entscheidungen"' not in main_text()


def test_gemerkte_alte_ansicht_faellt_auf_cockpit():  # AC-1, Migration
    stand = main_text().split("const stand = () => ", 1)[1].split("\n};", 1)[0]
    assert 'ANSICHTEN.some(([id]) => id === s.ansicht) ? s.ansicht : "cockpit"' in stand


def test_uebersicht_zeigt_themenbloecke():  # AC-3, AC-4, AC-5
    text = main_text()
    assert re.search(r'from "\./themen\.js"', text)
    for wort in ("Mit dir zu klären", "Für dich entschieden", "Nachfragen", "Anders machen"):
        assert wort in text, wort
    for f in ("nachfragenText", "wahlText", "andersText", "zeilen", "lesen"):
        assert re.search(rf"\b{f}\b", text.split("from \"./themen.js\"")[0].rsplit("import", 1)[1]), f


def test_antworten_fuehrt_in_die_uebersicht():  # AC-7
    z = methode(main_text(), "zurFrage")
    assert 'zeigen("entscheidungen")' not in z and 'zeigen("cockpit")' in z
    assert "oeffnen(" in z or 'zeigen("klassisch"' in z


def test_kein_weg_mehr_auf_entscheidungen():  # AC-8
    text = main_text()
    assert '"entscheidungen"' not in text and "stapelSeite" not in text
    sys.path.insert(0, str(WURZEL / "scripts"))
    import herdr_app_cockpit as h
    mod = h.MOD
    assert {k: v for k, v in h.TASTEN.items() if k != "cmd-l"} == {
        "cmd-1": f"{mod}.cockpit", "cmd-2": f"{mod}.klassisch", "cmd-3": f"{mod}.backlog",
        "cmd-ö": f"{mod}.zurueck", "cmd-ä": f"{mod}.vor"}  # ⌘Ö und ⌘Ä seit #1707
    assert not any(v.endswith(".entscheidungen") for v in h.TASTEN.values())
    assert "themen.js" in h.DATEIEN  # wird mit eingerichtet
