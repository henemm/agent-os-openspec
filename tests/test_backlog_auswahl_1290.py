"""Backlog im Cockpit (#1290): Auswertung folgt der Auswahl, Fortschrittsbalken je Epic. Reine Logik über node, erfundene Daten."""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE, SKRIPT = ROOT / "core/herdr-app", ROOT / "scripts/herdr_app_cockpit.py"
MOD = CORE / "openspec-cockpit"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
TAG = 86_400_000
JETZT = 20_000 * TAG


@pytest.fixture
def js(tmp_path):
    for name, quelle in {"backlog.js": "openspec-cockpit/backlog.js", "balken.js": "openspec-cockpit/balken.js",
                         "projekte.js": "openspec-projekte/modell.js", "lagebild.js": "openspec-tickets/lagebild.js"}.items():
        if (CORE / quelle).exists():
            shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as b from './backlog.js';\n"
            "const k = await import('./balken.js').catch(() => ({}));\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            "const id = i => `${i.repo}#${i.nr}`;\n"
            "const alle = ps => b.alleIssues(ps);\n"
            "const epic = (ps, repo, nr) => { const f = es => es.flatMap(e => [e, ...f(e.unter)]); return f(ps.flatMap(p => p.epics)).find(e => id(e) === `${repo}#${nr}`); };\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def issue(repo, nr, *labels, epic=None, kinder=False):
    epic_repo, epic_nr = epic if epic else (None, None)
    return {"repo": repo, "nr": str(nr), "titel": f"Aufgabe {nr}", "erstellt": JETZT - 5 * TAG, "labels": list(labels),
            "epicRepo": epic_repo, "epicNr": None if epic_nr is None else str(epic_nr), "hatKinder": kinder}


def repo(name, liste, summen=None, gesamt=None, weiter=None):
    n = len(liste) if gesamt is None else gesamt
    return {"name": name, "gesamt": n, "geladen": len(liste), "weiter": weiter, "issues": liste, "summen": summen or {}}


def sitzung(r, ticket, status="working"):
    return {"address": f"t{ticket}", "status": status, "repo": r, "projekt": r, "ticket": str(ticket)}


# shop#1 Epic: 5 Teile, 2 fertig (offen geladen: Unter-Epic #2, #4, lager#7). shop#2 Unter-Epic: 3 Teile, 1 fertig (offen geladen: #3).
# shop#5 ohne Epic. shop#9 leeres Epic. shop#10 Epic: 12 von 12 fertig, noch offen. lager#8 ohne Epic.
SHOP = [issue("shop", 1, "epic"), issue("shop", 2, epic=("shop", 1), kinder=True), issue("shop", 3, "bug", epic=("shop", 2)),
        issue("shop", 4, epic=("shop", 1)), issue("shop", 5), issue("shop", 9, "epic"), issue("shop", 10, "epic")]
LAGER = [issue("lager", 7, epic=("shop", 1)), issue("lager", 8)]
SUMMEN = {"shop#1": {"gesamt": 5, "fertig": 2}, "shop#2": {"gesamt": 3, "fertig": 1}, "shop#10": {"gesamt": 12, "fertig": 12}}
GH = {"repos": [repo("shop", SHOP, SUMMEN), repo("lager", LAGER)]}
GL = "const ps = b.gliedern(d.gh, d.s ?? [], d.st ?? [], jetzt, {});"


@braucht_node
class TestAuswahl:  # AC-1, AC-2
    def ids(self, js, projekt=None, wahl=None, **extra):
        return js(GL + " const a = b.auswahl(ps, d.p, d.w); return [a.art, a.menge.map(id).sort(), a.projekt ?? null, a.epic ?? null];",
                  gh=GH, p=projekt, w=wahl, **extra)

    def test_nichts_gewaehlt_alle_projekte(self, js):
        art, menge, *_ = self.ids(js)
        assert art == "alle" and len(menge) == 9

    def test_projekt_nur_dieses_projekt(self, js):
        art, menge, projekt, _ = self.ids(js, projekt="lager")
        assert (art, menge, projekt) == ("projekt", ["lager#8"], "lager")

    def test_projekt_mit_ohne_epic_und_unter_epics(self, js):
        art, menge, *_ = self.ids(js, projekt="shop")
        assert art == "projekt" and {"shop#2", "shop#3", "shop#5"} <= set(menge) and "lager#8" not in menge

    def test_projekt_rechnet_nach_baum_mit_teil_aus_fremdem_repo(self, js):
        # lager#7 hängt unter shop#1: es gehört zum Baum von „shop“, nicht zu „lager“; Projektzeile und Auswertung zählen gleich.
        art, menge, *_ = self.ids(js, projekt="shop")
        assert art == "projekt" and "lager#7" in menge
        zeile = js(GL + " return ps.map(p => [p.name, p.offen]);", gh=GH)
        assert dict(zeile)["shop"] == len(menge) and dict(zeile)["lager"] == 1

    def test_issue_ohne_epic_rechnet_nach_baum_des_projekts(self, js):
        art, menge, *_ = self.ids(js, wahl={"repo": "shop", "nr": "5"})
        assert art == "issue-ohne-epic" and "lager#7" in menge and "lager#8" not in menge

    def test_epic_samt_unter_epic_ohne_sich_selbst(self, js):
        art, menge, projekt, epic = self.ids(js, wahl={"repo": "shop", "nr": "1"})
        assert (art, menge, epic) == ("epic", ["lager#7", "shop#2", "shop#3", "shop#4"], "shop#1") and projekt == "shop"

    def test_issue_mit_epic_gilt_sein_epic(self, js):
        art, menge, _, epic = self.ids(js, wahl={"repo": "shop", "nr": "3"})
        assert (art, menge, epic) == ("issue", ["shop#3"], "shop#2")

    def test_issue_ohne_epic_gilt_sein_projekt(self, js):
        art, menge, projekt, epic = self.ids(js, wahl={"repo": "lager", "nr": "8"})
        assert art == "issue-ohne-epic" and menge == ["lager#8"] and projekt == "lager" and epic is None

    def test_gleiche_nummer_in_anderem_repo_zaehlt_nicht(self, js):
        art, menge, *_ = self.ids(js, wahl={"repo": "lager", "nr": "3"})
        assert art == "alle" and len(menge) == 9

    def test_verschwundenes_issue_faellt_zurueck(self, js):
        assert self.ids(js, wahl={"repo": "shop", "nr": "999"})[0] == "alle"

    def test_verteilungen_summieren_sich_je_auswahl(self, js):
        erg = js(GL + " const a = b.auswahl(ps, null, {repo:'shop', nr:'1'}); const z = b.auswertung(a.menge);"
                 " return [a.menge.length, Object.values(z).map(v => Object.values(v).reduce((s, x) => s + x, 0))];", gh=GH)
        assert erg == [4, [4, 4, 4, 4]]


@braucht_node
class TestFortschritt:  # AC-3
    def fp(self, js, nr, s=None, repo_="shop"):
        return js(GL + f" return b.fortschritt(epic(ps, '{repo_}', '{nr}'));", gh=GH, s=s or [])

    def test_unter_epic_zaehlt_ueber_seine_blaetter(self, js):
        assert self.fp(js, 1) == {"fertig": 3, "inArbeit": 0, "offen": 4, "gesamt": 7}

    def test_in_arbeit_nur_aus_laufender_sitzung_mit_repo_und_nummer(self, js):
        erg = self.fp(js, 1, s=[sitzung("shop", 4), sitzung("lager", 3), sitzung("shop", 3, status="idle")])
        assert erg == {"fertig": 3, "inArbeit": 1, "offen": 3, "gesamt": 7}

    def test_in_arbeit_im_unter_epic_zaehlt_mit(self, js):
        assert self.fp(js, 1, s=[sitzung("shop", 3)])["inArbeit"] == 1

    def test_offene_frage_zaehlt_als_in_arbeit(self, js):
        erg = js(GL + " return b.fortschritt(epic(ps, 'shop', '1'));", gh=GH, s=[], st=[{"repo": "lager", "ticket": "7", "projekt": "lager"}])
        assert erg["inArbeit"] == 1

    def test_leeres_epic(self, js):
        assert self.fp(js, 9) == {"fertig": 0, "inArbeit": 0, "offen": 0, "gesamt": 0}

    def test_alles_fertig_aber_offen(self, js):
        assert self.fp(js, 10) == {"fertig": 12, "inArbeit": 0, "offen": 0, "gesamt": 12}

    def test_leeres_unter_epic_zaehlt_als_ein_offenes_teil(self, js):
        gh = {"repos": [repo("x", [issue("x", 1, "epic"), issue("x", 2, "epic", epic=("x", 1))], {"x#1": {"gesamt": 2, "fertig": 1}})]}
        erg = js(GL + " return b.fortschritt(epic(ps, 'x', '1'));", gh=gh)
        assert erg == {"fertig": 1, "inArbeit": 0, "offen": 1, "gesamt": 2}

    def test_in_arbeit_nie_ueber_offene_teile(self, js):
        gh = {"repos": [repo("x", [issue("x", 1, "epic"), issue("x", 2, epic=("x", 1)), issue("x", 3, epic=("x", 1))],
                             {"x#1": {"gesamt": 2, "fertig": 1}})]}
        erg = js(GL + " return b.fortschritt(epic(ps, 'x', '1'));", gh=gh, s=[sitzung("x", 2), sitzung("x", 3)])
        assert erg["inArbeit"] == 1 and erg["offen"] == 0 and erg["fertig"] + erg["inArbeit"] + erg["offen"] == erg["gesamt"]

    def test_zyklus_bricht_nicht_ab(self, js):
        gh = {"repos": [repo("x", [issue("x", 1, "epic", epic=("x", 2)), issue("x", 2, "epic", epic=("x", 1))])]}
        assert js(GL + " return alle(ps).map(i => b.fortschritt(i).gesamt >= 0);", gh=gh) == [True, True]


@braucht_node
class TestBalken:  # AC-4
    def bal(self, js, f, a, g):
        return js(f"return k.balken({{ fertig: {f}, inArbeit: {a}, gesamt: {g} }});")

    def test_teile_und_text(self, js):
        b = self.bal(js, 4, 1, 10)
        assert b["teile"] == [{"art": "fertig", "n": 4}, {"art": "arbeit", "n": 1}, {"art": "offen", "n": 5}]
        assert b["text"] == "4 von 10 fertig"
        assert b["hilfe"] == ["4 fertig, 1 in Arbeit, 5 offen", "grün = fertig · gestreift = in Arbeit · grau = offen"]

    def test_durchgehend_auch_ueber_24_teile(self, js):
        assert len(self.bal(js, 20, 5, 40)["teile"]) == 3

    def test_nur_anteile_ueber_null(self, js):
        assert self.bal(js, 0, 0, 13)["teile"] == [{"art": "offen", "n": 13}]
        assert self.bal(js, 13, 0, 13)["teile"] == [{"art": "fertig", "n": 13}]

    def test_null_von_dreizehn_ist_eindeutig(self, js):
        assert self.bal(js, 0, 0, 13)["text"] == "0 von 13 fertig"

    def test_leer(self, js):
        b = self.bal(js, 0, 0, 0)
        assert b["teile"] == [] and b["text"] == "noch keine Teile"


@braucht_node
class TestHinweise:  # AC-6
    GH = {"repos": [repo("foto-buch", [issue("foto-buch", 1, "epic"), issue("foto-buch", 2, epic=("foto-buch", 1))], {}, gesamt=9, weiter="x"),
                    repo("shop", [issue("shop", 1)])]}
    H = GL + " return b.hinweiseFuer(ps, b.auswahl(ps, d.p, d.w)).map(h => h.text);"

    def test_alle_projekte(self, js):
        assert js(self.H, gh=self.GH) == ["foto-buch: 2 von 9 Issues geladen. Die Zahlen sind unvollständig."]

    def test_projekt_nur_dieses(self, js):
        assert js(self.H, gh=self.GH, p="shop") == []
        assert js(self.H, gh=self.GH, p="foto-buch") == ["foto-buch: 2 von 9 Issues geladen. Die Zahlen für dieses Projekt sind unvollständig."]

    def test_epic_koennen_unvollstaendig_sein(self, js):
        assert js(self.H, gh=self.GH, w={"repo": "foto-buch", "nr": "1"}) == [
            "foto-buch: 2 von 9 Issues geladen. Die Zahlen für dieses Epic können unvollständig sein."]


class TestCockpit:  # AC-5, AC-7
    def test_installation_kopiert_balken_js(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("herdr_app_cockpit_1290", SKRIPT)
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        assert modul.DATEIEN["balken.js"] == MOD / "balken.js"

    def test_texte_wortlaut_in_der_ansicht(self):
        src = (MOD / "main.js").read_text(encoding="utf-8") + (MOD / "backlog.js").read_text(encoding="utf-8")
        for satz in ["← Alle Projekte", "Auswertung für alle", "Auswertung nur für dieses Projekt, mit „Ohne Epic“",
                     "Auswertung nur für dieses Epic", "zählt mit", "Auswertung für das Epic des gewählten Issues",
                     "Auswertung für das Projekt des gewählten Issues (es hat kein Epic)", "alles fertig, Epic noch offen",
                     "Klick auf eine Zeile wählt sie aus, die Auswertung oben folgt.", "Nichts mehr offen: alle",
                     "Das Epic selbst ist noch offen.", "Der Filter bleibt, wenn du etwas anderes auswählst.", "Filter aufheben"]:
            assert satz in src, satz

    def test_epic_zeile_nutzt_den_gemeinsamen_balken_und_projektzeile_nicht(self):
        main = (MOD / "main.js").read_text(encoding="utf-8")
        assert re.search(r'^import .* from "\./balken\.js";', main, re.M)
        assert "fortschritt(" in main and "auswahl(" in main

    def test_projektklick_filtert_die_liste_nicht(self):
        main = (MOD / "main.js").read_text(encoding="utf-8")
        assert not re.search(r"menge\s*=\s*b\.projekt\s*\?\s*alleP\.filter", main)
