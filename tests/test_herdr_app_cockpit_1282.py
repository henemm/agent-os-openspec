"""Cockpit-Übersicht nach Epics (#1282, Teil 1): Epic-Zeilen samt Unter-Epics, Sichtbarkeit, ruhende Projekte,
„Ohne Epic“, Kachel, Hilfetext, Wort „Epic“ statt „Vorhaben“. Logik über node; nur erfundene Daten."""
import json
import os
import re
import shutil
import subprocess

import pytest

from test_herdr_app_cockpit_1229 import CORE, JETZT, NODE, braucht_node, sitzung

COCKPIT = CORE / "openspec-cockpit"


@pytest.fixture
def jsb(tmp_path):
    """Wie `js` aus 1229, zusätzlich backlog.js und balken.js (modell.js darf beide importieren)."""
    for name, quelle in {"entscheidungen.js": "openspec-cockpit/entscheidungen.js", "modell.js": "openspec-cockpit/modell.js",
                         "backlog.js": "openspec-cockpit/backlog.js", "balken.js": "openspec-cockpit/balken.js",
                         "projekte.js": "openspec-projekte/modell.js", "lagebild.js": "openspec-tickets/lagebild.js"}.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as e from './entscheidungen.js'; import * as m from './modell.js';\n"
            "import * as bl from './backlog.js'; import * as ba from './balken.js';\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def teil(n, fertig=False):
    return {"number": n, "title": f"Teil {n}", "state": "CLOSED" if fertig else "OPEN"}


def epic(n, titel, repo, teile):
    return {"number": n, "title": f"Epic: {titel}", "repository": {"name": repo}, "subIssues": {"nodes": teile}}


def antwort(epics, heute=()):
    return json.dumps({"data": {"epics": {"nodes": list(epics)}, "heute": {"nodes": list(heute)}}})


# shop: „Bezahlen“ hat 8 Teile (3 fertig), eines davon ist das Unter-Epic „Gutscheine“ mit 3 Teilen (1 fertig).
# Wie im Entwurf: Cockpit zählt über die Blätter „4 von 10“, nicht „3 von 8“.
BEZAHLEN = epic(20, "Bezahlen", "shop", [teil(115, True), teil(120), teil(118), teil(121), teil(130), teil(116, True), teil(117, True), teil(119)])
GUTSCHEINE = epic(130, "Gutscheine", "shop", [teil(131, True), teil(132), teil(133)])
SUCHE = epic(10, "Suche", "shop", [teil(11, True)])
HEUTE = [{"number": 115, "title": "Kartenzahlung", "closedAt": "2026-12-18T18:55:00Z", "repository": {"name": "shop"}},
         {"number": 3, "title": "Logo", "closedAt": "2026-12-18T10:00:00Z", "repository": {"name": "Foto_Buch"}}]
SHOP = antwort([SUCHE, BEZAHLEN, GUTSCHEINE], HEUTE)

BILD = ("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, m.ausGithub(d.gh));"
        " b.stapel = s.length; return b;")


def projekt(b, name):
    return next(p for p in b["projekte"] if p["name"] == name)


def nrs(zeilen):
    return [z["nr"] for z in zeilen]


@braucht_node
class TestUnterEpics:
    def test_ausgithub_behaelt_unter_epics_beim_eltern_epic(self, jsb):  # AC-2
        g = jsb("return m.ausGithub(d.gh);", gh=SHOP)
        assert sorted(e["nr"] for e in g["epics"]) == ["10", "20"]  # Gutscheine ist keine eigene Spitze
        bezahlen = next(e for e in g["epics"] if e["nr"] == "20")
        assert [(u["nr"], u["titel"]) for u in bezahlen["unter"]] == [("130", "Gutscheine")]
        assert next(e for e in g["epics"] if e["nr"] == "10")["unter"] == []

    def test_epic_zeilen_mit_unter_epic_direkt_darunter(self, jsb):  # AC-2
        s = [sitzung("t2", status="working", ticket="118")]
        shop = projekt(jsb(BILD, s=s, gh=SHOP), "shop")
        zeilen = shop["epics"]
        assert [(z["nr"], z["tiefe"]) for z in zeilen][:2] == [("20", 0), ("130", 1)]
        assert sorted((z["nr"], z["tiefe"]) for z in zeilen) == [("10", 0), ("130", 1), ("20", 0)]
        assert "vorhaben" not in shop

    def test_zaehlung_ueber_die_blaetter_wie_im_backlog(self, jsb):  # AC-2, gleiche Zahl wie fortschritt()
        s = [sitzung("t2", status="working", ticket="118"), sitzung("t4", status="working", ticket="132")]
        zeilen = {z["nr"]: z for z in projekt(jsb(BILD, s=s, gh=SHOP), "shop")["epics"]}
        b, g, su = zeilen["20"], zeilen["130"], zeilen["10"]
        assert (b["titel"], b["fertig"], b["inArbeit"], b["gesamt"]) == ("Bezahlen", 4, 2, 10)
        assert (g["titel"], g["fertig"], g["inArbeit"], g["gesamt"]) == ("Gutscheine", 1, 1, 3)
        assert (su["fertig"], su["inArbeit"], su["gesamt"]) == (1, 0, 1)
        # Gegenprobe mit fortschritt() aus backlog.js auf demselben Baum
        baum = {"fertig": 3, "gesamt": 8, "issues": [{"stand": "läuft"}],
                "unter": [{"fertig": 1, "gesamt": 3, "issues": [{"stand": "läuft"}], "unter": []}]}
        z = jsb("return bl.fortschritt(d.baum);", baum=baum)
        assert (z["fertig"], z["inArbeit"], z["gesamt"]) == (b["fertig"], b["inArbeit"], b["gesamt"])

    def test_frage_und_arbeit_stehen_beim_epic_zu_dem_sie_gehoeren(self, jsb):  # Entwurf A
        s = [sitzung("t1", seit=3, ticket="120"), sitzung("t2", status="working", ticket="118"),
             sitzung("t4", status="working", ticket="132")]
        zeilen = {z["nr"]: z for z in projekt(jsb(BILD, s=s, gh=SHOP), "shop")["epics"]}
        b, g, su = zeilen["20"], zeilen["130"], zeilen["10"]
        assert [x["ticket"] for x in b["wartet"]] == ["120"] and [x["address"] for x in b["laeuft"]] == ["t2"]
        assert [x["address"] for x in g["laeuft"]] == ["t4"] and g["wartet"] == []
        assert (b["aktiv"], g["aktiv"], su["aktiv"]) == (True, True, False)
        assert b["naechstes"]["nr"] == "121" and su["naechstes"] is None

    def test_sitzung_am_epic_selbst_gehoert_zum_epic(self, jsb):
        s = [sitzung("t2", status="working", ticket="10")]
        zeilen = {z["nr"]: z for z in projekt(jsb(BILD, s=s, gh=SHOP), "shop")["epics"]}
        assert [x["address"] for x in zeilen["10"]["laeuft"]] == ["t2"] and zeilen["10"]["aktiv"] is True


def viele_epics(repo, n, start=40):
    return [epic(start + i, f"Thema {i}", repo, [teil(start * 10 + i * 2, True), teil(start * 10 + i * 2 + 1)]) for i in range(n)]


@braucht_node
class TestSichtbarkeit:
    def test_hoechstens_zwei_zeilen_unter_epic_zaehlt_mit(self, jsb):  # AC-3, seit #1371 zwei Zeilen
        gh = antwort([SUCHE, BEZAHLEN, GUTSCHEINE, *viele_epics("shop", 2)])
        shop = projekt(jsb(BILD, s=[sitzung("t2", status="working", ticket="118")], gh=gh), "shop")
        assert len(shop["epics"]) == 5
        assert nrs(shop["sichtbar"]) == ["20", "130"]  # aktiv zuerst, Unter-Epic direkt darunter
        assert (shop["weitere"], shop["fussText"]) == (3, "+ 3 weitere Epics")

    def test_aktive_zuerst_auch_wenn_sie_spaet_kommen(self, jsb):  # AC-3
        epics = viele_epics("shop", 5)
        s = [sitzung("t2", status="working", ticket=str(epics[4]["number"]))]
        shop = projekt(jsb(BILD, s=s, gh=antwort(epics)), "shop")
        assert nrs(shop["sichtbar"])[0] == str(epics[4]["number"]) and len(shop["sichtbar"]) == 2

    def test_frage_vor_arbeit_rest_in_der_fusszeile(self, jsb):  # AC-3, seit #1371 keine Ausnahme über die Zeilenzahl
        epics = viele_epics("shop", 5)
        offen = [str(e["subIssues"]["nodes"][1]["number"]) for e in epics]  # je Epic ein offenes Teil
        s = [sitzung("t1", seit=3, ticket=offen[3])] + [sitzung(f"t{i}", status="working", ticket=offen[i]) for i in (0, 1, 2)]
        shop = projekt(jsb(BILD, s=s, gh=antwort(epics)), "shop")
        assert nrs(shop["sichtbar"]) == [str(epics[3]["number"]), str(epics[0]["number"])]
        assert (shop["weitere"], shop["fussText"]) == (3, "+ 3 weitere Epics")

    def test_bis_zwei_zeilen_keine_weiteren(self, jsb):
        shop = projekt(jsb(BILD, s=[sitzung("t2", status="working", ticket="118")], gh=antwort([SUCHE, BEZAHLEN])), "shop")
        assert len(shop["sichtbar"]) == 2 and shop["weitere"] == 0 and shop["fussText"] == "Alle Epics sichtbar"


@braucht_node
class TestRuhendUndOhneEpic:
    def test_ruhendes_projekt_eine_zeile(self, jsb):  # AC-4
        gh = antwort([SUCHE, BEZAHLEN, GUTSCHEINE, *viele_epics("garten", 5, start=60), *viele_epics("bad", 1, start=80)], HEUTE)
        s = [sitzung("t2", status="working", ticket="118"), sitzung("t3", status="idle", projekt="foto-buch", ticket="")]
        b = jsb(BILD, s=s, gh=gh)
        assert projekt(b, "garten")["ruhText"] == "ruht · 5 Epics, keines in Arbeit"
        assert projekt(b, "bad")["ruhText"] == "ruht · 1 Epic, nicht in Arbeit"
        assert projekt(b, "foto-buch")["ruhText"].endswith(" · kein Epic offen")  # nur heute Fertiges, kein Epic
        assert not projekt(b, "shop").get("ruhText")  # dort läuft etwas
        assert len(projekt(b, "garten")["epics"]) == 5  # Epics bleiben für das Aufklappen erhalten

    def test_ohne_epic_geht_nichts_verloren(self, jsb):  # AC-5
        s = [sitzung("t1", seit=3, ticket=""), sitzung("t5", seit=4, ticket="999"),
             sitzung("t2", status="working", ticket="118"), sitzung("t6", status="working", ticket="777")]
        b = jsb(BILD, s=s, gh=SHOP)
        shop = projekt(b, "shop")
        ohne = shop["ohneEpic"]
        assert sorted(x["sitzung"]["address"] for x in ohne["wartet"]) == ["t1", "t5"]
        assert [x["address"] for x in ohne["laeuft"]] == ["t6"]
        bei_epics = sum(len(z["wartet"]) for z in shop["epics"]), sum(len(z["laeuft"]) for z in shop["epics"])
        assert bei_epics[0] + len(ohne["wartet"]) == b["stapel"] == 2
        assert bei_epics[1] + len(ohne["laeuft"]) == len(shop["laeuft"]) == 2


@braucht_node
class TestKachelUndHilfe:
    def test_kachel_offen_ohne_doppelzaehlung(self, jsb):  # AC-7
        b = jsb(BILD, s=[sitzung("t2", status="working", ticket="118")], gh=SHOP)
        offen = next(z for z in b["zahlen"] if z["id"] == "offen")
        # Bezahlen 4/10 (enthält Gutscheine 1/3), Suche 1/1; zwei offene Epics (das Unter-Epic zählt nicht extra)
        assert (offen["n"], offen["text"], offen["zusatz"]) == (5, "von 11 fertig", "in 2 offenen Epics")

    def test_filter_offen_mit_epics(self, jsb):
        names = jsb("const b = m.cockpit([], [], m.ausGithub(d.gh)); return m.gefiltert(b.projekte, 'offen').map(p => p.name);", gh=SHOP)
        assert names == ["shop"]

    def test_hilfetext_im_klartext(self, jsb):  # AC-6, Texte aus dem Entwurf
        zeile = {"fertig": 4, "inArbeit": 1, "gesamt": 10, "wartet": [{"ticket": "120"}]}
        erst = lambda h: h[0] if isinstance(h, list) else h  # noqa: E731  Text, ggf. mit Legende dahinter
        assert erst(jsb("return m.epicHilfe(d.z);", z=zeile)) == "4 fertig, 1 in Arbeit, 5 offen, davon wartet 1 auf dich"
        assert erst(jsb("return m.epicHilfe(d.z);", z=dict(zeile, wartet=[]))) == "4 fertig, 1 in Arbeit, 5 offen"
        voll = {"fertig": 12, "inArbeit": 0, "gesamt": 12, "wartet": []}
        assert erst(jsb("return m.epicHilfe(d.z);", z=voll)) == "12 fertig. Das Epic selbst ist noch offen."


class TestTexte:
    def quelle(self, name):
        return (COCKPIT / name).read_text(encoding="utf-8")

    def test_kein_vorhaben_mehr_in_der_oberflaeche(self):  # AC-1
        for name in ("main.js", "modell.js"):
            assert not re.search(r"vorhaben", self.quelle(name), re.IGNORECASE), name
        assert "Teilaufgaben" not in self.quelle("modell.js")

    def test_neue_texte_aus_dem_entwurf(self):  # AC-1, AC-3, AC-5, AC-6
        main = self.quelle("main.js") + self.quelle("leiste.js")  # #1334: Landkarte und Leiste liegen in leiste.js
        beide = main + self.quelle("modell.js")
        assert re.search(r"[Kk]ein Epic offen", beide)
        for text in ("Projekt und Epics", "Braucht dich", "Läuft gerade", "Als Nächstes", "weniger zeigen", "Ohne Epic"):
            assert text in main, text
        for wort in ('"fertig"', '"in Arbeit"', '"offen"'):  # Legende unten
            assert wort in main, wort
