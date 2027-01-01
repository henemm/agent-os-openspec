"""Gesprächsansicht im Cockpit: ein Thema groß öffnen, Bilder neben dem Dialog (#1394).

Logik über node aus core/herdr-app/openspec-cockpit/thema.js (rein, ohne App-Import; darf ./themen.js importieren),
erfundene Daten (Ticket beispiel#812, Themen „Beetplan teilen“ und „Link gültig“, Bilder entwurf-a.png … entwurf-d.png).

Vertrag von thema.js (diese Tests legen ihn fest):

    roh  = { <rechner>: [ { schluessel, text } ] }   wie in themen.js (#1380), text = Inhalt einer thema.json
    wahl = { schluessel, rechner }                    geteilter Merker `thema` (oder null)

    ansicht(roh, jetzt, wahl, { vorn = null, name = r => r } = {}) -> null | {
        schluessel, rechner, ticket, thema,
        leitstand: "Leitstand <name(repo)>"   repo = Teil des Tickets vor „#“, ohne Besitzer („henemm/beispiel#812“ -> „beispiel“)
        von:       "Thema x von y" wie die Zeile in themen.zeilen(roh, jetzt, vorn) (bei nur einem Thema ""),
        moeglichkeiten: wie in themen.zeilen (gleicher stil, zusatz „Empfehlung: <grund>“ nur bei der empfohlenen),
        eintraege: [ { von: "Leitstand"|"PO", seite: "links"|"rechts", marke: "Leitstand"|"", zeit, teile } ]
                   alle Einträge des Verlaufs in der Reihenfolge der Ablage, nichts gekürzt.
    }
        null, wenn wahl fehlt oder auf kein offenes, vollständiges Thema (gleicher Schlüssel UND Rechner) zeigt (AC-2).

    teile(eintrag) -> [ { art: "text", text } | { art: "bild", titel, datei, url } ]
        Der Text in Reihenfolge, jeder Markdown-Bildverweis `![alt](ziel)` wird zu einem Bildteil an seiner Stelle;
        Textteile ohne Bildverweise, Markdown sonst unverändert, nur aus Leerraum bestehende Textteile entfallen.
        Zuordnung (Format aus scripts/entscheidung.py, #1379): eine Kopie `bilder/<nr>-<versatz>-<i>-<name>` gehört zum
        i-ten Bildverweis (ab 0) unter den Verweisen, die ab Zeichen <versatz> des Texts beginnen (nachträglich
        angehängter Text); eine Web-Adresse in `bilder` gehört zum Verweis mit genau diesem Ziel.
        datei = zugeordnete Kopie (sonst null), url = zugeordnete Web-Adresse (sonst null); beides null: nur Unterschrift.
        titel = Alt-Text, sonst Dateiname (ohne Ordner und ohne Präfix <nr>-<versatz>-<i>-).
        Bilder aus `bilder` ohne zuordenbaren Verweis stehen am Ende des Eintrags. Keine Obergrenze.

    speicherName(rechner, schluessel, datei) -> string | null
        flacher Name im Bildspeicher `openspec-bilder` aus Rechner ("" = dieser Mac), Schlüssel und Dateiname; nur
        [A-Za-z0-9._-], endet auf die Endung der Datei, verschieden für verschiedene Eingaben;
        null für eine Datei außerhalb von `bilder/` oder mit „..“.
    BILD_HOECHSTENS = 10 * 1024 * 1024
    DIALOG = 420
    grossMasse(buehne, breite, hoehe) -> { bild: { breite, hoehe }, dialog: 420 }
        Bildbreite = frei bleibende Breite neben dem Dialog (bei 1400 rund 920), Höhe nach Seitenverhältnis (gerundet).
    umschalten(aktuell, id) -> id | null       gleiches Bild schließt, anderes wechselt
    sendeText(schluessel, eingabe) -> string | null
        "[Thema <schluessel>] <eingabe getrimmt>" (= themen.nachfragenText + Text), leer/nur Leerraum: null.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

WURZEL = Path(__file__).resolve().parents[1]
COCKPIT = WURZEL / "core/herdr-app/openspec-cockpit"
MAIN = COCKPIT / "main.js"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")

JETZT = int(datetime(2026, 12, 22, 12, 0, tzinfo=ZoneInfo("Europe/Berlin")).timestamp() * 1000)
TICKET = "beispiel#812"
SCHLUESSEL_A = "beispiel-812-beetplan-teilen-a1b2c3"
SCHLUESSEL_B = "beispiel-812-link-gueltig-d4e5f6"
GITHUB_D = "https://github.com/henemm/beispiel/blob/main/docs/entwurf-d.png"

ANTWORT = ("Erklärung: Gäste sollen den **Beetplan** ohne Konto sehen.\n\n"
           "![Entwurf A](/tmp/beispiel/entwurf-a.png)\n\n"
           "Empfehlung: Per Link teilen, weil es am einfachsten ist.\n\n"
           "![Entwurf B](/tmp/beispiel/entwurf-b.png)\n"
           "![](/tmp/beispiel/entwurf-c.png)\n"
           f"![Entwurf D]({GITHUB_D})\n\n"
           "Soll der Link 30 Tage gelten?")
ANTWORT_BILDER = ["bilder/2-0-0-entwurf-a.png", "bilder/2-0-1-entwurf-b.png", "bilder/2-0-2-entwurf-c.png", GITHUB_D]


def verlauf():
    return [{"von": "Leitstand", "text": "Wie soll der Beetplan geteilt werden?", "zeit": 100},
            {"von": "PO", "text": "Was sehen Gäste genau?", "zeit": 200},
            {"von": "Leitstand", "text": ANTWORT, "zeit": 300, "bilder": ANTWORT_BILDER}]


def offen(thema="Beetplan teilen", minuten=30, ticket=TICKET, **mehr):
    return {"ticket": ticket, "thema": thema, "zustand": "offen",
            "moeglichkeiten": [{"id": "link", "titel": "Per Link teilen", "folge": "Jeder mit dem Link sieht den Plan"},
                               {"id": "konto", "titel": "Nur mit Konto", "folge": "Gäste müssen sich anmelden"}],
            "empfehlung": {"id": "link", "grund": "am einfachsten für Gäste"}, "grundlage": "g1",
            "abgelegt": JETZT / 1000 - minuten * 60, "verlauf": verlauf(), "leitstand": "t6", **mehr}


def datei(schluessel, inhalt):
    """Mit dem Live-Zustand eines laufenden Leitstands, damit ein offenes Thema wartet (#1502, themen.js wartetAufPO)."""
    return {"schluessel": schluessel, "text": json.dumps(inhalt), "live": {"state": "running", "rolle": "leitstand"}}


@pytest.fixture
def js(tmp_path):
    def lauf(ausdruck, **daten):
        assert (COCKPIT / "thema.js").exists(), "core/herdr-app/openspec-cockpit/thema.js fehlt"
        for name in ("thema.js", "themen.js"):
            shutil.copy(COCKPIT / name, tmp_path / name)
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as t from './thema.js'; import * as th from './themen.js';\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def ansicht(js, roh, wahl, vorn=None):
    return js("return t.ansicht(d.roh, jetzt, d.wahl, { vorn: d.vorn });", roh=roh, wahl=wahl, vorn=vorn)


def teile(js, eintrag):
    return js("return t.teile(d.e);", e=eintrag)


def bilder(ts):
    return [(x["titel"], x["datei"], x["url"]) for x in ts if x["art"] == "bild"]


ZWEI = {"imac": [datei(SCHLUESSEL_B, offen("Link gültig", minuten=5))],
        "mini": [datei(SCHLUESSEL_A, offen("Beetplan teilen", minuten=90))]}


@braucht_node
class TestKopf:  # AC-1, AC-2
    def test_kopf_eines_einzigen_themas(self, js):
        a = ansicht(js, {"imac": [datei(SCHLUESSEL_A, offen())]}, {"schluessel": SCHLUESSEL_A, "rechner": "imac"})
        assert (a["schluessel"], a["rechner"], a["ticket"], a["thema"]) == (SCHLUESSEL_A, "imac", TICKET, "Beetplan teilen")
        assert a["leitstand"] == "Leitstand beispiel" and a["von"] == ""

    def test_projektname_ohne_besitzer_und_ueber_name(self, js):
        roh = {"imac": [datei(SCHLUESSEL_A, offen(ticket="henemm/beispiel#812"))]}
        a = js("return t.ansicht(d.roh, jetzt, d.wahl, { name: r => r === 'beispiel' ? 'Beispiel-App' : r });",
               roh=roh, wahl={"schluessel": SCHLUESSEL_A, "rechner": "imac"})
        assert a["leitstand"] == "Leitstand Beispiel-App"

    def test_thema_x_von_y_wie_in_der_uebersicht(self, js):
        assert ansicht(js, ZWEI, {"schluessel": SCHLUESSEL_A, "rechner": "mini"})["von"] == "Thema 1 von 2"
        assert ansicht(js, ZWEI, {"schluessel": SCHLUESSEL_B, "rechner": "imac"})["von"] == "Thema 2 von 2"
        roh = {"imac": [datei(SCHLUESSEL_A, offen(minuten=90, ticket="garten#3")), datei(SCHLUESSEL_B, offen("Link gültig", minuten=5))]}
        assert ansicht(js, roh, {"schluessel": SCHLUESSEL_B, "rechner": "imac"}, vorn=TICKET)["von"] == "Thema 1 von 2"

    def test_moeglichkeiten_wie_in_der_uebersicht(self, js):
        link, konto = ansicht(js, ZWEI, {"schluessel": SCHLUESSEL_A, "rechner": "mini"})["moeglichkeiten"]
        assert (link["titel"], konto["titel"]) == ("Per Link teilen", "Nur mit Konto")
        assert link["stil"] == konto["stil"] and link["zusatz"] == "Empfehlung: am einfachsten für Gäste" and konto["zusatz"] == ""

    @pytest.mark.parametrize("wahl", [
        None, {"schluessel": "beispiel-812-weg-000000", "rechner": "imac"},
        {"schluessel": SCHLUESSEL_A, "rechner": "imac"},  # gleicher Schlüssel, anderer Rechner
    ])
    def test_kein_offenes_thema_ergibt_null(self, js, wahl):
        assert ansicht(js, ZWEI, wahl) is None

    def test_entschiedenes_thema_ergibt_null(self, js):
        roh = {"imac": [datei(SCHLUESSEL_A, {**offen(), "zustand": "entschieden", "satz": "Per Link.", "entschieden": "2026-12-22 11:00"})]}
        assert ansicht(js, roh, {"schluessel": SCHLUESSEL_A, "rechner": "imac"}) is None


@braucht_node
class TestVerlauf:  # AC-3
    def test_ganzer_verlauf_in_reihenfolge_mit_absendern(self, js):
        a = ansicht(js, {"imac": [datei(SCHLUESSEL_A, offen())]}, {"schluessel": SCHLUESSEL_A, "rechner": "imac"})
        assert [(e["von"], e["seite"], e["marke"], e["zeit"]) for e in a["eintraege"]] == [
            ("Leitstand", "links", "Leitstand", 100), ("PO", "rechts", "", 200), ("Leitstand", "links", "Leitstand", 300)]
        assert a["eintraege"][1]["teile"] == [{"art": "text", "text": "Was sehen Gäste genau?"}]

    def test_antwort_mit_vier_bildern_vollstaendig(self, js):
        a = ansicht(js, {"imac": [datei(SCHLUESSEL_A, offen())]}, {"schluessel": SCHLUESSEL_A, "rechner": "imac"})
        ts = a["eintraege"][2]["teile"]
        assert [x["art"] for x in ts] == ["text", "bild", "text", "bild", "bild", "bild", "text"]
        assert bilder(ts) == [("Entwurf A", "bilder/2-0-0-entwurf-a.png", None), ("Entwurf B", "bilder/2-0-1-entwurf-b.png", None),
                              ("entwurf-c.png", "bilder/2-0-2-entwurf-c.png", None), ("Entwurf D", None, GITHUB_D)]
        text = "\n".join(x["text"] for x in ts if x["art"] == "text")
        for satz in ("Erklärung: Gäste sollen den **Beetplan** ohne Konto sehen.",
                     "Empfehlung: Per Link teilen, weil es am einfachsten ist.", "Soll der Link 30 Tage gelten?"):
            assert satz in text, satz
        assert "![" not in text and all(x["text"].strip() for x in ts if x["art"] == "text")

    def test_gleich_auf_jedem_rechner(self, js):
        hier = ansicht(js, {"imac": [datei(SCHLUESSEL_A, offen())]}, {"schluessel": SCHLUESSEL_A, "rechner": "imac"})
        lokal = ansicht(js, {"": [datei(SCHLUESSEL_A, offen())]}, {"schluessel": SCHLUESSEL_A, "rechner": ""})
        assert hier["eintraege"] == lokal["eintraege"] and lokal["rechner"] == ""


@braucht_node
class TestBildstellen:  # AC-4
    def test_angehaengter_text_mit_versatz(self, js):
        alt = "Erster Teil.\n\n![Entwurf A](/tmp/beispiel/entwurf-a.png)"
        neu = "Nachtrag.\n\n![Entwurf C](/tmp/beispiel/entwurf-c.png)"
        e = {"von": "Leitstand", "text": f"{alt}\n\n{neu}", "zeit": 1,
             "bilder": ["bilder/2-0-0-entwurf-a.png", f"bilder/2-{len(alt)}-0-entwurf-c.png"]}
        ts = teile(js, e)
        assert [x["art"] for x in ts] == ["text", "bild", "text", "bild"]
        assert bilder(ts) == [("Entwurf A", "bilder/2-0-0-entwurf-a.png", None), ("Entwurf C", f"bilder/2-{len(alt)}-0-entwurf-c.png", None)]
        assert ts[2]["text"].strip() == "Nachtrag."

    def test_versatz_zaehlt_zeichen_wie_python(self, js):  # Adversary F001: Emoji außerhalb der BMP
        alt = "😀" * 30 + "![a](/p/a.png)"
        assert len(alt) == 44
        e = {"von": "Leitstand", "text": f"{alt}\n\n![b](/p/b.png) Ende", "zeit": 1, "bilder": ["bilder/0-0-0-a.png", "bilder/0-44-0-b.png"]}
        ts = teile(js, e)
        assert [x["art"] for x in ts] == ["text", "bild", "bild", "text"]
        assert bilder(ts) == [("a", "bilder/0-0-0-a.png", None), ("b", "bilder/0-44-0-b.png", None)]

    def test_schluessel_mit_punkten_abgelehnt(self, js):  # Adversary F002
        assert js("return [t.speicherName('imac', '..', 'bilder/a.png'), t.speicherName('imac', 'a..b', 'bilder/a.png')];") == [None, None]

    def test_verweis_ohne_kopie_nur_unterschrift(self, js):
        e = {"von": "Leitstand", "text": "Vorher.\n\n![Entwurf B](/tmp/beispiel/entwurf-b.png)\n\nNachher.", "zeit": 1}
        ts = teile(js, e)
        assert [x["art"] for x in ts] == ["text", "bild", "text"] and bilder(ts) == [("Entwurf B", None, None)]

    def test_bild_ohne_verweis_am_ende(self, js):
        e = {"von": "Leitstand", "text": "![Entwurf A](/tmp/beispiel/entwurf-a.png)\n\nText danach.", "zeit": 1,
             "bilder": ["bilder/2-0-0-entwurf-a.png", "bilder/2-0-5-entwurf-d.png"]}
        ts = teile(js, e)
        assert [x["art"] for x in ts] == ["bild", "text", "bild"]
        assert bilder(ts)[-1] == ("entwurf-d.png", "bilder/2-0-5-entwurf-d.png", None)

    def test_web_adressen(self, js):
        fremd = "https://example.org/bilder/entwurf-b.png"
        e = {"von": "Leitstand", "text": f"![Entwurf D]({GITHUB_D})\n\n![]({fremd})", "zeit": 1, "bilder": [GITHUB_D, fremd]}
        assert bilder(teile(js, e)) == [("Entwurf D", None, GITHUB_D), ("entwurf-b.png", None, fremd)]

    def test_sechs_bilder_ohne_kuerzung(self, js):
        namen = [f"entwurf-{c}.png" for c in "abcdef"]
        e = {"von": "Leitstand", "zeit": 1, "text": "\n\n".join(f"Bild {n}:\n![Entwurf {n}](/tmp/beispiel/{n})" for n in namen),
             "bilder": [f"bilder/4-0-{i}-{n}" for i, n in enumerate(namen)]}
        assert [b[1] for b in bilder(teile(js, e))] == [f"bilder/4-0-{i}-{n}" for i, n in enumerate(namen)]

    def test_keine_obergrenze_je_thema(self, js):
        sechs = {"von": "Leitstand", "zeit": 400, "text": "\n".join(f"![x](/tmp/b/{i}.png)" for i in range(6)),
                 "bilder": [f"bilder/3-0-{i}-{i}.png" for i in range(6)]}
        roh = {"imac": [datei(SCHLUESSEL_A, offen(verlauf=[*verlauf(), sechs]))]}
        a = ansicht(js, roh, {"schluessel": SCHLUESSEL_A, "rechner": "imac"})
        assert sum(len(bilder(e["teile"])) for e in a["eintraege"]) == 10

    def test_ohne_text_und_bilder(self, js):
        assert teile(js, {"von": "PO", "text": "", "zeit": 1}) == []


@braucht_node
class TestBildspeicher:  # AC-6
    def test_name_aus_rechner_schluessel_datei(self, js):
        n = js("return t.speicherName('imac', d.s, 'bilder/2-0-0-entwurf-a.png');", s=SCHLUESSEL_A)
        assert re.fullmatch(r"[A-Za-z0-9._-]+", n) and n.endswith(".png")
        assert "imac" in n and SCHLUESSEL_A in n and "entwurf-a.png" in n

    def test_namen_verschieden(self, js):
        eingaben = [["imac", SCHLUESSEL_A, "bilder/2-0-0-entwurf-a.png"], ["", SCHLUESSEL_A, "bilder/2-0-0-entwurf-a.png"],
                    ["mini", SCHLUESSEL_A, "bilder/2-0-0-entwurf-a.png"], ["imac", SCHLUESSEL_B, "bilder/2-0-0-entwurf-a.png"],
                    ["imac", SCHLUESSEL_A, "bilder/2-0-1-entwurf-b.png"]]
        namen = js("return d.e.map(([r, s, f]) => t.speicherName(r, s, f));", e=eingaben)
        assert len(set(namen)) == len(eingaben) and all(namen)

    @pytest.mark.parametrize("f", ["../thema.json", "bilder/../../geheim.png", "/etc/passwd", "thema.json", ""])
    def test_nur_aus_dem_bilderordner(self, js, f):
        assert js("return t.speicherName('imac', d.s, d.f);", s=SCHLUESSEL_A, f=f) is None

    def test_hoechstens_zehn_mb(self, js):
        assert js("return t.BILD_HOECHSTENS;") == 10 * 1024 * 1024


@braucht_node
class TestGrossesBild:  # AC-5
    def test_masse_bei_1400(self, js):
        m = js("return t.grossMasse(1400, 1600, 1000);")
        assert m["dialog"] == 420 and js("return t.DIALOG;") == 420
        assert abs(m["bild"]["breite"] - 920) <= 20
        assert abs(m["bild"]["hoehe"] - round(m["bild"]["breite"] * 1000 / 1600)) <= 1

    def test_breite_folgt_der_buehne(self, js):
        a, b = js("return [t.grossMasse(1400, 800, 800), t.grossMasse(1600, 800, 800)];")
        assert b["bild"]["breite"] - a["bild"]["breite"] == 200 and b["dialog"] == 420
        assert a["bild"]["hoehe"] == a["bild"]["breite"]

    def test_klick_wechselt_oder_schliesst(self, js):
        assert js("return [t.umschalten(null, 'a'), t.umschalten('a', 'b'), t.umschalten('a', 'a')];") == ["a", "b", None]


@braucht_node
class TestSenden:  # AC-8
    def test_text_mit_marke(self, js):
        assert js("return [t.sendeText(d.s, '  Gilt der Link für immer?  '), th.nachfragenText(d.s) + 'Gilt der Link für immer?'];",
                  s=SCHLUESSEL_A) == [f"[Thema {SCHLUESSEL_A}] Gilt der Link für immer?"] * 2

    def test_leer_schickt_nichts(self, js):
        assert js("return [t.sendeText(d.s, ''), t.sendeText(d.s, '   \\n ')];", s=SCHLUESSEL_A) == [None, None]

    def test_getippter_titel_ist_keine_wahl(self, js):
        assert js("return t.sendeText(d.s, 'Per Link teilen');", s=SCHLUESSEL_A) == f"[Thema {SCHLUESSEL_A}] Per Link teilen"

    def test_wahl_wie_in_der_uebersicht(self, js):
        assert js("return th.wahlText(d.s, 'Per Link teilen');", s=SCHLUESSEL_A) == f"[Thema {SCHLUESSEL_A}] Ich wähle: Per Link teilen"


# --- main.js und Einrichtung (Textprüfungen) ----------------------------------------------------------
def main_text():
    return MAIN.read_text(encoding="utf-8")


def methode(text, name):
    start = text.index(f"\n  {name}(")
    ende = text.index("\n  }\n", start)
    return text[start:ende]


def test_thema_js_wird_eingebunden_und_eingerichtet():  # Scope
    text = main_text()
    assert re.search(r'from "\./thema\.js"', text)
    sys.path.insert(0, str(WURZEL / "scripts"))
    import herdr_app_cockpit as h
    assert "thema.js" in h.DATEIEN


def test_oeffnen_in_der_themenzeile_setzt_merker():  # AC-1
    z = methode(main_text(), "themaZeile")
    assert "Öffnen ›" in z and re.search(r"merke\(\{\s*thema:", z)


def test_kopf_und_zurueck():  # AC-1
    s = methode(main_text(), "themaSeite")
    assert "‹ Zu den Projekten" in s and re.search(r"merke\(\{\s*thema:\s*null", s)
    assert "ansicht(" in main_text() and "themaSeite(" in methode(main_text(), "render")


def test_leiste_aus_bei_offenem_thema():  # AC-2
    teil = methode(main_text(), "render")
    teil = teil[teil.index('if (this.teil === "leiste")'):]
    teil = teil[:teil.index("\n")]
    assert "thema" in teil, "Leiste prüft den Merker thema nicht"


def test_grosses_bild_ohne_overlay():  # AC-5
    text = main_text()
    s = methode(text, "themaSeite")
    assert "openOverlay" not in s and "grossMasse(" in s and "umschalten(" in s and "Bild schließen" in s
    # nur die Entscheidungskarte (#1343), die Lupe unter Bildern (#1693) und die Karten „Für dich“ (#1784)
    assert text.count("openOverlay(") == 3 and all("openOverlay(" in methode(text, m) for m in ("kartenBild", "bildOeffnen", "fuerDichKacheln"))


def test_bilder_holen():  # AC-6
    text = main_text()
    assert "speicherName(" in text and "BILD_HOECHSTENS" in text and re.search(r'"exec",\s*"--on"', text)


def test_neue_texte_woertlich():  # AC-4, AC-7
    s = methode(main_text(), "themaSeite")
    for wort in ("Nachfragen, widersprechen oder eigene Idee …", "Senden",
                 "Die Eingabetaste schickt nur deinen Text. Gewählt wird nur per Klick auf eine Möglichkeit.", "Groß zeigen"):
        assert wort in main_text(), wort
    assert "wahlText(" in s and "sendeText(" in s


def test_submit_schickt_nur_text_direkt():  # AC-8
    text = main_text()
    z = methode(text, "themaSenden")
    assert re.search(r"\bsenden\([^)]*hc\)", z), "Zustellung nicht über senden(…, hc)"
    assert "wahlText" not in z and "Ich wähle" not in z and "feldStellen" not in z
    assert "Der Leitstand zu diesem Thema läuft gerade nicht." in z
