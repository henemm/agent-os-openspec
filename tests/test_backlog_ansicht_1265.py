"""Backlog-Ansicht im Cockpit der Herdr-App (#1265): reine Logik in backlog.js über node, erfundene Daten."""
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE, SKRIPT = ROOT / "core/herdr-app", ROOT / "scripts/herdr_app_cockpit.py"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
TAG = 86_400_000
JETZT = 20_000 * TAG


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat().replace("+00:00", "Z")


@pytest.fixture
def js(tmp_path):
    for name, quelle in {"backlog.js": "openspec-cockpit/backlog.js", "projekte.js": "openspec-projekte/modell.js",
                         "lagebild.js": "openspec-tickets/lagebild.js"}.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as b from './backlog.js'; import * as p from './projekte.js';\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            "const flach = ps => ps.flatMap(x => [...x.epics.flatMap(function e(k) { return [k, ...k.unter.flatMap(e), ...k.issues]; }), ...x.ohneEpic]);\n"
            "const id = i => `${i.repo}#${i.nr}`;\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def issue(repo, nr, *labels, alter=5, epic=None, kinder=False, titel=None):
    epic_repo, epic_nr = epic if epic else (None, None)
    return {"repo": repo, "nr": str(nr), "titel": titel or f"Aufgabe {nr}", "erstellt": JETZT - alter * TAG,
            "labels": list(labels), "epicRepo": epic_repo, "epicNr": None if epic_nr is None else str(epic_nr), "hatKinder": kinder}


def github(*repos):
    return {"repos": [{"name": name, "gesamt": len(liste), "geladen": len(liste), "weiter": None, "issues": liste}
                      for name, liste in repos]}


# shop#1 Epic (Label), shop#2 Unter-Epic (hat Kinder), shop#3 unter #2, shop#4 unter #1, shop#5 ohne Epic,
# shop#6 Epic nicht geladen, lager#7 gehört zum Epic shop#1, lager#8 ohne Epic.
SHOP = [issue("shop", 1, "epic"), issue("shop", 2, epic=("shop", 1), kinder=True), issue("shop", 3, "bug", epic=("shop", 2)),
        issue("shop", 4, "enhancement", epic=("shop", 1)), issue("shop", 5, "priority:high"), issue("shop", 6, epic=("shop", 99))]
LAGER = [issue("lager", 7, "type:bug", epic=("shop", 1)), issue("lager", 8, "status:deferred")]
GLIEDERN = "return b.gliedern(d.gh, d.s ?? [], d.st ?? [], jetzt, {});"


def projekt(liste, name):
    return next(x for x in liste if x["name"] == name)


@braucht_node
class TestGliedern:  # AC-1
    def test_jedes_issue_genau_einmal(self, js):
        ids = js("return flach(b.gliedern(d.gh, [], [], jetzt, {})).map(id);", gh=github(("shop", SHOP), ("lager", LAGER)))
        assert sorted(ids) == sorted(f"{i['repo']}#{i['nr']}" for i in SHOP + LAGER)

    def test_unter_epic_steht_unter_seinem_epic(self, js):
        shop = projekt(js(GLIEDERN, gh=github(("shop", SHOP), ("lager", LAGER))), "shop")
        assert [e["nr"] for e in shop["epics"]] == ["1"]
        [epic] = shop["epics"]
        assert [u["nr"] for u in epic["unter"]] == ["2"]
        assert [i["nr"] for i in epic["unter"][0]["issues"]] == ["3"]
        assert epic["unter"][0]["unter"] == []

    def test_epic_ohne_label_aber_mit_kindern(self, js):
        nur = [issue("shop", 2, kinder=True), issue("shop", 3, epic=("shop", 2))]
        shop = projekt(js(GLIEDERN, gh=github(("shop", nur))), "shop")
        assert [(e["nr"], [i["nr"] for i in e["issues"]]) for e in shop["epics"]] == [("2", ["3"])]
        assert shop["ohneEpic"] == []

    def test_kind_aus_anderem_repo_steht_einmal_beim_epic_mit_herkunft(self, js):
        liste = js(GLIEDERN, gh=github(("shop", SHOP), ("lager", LAGER)))
        epic = projekt(liste, "shop")["epics"][0]
        fremd = [i for i in epic["issues"] if i["repo"] == "lager"]
        assert [(i["nr"], i["herkunft"]) for i in fremd] == [("7", "lager#7")]
        assert [i["nr"] for i in projekt(liste, "lager")["ohneEpic"]] == ["8"]

    def test_epic_nicht_geladen_zaehlt_als_ohne_epic(self, js):
        shop = projekt(js(GLIEDERN, gh=github(("shop", SHOP))), "shop")
        assert sorted(i["nr"] for i in shop["ohneEpic"]) == ["5", "6"]

    def test_projekte_wie_im_cockpit_gruppiert(self, js):
        rechner = json.dumps({"imac": {"anzeige": {"Laden": ["shop", "lager"]}}})
        erg = js("p.anzeigeSetzen(d.r); const x = b.gliedern(d.gh, [], [], jetzt, {}); p.anzeigeSetzen('{}');"
                 "return x.map(q => [q.name, flach([q]).length]);", r=rechner, gh=github(("shop", SHOP), ("lager", LAGER)))
        assert erg == [["Laden", 8]]


    def test_gemerkter_platzhalter_ersetzt_den_repo_namen_nicht_1244(self, js):
        erg = js("return b.gliedern(d.gh, [], [], jetzt, { shop: 'Ohne Projekt', lager: 'Laden' }).map(q => q.name);",
                 gh=github(("shop", SHOP), ("lager", LAGER)))
        assert sorted(erg) == ["Laden", "shop"]


ZYKLEN = {  # F001: Epic-Zyklen dürfen nicht abstürzen
    "a_b": [issue("shop", 1, "epic", epic=("shop", 2)), issue("shop", 2, "epic", epic=("shop", 1)), issue("shop", 3, epic=("shop", 1))],
    "selbst": [issue("shop", 1, "epic", epic=("shop", 1)), issue("shop", 2, epic=("shop", 1))],
    "drei": [issue("shop", 1, "epic", epic=("shop", 3)), issue("shop", 2, "epic", epic=("shop", 1)), issue("shop", 3, kinder=True, epic=("shop", 2)),
             issue("shop", 4, epic=("shop", 1))],
    "ohne_label": [issue("shop", 8, epic=("shop", 9)), issue("shop", 9, epic=("shop", 8))],
}


@braucht_node
class TestZyklenUndElternteile:  # F001, F002
    EINMAL = "const ps = b.gliedern(d.gh, [], [], jetzt, {}); return [b.alleIssues(ps).map(id), flach(ps).map(id), b.auswertung(b.alleIssues(ps)), ps];"

    @pytest.mark.parametrize("fall", sorted(ZYKLEN))
    def test_zyklus_jedes_issue_genau_einmal(self, js, fall):
        liste = ZYKLEN[fall]
        alle, gezeichnet, a, ps = js(self.EINMAL, gh=github(("shop", liste)))
        erwartet = sorted(f"shop#{i['nr']}" for i in liste)
        assert sorted(alle) == erwartet and sorted(gezeichnet) == erwartet
        assert sum(a["prio"].values()) == len(liste)
        assert ps[0]["epics"], fall  # der Zyklus wird an einer Stelle aufgebrochen, das Epic steht oben

    def test_zyklus_a_b_ein_epic_oben(self, js):
        [p] = js(GLIEDERN, gh=github(("shop", ZYKLEN["a_b"])))
        assert len(p["epics"]) == 1 and p["ohneEpic"] == []

    def test_elternteil_ohne_label_gilt_als_epic(self, js):
        liste = [issue("shop", 5), issue("shop", 6, epic=("shop", 5)), issue("shop", 7, "epic", epic=("shop", 5)), issue("shop", 10, epic=("shop", 7))]
        alle, gezeichnet, _a, [p] = js(self.EINMAL, gh=github(("shop", liste)))
        assert sorted(gezeichnet) == sorted(alle) == ["shop#10", "shop#5", "shop#6", "shop#7"]
        [e] = p["epics"]
        assert (e["nr"], [i["nr"] for i in e["issues"]], [u["nr"] for u in e["unter"]]) == ("5", ["6"], ["7"])
        assert [i["nr"] for i in e["unter"][0]["issues"]] == ["10"]
        assert p["offen"] == 4


@braucht_node
class TestEinordnen:  # AC-2
    EIN = "return d.i.map(i => b.einordnen(i, jetzt));"

    def test_prioritaet(self, js):
        faelle = [issue("x", 1, "priority:critical"), issue("x", 2, "priority:high"), issue("x", 3, "priority:medium"),
                  issue("x", 4, "priority:low"), issue("x", 5), issue("x", 6, "epic")]
        assert [e["prio"] for e in js(self.EIN, i=faelle)] == ["hoch", "hoch", "mittel", "niedrig", "ohne", "ohne"]

    def test_art(self, js):
        faelle = [issue("x", 1, "bug"), issue("x", 2, "type:bug"), issue("x", 3, "enhancement"), issue("x", 4, "type:feature"),
                  issue("x", 5), issue("x", 6, "documentation")]
        assert [e["art"] for e in js(self.EIN, i=faelle)] == ["Fehler", "Fehler", "Neues", "Neues", "Sonstiges", "Sonstiges"]

    def test_alter_grenzen(self, js):
        faelle = [issue("x", n, alter=a) for n, a in enumerate([0, 30, 30.5, 90, 90.5, 400])]
        assert [e["alter"] for e in js(self.EIN, i=faelle)] == ["bis 30 Tage", "bis 30 Tage", "bis 90", "bis 90", "älter", "älter"]

    def test_zurueckgestellt(self, js):
        erg = js(self.EIN, i=[issue("x", 1, "status:deferred"), issue("x", 2)])
        assert [e["zurueck"] for e in erg] == [True, False]


def sitzung(repo, ticket, status="working"):
    return {"address": f"t{ticket}", "status": status, "repo": repo, "projekt": repo, "ticket": str(ticket)}


@braucht_node
class TestStand:  # AC-2
    STAND = "return Object.fromEntries(flach(b.gliedern(d.gh, d.s, d.st, jetzt, {})).map(i => [id(i), i.stand]));"

    def test_stand_mit_vorrang(self, js):
        liste = [issue("shop", 10), issue("shop", 11), issue("shop", 12, "status:deferred"), issue("shop", 13),
                 issue("shop", 14, "status:deferred")]
        erg = js(self.STAND, gh=github(("shop", liste)), s=[sitzung("shop", 10), sitzung("shop", 11), sitzung("shop", 14)],
                 st=[{"repo": "shop", "ticket": "10", "projekt": "shop"}])
        assert erg == {"shop#10": "braucht dich", "shop#11": "läuft", "shop#12": "zurückgestellt", "shop#13": "frei", "shop#14": "läuft"}

    def test_gleiche_nummer_in_anderem_repo_zaehlt_nicht(self, js):
        erg = js(self.STAND, gh=github(("shop", [issue("shop", 20), issue("shop", 21)])),
                 s=[sitzung("lager", 21)], st=[{"repo": "lager", "ticket": "20", "projekt": "lager"}])
        assert erg == {"shop#20": "frei", "shop#21": "frei"}

    def test_wartende_sitzung_laeuft_nicht(self, js):
        erg = js(self.STAND, gh=github(("shop", [issue("shop", 22)])), s=[sitzung("shop", 22, status="idle")], st=[])
        assert erg == {"shop#22": "frei"}


VERTEILUNG = {"prio": ["hoch", "mittel", "niedrig", "ohne"], "art": ["Fehler", "Neues", "Sonstiges"],
              "alter": ["bis 30 Tage", "bis 90", "älter"], "stand": ["braucht dich", "läuft", "zurückgestellt", "frei"]}


@braucht_node
class TestAuswertungUndFilter:  # AC-3
    def test_summe_jeder_verteilung_gleich_zahl_der_issues(self, js):
        alle = SHOP + LAGER + [issue("lager", 30, "priority:low", alter=200), issue("lager", 31, "priority:medium", alter=60)]
        erg = js("const x = flach(b.gliedern(d.gh, d.s, [], jetzt, {})); return [x.length, b.auswertung(x)];",
                 gh=github(("shop", SHOP), ("lager", alle[len(SHOP):])), s=[sitzung("shop", 3)])
        n, a = erg
        assert n == 10
        for name, werte in VERTEILUNG.items():
            assert sorted(a[name]) == sorted(werte), name
            assert sum(a[name].values()) == n, name
        assert a["prio"] == {"hoch": 1, "mittel": 1, "niedrig": 1, "ohne": 7}
        assert a["art"] == {"Fehler": 2, "Neues": 1, "Sonstiges": 7}
        assert a["alter"] == {"bis 30 Tage": 8, "bis 90": 1, "älter": 1}
        assert a["stand"] == {"braucht dich": 0, "läuft": 1, "zurückgestellt": 1, "frei": 8}

    def test_auswertung_fuer_ein_projekt(self, js):
        a = js("const x = b.gliedern(d.gh, [], [], jetzt, {}).find(q => q.name === 'lager'); return b.auswertung(flach([x]));",
               gh=github(("shop", SHOP), ("lager", LAGER)))
        assert sum(a["art"].values()) == 1 and a["stand"]["zurückgestellt"] == 1

    FILTER = "const ps = b.gliedern(d.gh, [], [], jetzt, {}), f = b.filtern(ps, d.f);" \
             "return { kopf: f.kopf, treffer: f.liste.map(id).sort(), projekte: f.projekte.map(q => [q.name, q.zahl])," \
             " epics: f.projekte.flatMap(q => q.epics.map(e => [id(e), e.zahl])) };"
    DATEN = [issue("shop", 1, "epic"), issue("shop", 2, "bug", "priority:high", epic=("shop", 1)),
             issue("shop", 3, "bug", epic=("shop", 1)), issue("shop", 4, "priority:high", epic=("shop", 1)),
             issue("shop", 5, "bug", "priority:high"), issue("shop", 6)]

    def test_ein_filter(self, js):
        f = js(self.FILTER, gh=github(("shop", self.DATEN)), f={"art": "Fehler"})
        assert f["treffer"] == ["shop#2", "shop#3", "shop#5"]
        assert f["kopf"] == "3 von 6 Issues"
        assert f["projekte"] == [["shop", "3 von 6"]]
        assert f["epics"] == [["shop#1", "2 von 3"]]

    def test_mehrere_filter_verbinden_sich_mit_und(self, js):
        f = js(self.FILTER, gh=github(("shop", self.DATEN)), f={"art": "Fehler", "prio": "hoch"})
        assert f["treffer"] == ["shop#2", "shop#5"]
        assert f["kopf"] == "2 von 6 Issues"
        assert f["epics"] == [["shop#1", "1 von 3"]]

    def test_ohne_treffer(self, js):
        f = js(self.FILTER, gh=github(("shop", self.DATEN)), f={"art": "Neues"})
        assert (f["treffer"], f["kopf"]) == ([], "Kein Issue passt dazu.")


def knoten(nr, *labels, alter=5, parent=None, kinder=0):
    return {"number": nr, "title": f"Aufgabe {nr}", "createdAt": iso(JETZT - alter * TAG), "labels": {"nodes": [{"name": n} for n in labels]},
            "parent": None if parent is None else {"number": parent[1], "repository": {"name": parent[0]}},
            "subIssuesSummary": {"total": kinder, "completed": 0}}


def antwort(*repos):
    return json.dumps({"data": {"owner": {"repositories": {"nodes": [
        {"name": name, "issues": {"totalCount": gesamt, "nodes": liste, "pageInfo": {"hasNextPage": cursor is not None, "endCursor": cursor}}}
        for name, gesamt, liste, cursor in repos]}}}})


@braucht_node
class TestLaden:  # AC-4
    def test_abfrage(self, js):
        q = re.sub(r"\s+", "", js("return b.ABFRAGE;"))
        for teil in ['repositoryOwner(login:"henemm")', "isArchived:false", "isFork:false", "ownerAffiliations:OWNER", "issues(states:OPEN,first:100)", "totalCount", "createdAt",
                     "labels(first:10)", "parent{number", "repository{name}",
                     "pageInfo{hasNextPage", "endCursor", "subIssuesSummary{total", "completed"]:
            assert teil in q, teil

    def test_abfrage_ohne_verbindung_je_issue(self, js):  # subIssues(first: n) je Issue überschreitet die Grenzen von GitHub
        assert "subIssues(" not in re.sub(r"\s+", "", js("return b.ABFRAGE;"))

    def test_epic_zaehler_aus_eigener_zusammenfassung(self, js):
        a = json.loads(antwort(("shop", 2, [knoten(1, "epic", kinder=7), knoten(2, parent=("shop", 1))], None)))
        a["data"]["owner"]["repositories"]["nodes"][0]["issues"]["nodes"][0]["subIssuesSummary"]["completed"] = 3
        e = js("return b.gliedern(b.ausGithub(d.a), [], [], jetzt, {})[0].epics[0];", a=json.dumps(a))
        assert (e["nr"], e["fertig"], e["gesamt"]) == ("1", 3, 7)

    def test_rest_abfrage_holt_die_naechste_seite_eines_repos(self, js):
        q = re.sub(r"\s+", "", js("return b.restAbfrage('foto-buch', 'Y3Vyc29y');"))
        assert '"foto-buch"' in q and 'after:"Y3Vyc29y"' in q and "first:100" in q and "states:OPEN" in q

    def test_antwort_zu_modell(self, js):
        a = antwort(("shop", 2, [knoten(1, "epic", "priority:high", kinder=2), knoten(2, "bug", alter=40, parent=("lager", 9))], None))
        g = js("return b.ausGithub(d.a);", a=a)
        [r] = g["repos"]
        assert (r["name"], r["gesamt"], r["geladen"], r["weiter"]) == ("shop", 2, 2, None)
        assert r["issues"] == [
            {"repo": "shop", "nr": "1", "titel": "Aufgabe 1", "erstellt": JETZT - 5 * TAG, "labels": ["epic", "priority:high"],
             "epicRepo": None, "epicNr": None, "hatKinder": True},
            {"repo": "shop", "nr": "2", "titel": "Aufgabe 2", "erstellt": JETZT - 40 * TAG, "labels": ["bug"],
             "epicRepo": "lager", "epicNr": "9", "hatKinder": False}]

    def test_mehr_als_100_meldet_n_von_m_mit_weiter(self, js):
        a = antwort(("foto-buch", 119, [knoten(n) for n in range(1, 101)], "Y3Vyc29y"), ("shop", 1, [knoten(1)], None))
        erg = js("const g = b.ausGithub(d.a); return g.repos.map(r => [r.geladen, r.gesamt, r.weiter, b.ladeHinweis(r)]);", a=a)
        assert erg == [[100, 119, "Y3Vyc29y", "foto-buch: 100 von 119 Issues geladen. Die Zahlen sind unvollständig."],
                       [1, 1, None, None]]

    @pytest.mark.parametrize("kaputt", ["kaputt", '{"data":null}', '{"data":{"owner":null}}',
                                        '{"data":{"owner":{"repositories":{"nodes":[{"name":"shop","issues":null}]}}}}',
                                        '{"errors":[{"message":"Bad credentials"}]}',
                                        '{"data":{"owner":{"repositories":{"nodes":[]}}},"errors":[{"message":"Resource limits for this query exceeded."}]}'])
    def test_kaputte_antwort_liefert_null(self, js, kaputt):
        assert js("return b.ausGithub(d.a);", a=kaputt) is None


class TestCockpit:  # AC-5
    def test_installation_kopiert_backlog_js(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("herdr_app_cockpit_1265", SKRIPT)
        modul = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modul)
        assert modul.DATEIEN["backlog.js"] == CORE / "openspec-cockpit/backlog.js"

    def test_vierte_ansicht_backlog(self):
        main = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
        ansichten = re.search(r"ANSICHTEN\s*=\s*(\[\[.*?\]\])", main).group(1)
        assert json.loads(ansichten)[-1] == ["backlog", "Backlog", "⌘4"]
        assert re.search(r'^import .* from "\./backlog\.js";', main, re.M)
