"""Entscheidungskarte mit Grundlage (#1297): Befehl `entscheidung.py ablegen`, grundlage.js, karte.js und
Zustellung über die Karte. Logik über node, Befehl gegen Wegwerf-Ordner und ein ersetztes `hc`; nur erfundene Daten."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from test_herdr_app_cockpit_1229 import CORE, JETZT, NODE, ROOT, braucht_node, sitzung

COCKPIT = CORE / "openspec-cockpit"
SKRIPT = ROOT / "scripts/entscheidung.py"

# Erfundene Grundlage zu einer erfundenen Frage im Projekt „shop“.
GRUNDLAGE = {
    "version": 1, "id": "1700000000", "art": "frage",
    "frage": "Soll der Gutschein auch im Sale gelten, weil der Sale am Montag startet?",
    "heute": "Gutscheine gelten nur für volle Preise.",
    "danach": "Beispiel: Eine Kundin löst im Sale 10 € ein und zahlt 40 statt 50 €.",
    "wegfall": "Der Hinweis „nicht im Sale“ an der Kasse.",
    "moeglichkeiten": [{"id": "nein", "titel": "Nein, nur volle Preise", "folge": "Der Gewinn im Sale bleibt."},
                       {"id": "ja", "titel": "Ja, auf alles", "folge": "Mehr Einlösungen, weniger Gewinn."}],
    "empfehlung": {"id": "nein", "grund": "Der Sale ist schon knapp kalkuliert."},
    "tickets": [{"repo": "shop", "nr": 7}],
    "bilder": [],
}
GESTALTUNG = dict(GRUNDLAGE, art="gestaltung", frage="Welche Farbe soll das Logo haben?",
                  moeglichkeiten=[{"id": "blau", "titel": "Blau", "folge": "Ruhig, wie die Kasse."},
                                  {"id": "gruen", "titel": "Grün", "folge": "Frisch, passt zum Sale."}],
                  empfehlung={"id": "blau", "grund": "Passt zum bisherigen Auftritt."},
                  bilder=[{"titel": "Heute", "url": "https://example.org/heute.png"},
                          {"titel": "Vorschlag blau", "url": "https://example.org/blau.png"},
                          {"titel": "Vorschlag gruen", "url": "https://example.org/gruen.png"}])


@pytest.fixture
def node(tmp_path):
    """Kopien der Cockpit-Module in tmp_path; `lauf(module, ausdruck, **daten)` führt den Ausdruck in node aus."""
    def lauf(module, ausdruck, **daten):
        kuerzel = {"entscheidungen.js": "e", "grundlage.js": "g", "karte.js": "k"}
        for name in module:
            shutil.copy(COCKPIT / name, tmp_path / name)
        if "karte.js" in module and (COCKPIT / "grundlage.js").exists():  # karte.js darf grundlage.js benutzen
            shutil.copy(COCKPIT / "grundlage.js", tmp_path / "grundlage.js")
        importe = "".join(f"import * as {kuerzel[n]} from './{n}';\n" for n in module)
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs';\n" + importe +
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


# --- Befehl `entscheidung.py ablegen` (AC-1, AC-2, AC-3, AC-10) ---------------------------------------------

@pytest.fixture
def ablegen(tmp_path):
    """Ruft den Befehl mit eigenem Ordner und einem `hc`, das jeden Aufruf als JSON-Zeile protokolliert."""
    ordner, log = tmp_path / "entscheidungen", tmp_path / "hc.log"
    hc = tmp_path / "hc"
    hc.write_text(f"#!{sys.executable}\nimport json, os, sys\n"  # HC_FEHLER=n: der n-te Aufruf scheitert mit Exit 3
                  f"open({str(log)!r}, 'a', encoding='utf-8').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                  f"n = len(open({str(log)!r}, encoding='utf-8').read().splitlines())\n"
                  "if os.environ.get('HC_FEHLER') == str(n): print('hc kaputt'); sys.exit(3)\n", encoding="utf-8")
    hc.chmod(0o755)

    def lauf(*argumente, **extra):
        env = dict(os.environ, OPENSPEC_ENTSCHEIDUNGEN_DIR=str(ordner), HC=str(hc), HC_TERMINAL_ID="t6", HOME=str(tmp_path), **extra)
        r = subprocess.run([sys.executable, str(SKRIPT), "ablegen", *argumente], capture_output=True, text=True, timeout=30, env=env)
        aufrufe = [json.loads(z) for z in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
        dateien = sorted(ordner.glob("*.json")) if ordner.exists() else []
        return r, aufrufe, dateien
    lauf.ordner = ordner
    return lauf


def voll(**ohne):
    """Alle Pflichtteile; `ohne=...` lässt einen Teil weg, Werte ersetzen ihn."""
    teile = {"--id": ["1700000000"], "--frage": [GRUNDLAGE["frage"]], "--heute": [GRUNDLAGE["heute"]],
             "--danach": [GRUNDLAGE["danach"]], "--wegfall": [GRUNDLAGE["wegfall"]],
             "--moeglichkeit": [f"{m['id']}|{m['titel']}|{m['folge']}" for m in GRUNDLAGE["moeglichkeiten"]],
             "--empfehlung": ["nein"], "--grund": [GRUNDLAGE["empfehlung"]["grund"]], "--ticket": ["shop#7"],
             "--produktfrage": ["richtung|Ob Gutscheine auch im Sale gelten"], "--thema": ["Gutscheine im Sale"]}  # #1378: Thema Pflicht
    for k, v in ohne.items():
        teile["--" + k] = v
    return [x for k, werte in teile.items() for w in werte for x in (k, w)]


def labels(aufrufe):
    """Alle gesetzten Labels {schlüssel: wert} aus `hc label t6 k=v ...`."""
    erg = {}
    for a in aufrufe:
        assert a[0] == "label" and a[1] == "t6", a
        for paar in a[2:]:
            k, _, v = paar.partition("=")
            erg[k] = v
    return erg


class TestAblegen:
    def test_alle_pflichtteile_schreiben_datei_und_setzen_beide_labels(self, ablegen):  # AC-1
        r, aufrufe, dateien = ablegen(*voll())
        assert r.returncode == 0, r.stderr
        assert [d.name for d in dateien] == ["1700000000.json"]
        g = json.loads(dateien[0].read_text(encoding="utf-8"))
        for feld in ("version", "id", "art", "frage", "heute", "danach", "wegfall", "moeglichkeiten", "empfehlung", "tickets", "bilder"):
            assert feld in g, feld
        assert (g["id"], g["art"], g["frage"], g["heute"], g["danach"], g["wegfall"]) == (
            "1700000000", "frage", GRUNDLAGE["frage"], GRUNDLAGE["heute"], GRUNDLAGE["danach"], GRUNDLAGE["wegfall"])
        assert g["moeglichkeiten"] == GRUNDLAGE["moeglichkeiten"]
        assert g["empfehlung"] == GRUNDLAGE["empfehlung"]
        assert [(t["repo"], str(t["nr"])) for t in g["tickets"]] == [("shop", "7")] and g["bilder"] == []
        gesetzt = labels(aufrufe)
        assert gesetzt["openspec.frage.1700000000"] == GRUNDLAGE["frage"]
        pfad = Path(gesetzt["openspec.grundlage.1700000000"])
        assert pfad.is_absolute() and pfad.resolve() == dateien[0].resolve()

    def test_ohne_id_gilt_die_unixzeit(self, ablegen):  # AC-1
        vorher = int(time.time())
        r, aufrufe, [datei] = ablegen(*voll(id=[]))
        assert r.returncode == 0, r.stderr
        assert vorher <= int(datei.stem.split("-")[0]) <= int(time.time()) + 1  # beginnt mit Unixsekunden
        assert f"openspec.grundlage.{datei.stem}" in labels(aufrufe)

    def test_ohne_ticket_wird_seit_1378_abgewiesen(self, ablegen):  # AC-2, Migration #1378
        r, aufrufe, dateien = ablegen(*voll(ticket=[]), "--ohne-ticket")
        assert r.returncode == 1 and dateien == [] and aufrufe == []
        assert "--ohne-ticket" in r.stdout + r.stderr

    @pytest.mark.parametrize("weg, worte", [
        ("frage", ("frage",)), ("heute", ("heute",)), ("danach", ("danach",)), ("wegfall", ("wegf",)),
        ("empfehlung", ("empfehlung",)), ("grund", ("grund",)), ("ticket", ("ticket",)), ("thema", ("thema",)), ("produktfrage", ("produktfrage",)),
    ])
    def test_fehlender_teil_wird_genannt_ohne_datei_und_label(self, ablegen, weg, worte):  # AC-2
        r, aufrufe, dateien = ablegen(*voll(**{weg: []}))
        assert r.returncode != 0
        meldung = (r.stdout + r.stderr).lower()
        assert any(w in meldung for w in worte), meldung
        assert dateien == [] and aufrufe == []

    def test_eine_moeglichkeit_reicht_nicht(self, ablegen):  # AC-2
        r, aufrufe, dateien = ablegen(*voll(moeglichkeit=["nein|Nein, nur volle Preise|Der Gewinn bleibt."]))
        assert r.returncode != 0
        assert "glichkeit" in (r.stdout + r.stderr).lower()
        assert dateien == [] and aufrufe == []

    def test_mehr_als_eine_frage_wird_abgelehnt(self, ablegen):  # AC-10
        r, aufrufe, dateien = ablegen(*voll(frage=["Soll das Logo blau werden? Und die Schrift größer?"]))
        assert r.returncode != 0
        meldung = (r.stdout + r.stderr).lower()
        assert any(w in meldung for w in ("fragezeichen", "eine entscheidung", "eine frage", "mehr als ein")), meldung
        assert dateien == [] and aufrufe == []

    def gestaltung(self, *bilder):
        return [*voll(frage=[GESTALTUNG["frage"]], empfehlung=["blau"], grund=[GESTALTUNG["empfehlung"]["grund"]],
                      moeglichkeit=[f"{m['id']}|{m['titel']}|{m['folge']}" for m in GESTALTUNG["moeglichkeiten"]]),
                "--art", "gestaltung", *[x for b in bilder for x in ("--bild", f"{b['titel']}|{b['url']}")]]

    def test_gestaltung_mit_bildern_fuer_heute_und_jede_moeglichkeit(self, ablegen):  # AC-3
        r, aufrufe, [datei] = ablegen(*self.gestaltung(*GESTALTUNG["bilder"]))
        assert r.returncode == 0, r.stderr
        g = json.loads(datei.read_text(encoding="utf-8"))
        assert g["art"] == "gestaltung" and g["bilder"] == GESTALTUNG["bilder"]

    def test_gestaltung_ohne_bilder_wird_abgelehnt(self, ablegen):  # AC-3
        r, aufrufe, dateien = ablegen(*self.gestaltung())
        assert r.returncode != 0 and "bild" in (r.stdout + r.stderr).lower()
        assert dateien == [] and aufrufe == []

    def test_gestaltung_ohne_bild_fuer_eine_moeglichkeit_nennt_sie(self, ablegen):  # AC-3
        r, aufrufe, dateien = ablegen(*self.gestaltung(*GESTALTUNG["bilder"][:2]))
        assert r.returncode != 0 and "gruen" in (r.stdout + r.stderr).lower()
        assert dateien == [] and aufrufe == []

    def test_gestaltung_ohne_bild_fuer_heute_wird_abgelehnt(self, ablegen):  # AC-3
        r, aufrufe, dateien = ablegen(*self.gestaltung(*GESTALTUNG["bilder"][1:]))
        assert r.returncode != 0 and "heute" in (r.stdout + r.stderr).lower()
        assert dateien == [] and aufrufe == []

    def test_raeumt_dateien_aelter_als_30_tage_weg(self, ablegen):
        ablegen.ordner.mkdir(parents=True)
        alt, frisch = ablegen.ordner / "1600000000.json", ablegen.ordner / "1690000000.json"
        for datei, tage in ((alt, 31), (frisch, 1)):
            datei.write_text(json.dumps(dict(GRUNDLAGE, id=datei.stem)), encoding="utf-8")
            stempel = time.time() - tage * 86400
            os.utime(datei, (stempel, stempel))
        r, _, dateien = ablegen(*voll())
        assert r.returncode == 0, r.stderr
        assert [d.name for d in dateien] == ["1690000000.json", "1700000000.json"]


def test_leitstand_verweist_auf_den_befehl():
    assert "entscheidung.py ablegen" in (ROOT / "core/agents/leitstand.md").read_text(encoding="utf-8")


# --- grundlage.js (AC-4, AC-5) ---------------------------------------------------------------------------

GRUNDLAGE_JS = ["grundlage.js"]


def test_grundlage_js_ist_rein_ohne_import():
    quelle = (COCKPIT / "grundlage.js").read_text(encoding="utf-8")
    assert not [z for z in quelle.splitlines() if z.lstrip().startswith("import ")]


@braucht_node
class TestGrundlageJs:
    def test_antworten_aus_den_moeglichkeiten(self, node):  # AC-4
        a = node(GRUNDLAGE_JS, "return g.antworten(d.g);", g=GRUNDLAGE)
        assert [(x["n"], x["id"], x["text"], x["beschreibung"], x["empfohlen"]) for x in a] == [
            (1, "nein", "Nein, nur volle Preise", "Der Gewinn im Sale bleibt.", True),
            (2, "ja", "Ja, auf alles", "Mehr Einlösungen, weniger Gewinn.", False)]
        assert a[0]["grund"] == "Der Sale ist schon knapp kalkuliert." and not a[1].get("grund")

    def test_antworten_bei_gestaltung_heissen_vorschlag(self, node):  # AC-4
        a = node(GRUNDLAGE_JS, "return g.antworten(d.g);", g=GESTALTUNG)
        assert [(x["text"], x["empfohlen"]) for x in a] == [("Vorschlag 1: Blau", True), ("Vorschlag 2: Grün", False)]

    def test_vollstaendige_grundlage_hat_keine_luecken(self, node):  # AC-5
        assert node(GRUNDLAGE_JS, "return g.pruefen(d.g);", g=GRUNDLAGE) == []
        assert node(GRUNDLAGE_JS, "return g.pruefen(d.g);", g=GESTALTUNG) == []

    @pytest.mark.parametrize("feld, wort", [("heute", "Heute"), ("danach", "Danach"), ("wegfall", "wegf"), ("frage", "Frage")])
    def test_fehlender_teil_wird_benannt(self, node, feld, wort):  # AC-5
        fehlend = node(GRUNDLAGE_JS, "return g.pruefen(d.g);", g=dict(GRUNDLAGE, **{feld: ""}))
        assert len(fehlend) == 1 and wort in fehlend[0], fehlend

    def test_eine_moeglichkeit_und_fehlender_grund(self, node):  # AC-5
        fehlend = node(GRUNDLAGE_JS, "return g.pruefen(d.g);",
                       g=dict(GRUNDLAGE, moeglichkeiten=GRUNDLAGE["moeglichkeiten"][:1], empfehlung={"id": "nein", "grund": ""}))
        assert any("glichkeit" in t for t in fehlend) and any("Grund" in t for t in fehlend), fehlend

    @pytest.mark.parametrize("roh", [None, {}, "kein json", 42])
    def test_fehlende_oder_unlesbare_grundlage_meldet_alle_pflichtteile(self, node, roh):  # AC-5
        fehlend = node(GRUNDLAGE_JS, "return g.pruefen(d.g);", g=roh)
        for wort in ("Frage", "Heute", "Danach", "wegf", "glichkeit", "Empfehlung"):
            assert any(wort in t for t in fehlend), (wort, fehlend)


# --- karte.js (AC-6 bis AC-9) ----------------------------------------------------------------------------

KARTE_JS = ["karte.js"]
KARTE = "return k.kartenmodell(d.a);"


def issue(nr, titel, ziel=None):
    """Wie ausIssue() aus issue.js: kurz ist die Zusammenfassung (#1283) oder null."""
    kurz = {"ziel": ziel, "warum": "Erfunden.", "aendert": ["Etwas"], "nicht": "Nichts Besonderes."} if ziel else None
    return {"nr": str(nr), "titel": titel, "url": f"https://example.org/shop/issues/{nr}", "kurz": kurz}


def karte(node, **a):
    a = {"grundlage": GRUNDLAGE, "zusammenfassungen": {}, "rechner": "iMac", "erreichbar": True, "gesucht": True, **a}
    return node(KARTE_JS, KARTE, a=a)


@braucht_node
class TestKarte:
    def test_abschnitte_in_der_reihenfolge_des_aufbaus(self, node):  # AC-6
        m = karte(node)
        assert m["art"] == "karte"
        assert [x["titel"] for x in m["abschnitte"]] == ["Heute", "Danach", "Was wegfällt", "Möglichkeiten", "Empfehlung"]
        heute, danach, wegfall, moeglich, empfehlung = (x["text"] for x in m["abschnitte"])
        assert GRUNDLAGE["heute"] in heute and "weil der Sale am Montag startet" in heute  # warum die Frage jetzt ansteht
        assert GRUNDLAGE["danach"] in danach and GRUNDLAGE["wegfall"] in wegfall
        for mg in GRUNDLAGE["moeglichkeiten"]:
            assert mg["titel"] in moeglich and mg["folge"] in moeglich
        assert "Nein, nur volle Preise" in empfehlung and GRUNDLAGE["empfehlung"]["grund"] in empfehlung

    def test_bilder_mit_titel_und_adresse(self, node):  # AC-6
        m = karte(node, grundlage=GESTALTUNG)
        assert m["art"] == "karte"
        assert [(b["titel"], b["url"]) for b in m["bilder"]] == [(b["titel"], b["url"]) for b in GESTALTUNG["bilder"]]
        assert karte(node)["bilder"] == []

    def test_fehlende_grundlage_zeigt_den_kasten(self, node):  # AC-7
        for a in ({"grundlage": None, "gesucht": True}, {"grundlage": None, "gesucht": False}):  # ohne Label genauso
            m = karte(node, **a)
            assert m["art"] == "fehlt", a
            assert m["kasten"]["text"] == "Hier fehlt die Grundlage."
            assert m["kasten"]["knoepfe"] == ["Grundlage anfordern", "Trotzdem antworten"]
            assert any("Heute" in t for t in m["kasten"]["fehlend"]) and any("Empfehlung" in t for t in m["kasten"]["fehlend"])

    def test_unvollstaendige_grundlage_nennt_nur_das_fehlende(self, node):  # AC-7
        m = karte(node, grundlage=dict(GRUNDLAGE, danach=""))
        assert m["art"] == "fehlt" and len(m["kasten"]["fehlend"]) == 1 and "Danach" in m["kasten"]["fehlend"][0]

    def test_tickets_mit_titel_und_ziel(self, node):  # AC-8
        z = {"shop#7": issue(7, "Gutscheine im Sale", "Gutscheine gelten auch im Sale.")}
        m = karte(node, zusammenfassungen=z)
        [t] = m["tickets"]
        assert (t["kopf"], t["titel"], t["ziel"], t["oeffnen"]) == (
            "#7 · shop", "Gutscheine im Sale", "Gutscheine gelten auch im Sale.", "Ganzes Issue öffnen")

    def test_ohne_ticket(self, node):  # AC-8
        m = karte(node, grundlage=dict(GRUNDLAGE, tickets=[]))
        assert not [t for t in m["tickets"] if isinstance(t, dict) and t.get("kopf")]
        assert "Claude hat kein Ticket genannt." in json.dumps(m, ensure_ascii=False)

    def test_ticket_ohne_zusammenfassung(self, node):  # AC-8
        for z in ({}, {"shop#7": issue(7, "Gutscheine im Sale")}):
            [t] = karte(node, zusammenfassungen=z)["tickets"]
            assert t["kopf"] == "#7 · shop" and t["oeffnen"] == "Ganzes Issue öffnen"
            assert "Claude hat dieses Ticket noch nicht zusammengefasst." in json.dumps(t, ensure_ascii=False)
            assert not t.get("ziel")

    def test_rechner_nicht_erreichbar(self, node):  # AC-9
        m = karte(node, grundlage=None, erreichbar=False, rechner="MacBook")
        assert m["art"] == "unerreichbar"
        assert m["unerreichbar"] == "Die Grundlage lässt sich gerade nicht laden. MacBook antwortet nicht."


# --- entscheidungen.js: Grundlage am Stapel und Zustellung über die Karte (AC-11) ---------------------------

SEIT = JETZT // 1000
FRAGE_LABEL, GRUNDLAGE_LABEL = f"openspec.frage.{SEIT - 60}", f"openspec.grundlage.{SEIT - 60}"
PFAD = "/Users/beispiel/.openspec/entscheidungen/123.json"
STAPEL = "return e.stapel(d.s, {}, { jetzt, lebend: new Set(d.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) });"
ZUSTELLEN = """const [x] = e.stapel(d.s, {}, { jetzt, lebend: new Set(d.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) }), rufe = [];
const hc = async a => { rufe.push(a.join(" ")); if (a[0] === "get") return { code: 0, stdout: JSON.stringify(d.stand) }; return { code: 0, stdout: "" }; };
return [await e.zustellen(x, d.wahl, { hc, schlafen: async () => {} }), rufe.filter(r => !r.startsWith("get"))];"""


def leitstand(mit_grundlage=True):
    s = sitzung("t6", status="working", report=None, rolle="leitstand")
    s["terminal"]["labels"][FRAGE_LABEL] = GRUNDLAGE["frage"]
    if mit_grundlage:
        s["terminal"]["labels"][GRUNDLAGE_LABEL] = PFAD
    return s


@braucht_node
class TestStapelMitGrundlage:
    def test_grundlage_haengt_am_eintrag(self, node):  # AC-11
        [x] = node(["entscheidungen.js"], STAPEL, s=[leitstand()])  # das Grundlage-Label ist keine eigene Frage
        assert x["frage"] == GRUNDLAGE["frage"] and x["grundlagePfad"] == PFAD

    def test_ohne_grundlage_label_kein_pfad(self, node):  # AC-7, AC-11
        [x] = node(["entscheidungen.js"], STAPEL, s=[leitstand(mit_grundlage=False)])
        assert not x.get("grundlagePfad")

    def test_antwort_ueber_die_karte_leert_beide_labels(self, node):  # AC-11
        stand = {"state": "live", "turn": 9, "status": {"state": "working", "app": "claude-code", "msg": "x"},
                 "labels": {FRAGE_LABEL: GRUNDLAGE["frage"], GRUNDLAGE_LABEL: PFAD}}
        erg, rufe = node(["entscheidungen.js"], ZUSTELLEN, s=[leitstand()], stand=stand, wahl={"text": "Nein, nur volle Preise"})
        assert erg == "gesendet"
        assert rufe[0] == f"send --json t6 Antwort auf deine Frage „{GRUNDLAGE['frage']}“: Nein, nur volle Preise"
        geleert = {w for r in rufe[1:] if r.startswith("label t6 ") for w in r.split(" ")[2:]}
        assert {f"{FRAGE_LABEL}=", f"{GRUNDLAGE_LABEL}="} <= geleert, rufe


class TestMainEinbindung:  # nötigste Einbindung in main.js (AC-6, AC-7)
    def test_main_laedt_karte_und_grundlage(self):
        main = (COCKPIT / "main.js").read_text(encoding="utf-8")
        assert re.search(r"""from\s+["']\./karte\.js["']""", main) and re.search(r"""from\s+["']\./grundlage\.js["']""", main)
        for text in ("Grundlage anfordern", "Trotzdem antworten", "kartenmodell(", "grundlagePfad"):
            assert text in main, text


@braucht_node
def test_antwortknopf_der_karte_sendet_den_titel(node):  # AC-4, AC-11: Klick liefert { antwort }, nicht { text }
    stand = {"state": "live", "turn": 9, "status": {"state": "working", "app": "claude-code", "msg": "x"},
             "labels": {FRAGE_LABEL: GRUNDLAGE["frage"], GRUNDLAGE_LABEL: PFAD}}
    wahl = {"antwort": {"n": 1, "id": "nein", "text": "Nein, nur volle Preise", "empfohlen": True}}
    erg, rufe = node(["entscheidungen.js"], ZUSTELLEN, s=[leitstand()], stand=stand, wahl=wahl)
    assert erg == "gesendet" and rufe[0].endswith("„: Nein, nur volle Preise".replace("„", "“"))


# --- Härtung nach Adversary Runde 1 ------------------------------------------------------------------------

class TestAblegenHaertung:
    def ohne_id(self):
        return voll(id=[])

    def test_standard_id_eindeutig_auch_in_derselben_sekunde(self, ablegen):  # F1
        for _ in range(3):
            assert ablegen(*self.ohne_id())[0].returncode == 0
        _, aufrufe, dateien = ablegen(*self.ohne_id())
        assert len(dateien) == 4 and len({d.stem for d in dateien}) == 4
        assert all(re.fullmatch(r"\d{10}(-[a-z0-9]+)?", d.stem) for d in dateien)

    def test_vorhandene_id_wird_abgelehnt(self, ablegen):  # F1
        assert ablegen(*voll())[0].returncode == 0
        r, aufrufe, dateien = ablegen(*voll(heute=["Etwas anderes."]))
        assert r.returncode != 0 and "1700000000" in r.stdout + r.stderr
        assert len(aufrufe) == 2  # nur die beiden Labels des ersten Laufs
        assert json.loads(dateien[0].read_text(encoding="utf-8"))["heute"] == GRUNDLAGE["heute"]

    @pytest.mark.parametrize("schlecht", ["../weg", "a b", "x/y", "", "ä"])
    def test_id_nur_einfache_zeichen(self, ablegen, schlecht):  # F2
        r, aufrufe, dateien = ablegen(*voll(id=[schlecht]))
        assert r.returncode != 0 and aufrufe == [] and dateien == []
        assert not list(ablegen.ordner.parent.glob("weg*"))

    def test_labelfehler_raeumt_datei_und_labels_weg(self, ablegen):  # F3
        r, aufrufe, dateien = ablegen(*voll(), HC_FEHLER="2")
        assert r.returncode != 0 and dateien == []
        meldung = r.stdout + r.stderr
        assert "3" in meldung and "hc kaputt" in meldung
        gesetzt = labels(aufrufe)
        assert gesetzt["openspec.frage.1700000000"] == "" and gesetzt.get("openspec.grundlage.1700000000", "") == ""

    def test_bild_gehoert_nur_zum_ganzen_wort(self, ablegen):  # F4
        bilder = [GESTALTUNG["bilder"][0], {"titel": "Vorschlag hellblau", "url": "https://example.org/hb.png"}, GESTALTUNG["bilder"][2]]
        r, aufrufe, dateien = ablegen(*TestAblegen.gestaltung(None, *bilder))
        assert r.returncode != 0 and "blau" in (r.stdout + r.stderr).lower() and dateien == []
        bilder[1] = {"titel": "Vorschlag BLAU", "url": "https://example.org/b.png"}
        assert ablegen(*TestAblegen.gestaltung(None, *bilder))[0].returncode == 0

    def test_doppelte_moeglichkeit_wird_abgelehnt(self, ablegen):  # F5
        r, aufrufe, dateien = ablegen(*voll(moeglichkeit=["nein|Nein|Gewinn bleibt.", "nein|Doch nein|Anders."]))
        assert r.returncode != 0 and "nein" in (r.stdout + r.stderr).lower() and dateien == [] and aufrufe == []

    @pytest.mark.parametrize("url", ["javascript:alert(1)", "file:///etc/passwd", "ftp://example.org/x.png"])
    def test_bild_nur_mit_webadresse(self, ablegen, url):  # F6
        bilder = [dict(GESTALTUNG["bilder"][0], url=url), *GESTALTUNG["bilder"][1:]]
        r, aufrufe, dateien = ablegen(*TestAblegen.gestaltung(None, *bilder))
        assert r.returncode != 0 and dateien == [] and aufrufe == []

    def test_ungueltiges_ticket_auch_mit_ohne_ticket(self, ablegen):  # F8
        for argumente in (voll(ticket=["shop7"]), [*voll(ticket=["shop#sieben"]), "--ohne-ticket"]):
            r, aufrufe, dateien = ablegen(*argumente)
            assert r.returncode != 0 and "ticket" in (r.stdout + r.stderr).lower() and dateien == [], argumente

    def test_breites_fragezeichen_zaehlt(self, ablegen):  # F8
        r, aufrufe, dateien = ablegen(*voll(frage=["Logo blau？ Schrift größer?"]))
        assert r.returncode != 0 and dateien == []


@braucht_node
def test_karte_gibt_nur_webadressen_weiter(node):  # F6
    g = dict(GESTALTUNG, bilder=[{"titel": "Heute", "url": "javascript:alert(1)"}, *GESTALTUNG["bilder"][1:]])
    z = {"shop#7": dict(issue(7, "Gutscheine im Sale", "Ziel."), url="file:///etc/passwd")}
    m = karte(node, grundlage=g, zusammenfassungen=z)
    assert all(re.match(r"https?://", b["url"]) for b in m["bilder"]) and len(m["bilder"]) == 2
    assert not m["tickets"][0]["url"]


def test_main_oeffnet_nur_webadressen():  # F6
    main = (COCKPIT / "main.js").read_text(encoding="utf-8")
    for aufruf in ("cx.open_url(b.url)", "cx.open_url(tk.url)"):
        for stelle in [i for i in range(len(main)) if main.startswith(aufruf, i)]:
            davor = main[max(0, stelle - 60):stelle]
            assert "https?" in davor or "web(" in davor, main[stelle - 60:stelle + 20]
