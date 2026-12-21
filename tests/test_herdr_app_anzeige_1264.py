"""Anzeigename je Projektgruppe (#1264, Teil 1): Einstellung `anzeige` in rechner.json. Logik über node, erfundene Namen.

Festgelegte Schnittstelle (die Umsetzung folgt diesen Tests):
- projekte.js (= openspec-projekte/modell.js): anzeigeSetzen(rechnerJson) liest `anzeige` aus allen Rechner-Einträgen
  ({ "<Anzeigename>": ["<Ordner- oder Repo-Name>", ...] }); kaputtes oder fehlendes JSON wirft nie und gilt als „kein Eintrag“.
  anzeigeName(name) -> Anzeigename der Gruppe oder der Name selbst. gruppe(x) ordnet Ordner, Repos und den Anzeigenamen
  einer Gruppe demselben Schlüssel zu (Groß/Klein, - und _ zählen nicht).
- modell.js (Cockpit): die Zeile heißt nach dem Anzeigenamen.
- gespraech.js: ein Empfänger je Gruppe, benannt nach dem Anzeigenamen.
- issue.js: issueRepos findet den Eintrag `issues` über dieselbe Gruppe.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_herdr_app_cockpit_1229 as basis  # noqa: E402

CORE = Path(__file__).resolve().parents[1] / "core/herdr-app"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")

DATEIEN = {"entscheidungen.js": "openspec-cockpit/entscheidungen.js", "modell.js": "openspec-cockpit/modell.js", "backlog.js": "openspec-cockpit/backlog.js",
           "balken.js": "openspec-cockpit/balken.js",  # modell.js nutzt beide (#1282)
           "issue.js": "openspec-cockpit/issue.js", "gespraech.js": "openspec-cockpit/gespraech.js",
           "leitstand.js": "openspec-leitstand/leitstand.js", "projekte.js": "openspec-projekte/modell.js",
           "lagebild.js": "openspec-tickets/lagebild.js"}

NAME, ORDNER, REPO = "Der Garten", "ordner-eins", "repo-zwei"
MIT = json.dumps({"Laptop": {"ssh": "laptop", "ordner": {ORDNER: f"~/Developer/{ORDNER}", REPO: f"~/Developer/{REPO}"},
                             "anzeige": {NAME: [ORDNER, REPO]}}})
OHNE = json.dumps({"Laptop": {"ssh": "laptop", "ordner": {ORDNER: f"~/Developer/{ORDNER}", REPO: f"~/Developer/{REPO}"}}})
MASCHINEN = [{"name": "laptop", "layout": "ready"}]


@pytest.fixture
def js(tmp_path):
    for name, quelle in DATEIEN.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as m from './modell.js'; import * as p from './projekte.js';\n"
            "import * as i from './issue.js'; import * as g from './gespraech.js';\n"
            "const d = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def sitzung(adresse, projekt, repo=None, **k):
    return dict(basis.sitzung(adresse, projekt=projekt, **k), repo=repo)


def github(*repos):
    def epic(n, repo):
        return {"number": n, "title": f"Epic: Vorhaben {repo}", "repository": {"name": repo}, "subIssues": {"nodes": [
            {"number": n + 1, "title": "a", "state": "CLOSED"}, {"number": n + 2, "title": "b", "state": "OPEN"}]}}
    return json.dumps({"data": {"epics": {"nodes": [epic(100 * (k + 1), r) for k, r in enumerate(repos)]}, "heute": {"nodes": []},
                                "repos": {"repositories": {"nodes": [{"name": r} for r in repos]}}}})


ZEILEN = ("p.anzeigeSetzen(d.r); const b = m.cockpit(d.s, [], m.ausGithub(d.gh), {});"
          "return b.projekte.map(x => [x.name, x.sitzungen.length, x.epics.length]);")


@braucht_node
class TestEineZeile:  # AC-1
    def test_ordner_und_repo_ergeben_eine_zeile_mit_anzeigenamen(self, js):
        s = [sitzung("laptop/t1", ORDNER, status="working", ticket=""), sitzung("laptop/t2", ORDNER, status="idle", ticket="")]
        assert js(ZEILEN, s=s, gh=github(REPO), r=MIT) == [[NAME, 2, 1]]

    def test_echter_eintrag_the_wild(self, js):
        r = json.dumps({"MacBook Pro": {"ssh": "mbp", "anzeige": {"The Wild": ["flash-u_ontologie", "playground-wild-poc"]}}})
        s = [sitzung("mbp/t1", "flash-u_ontologie", status="working", ticket="")]
        assert js(ZEILEN, s=s, gh=github("playground-wild-poc"), r=r) == [["The Wild", 1, 1]]

    def test_sitzung_mit_git_ziel_der_gruppe(self, js):
        s = [sitzung("laptop/t1", "ganz-anders", repo=REPO, status="working", ticket=""), sitzung("laptop/t2", ORDNER, ticket="")]
        assert js(ZEILEN, s=s, gh=github(REPO), r=MIT) == [[NAME, 2, 1]]

    def test_ohne_eintrag_bleibt_alles_wie_bisher(self, js):
        s = [sitzung("laptop/t1", ORDNER, status="working", ticket="")]
        erg = js(ZEILEN, s=s, gh=github(REPO), r=OHNE)
        assert sorted(erg) == [[ORDNER, 1, 0], [REPO, 0, 1]]

    def test_anzeigename_und_gruppe(self, js):
        erg = js("p.anzeigeSetzen(d.r); return [p.anzeigeName(d.o), p.anzeigeName(d.re), p.anzeigeName('fremd'),"
                 " p.gruppe({ projekt: d.o }) === p.gruppe({ repo: d.re }), p.gruppe({ projekt: d.n }) === p.gruppe({ projekt: d.o }),"
                 " p.gleicheGruppe({ projekt: 'fremd' }, { projekt: d.o })];", r=MIT, o=ORDNER, re=REPO, n=NAME)
        assert erg == [NAME, NAME, "fremd", True, True, False]


@braucht_node
class TestEingabefeld:  # AC-2
    def test_ein_startbarer_empfaenger_fuer_die_gruppe(self, js):
        erg = js("p.anzeigeSetzen(d.r); return g.empfaenger([], d.r, d.mm).map(e => [e.projekt, Boolean(e.ort)]);", r=MIT, mm=MASCHINEN)
        assert erg == [[NAME, True]]

    def test_ohne_eintrag_zwei_empfaenger(self, js):
        erg = js("p.anzeigeSetzen(d.r); return g.empfaenger([], d.r, d.mm).map(e => e.projekt);", r=OHNE, mm=MASCHINEN)
        assert sorted(erg) == [ORDNER, REPO]

    def test_laufender_leitstand_verdraengt_alle_startbaren_der_gruppe(self, js):
        l = dict(sitzung("laptop/t1", ORDNER, ticket=""), titel=f"Leitstand {ORDNER}")
        l["terminal"]["labels"] = {"openspec.rolle": "leitstand"}
        erg = js("p.anzeigeSetzen(d.r); return g.empfaenger([d.l], d.r, d.mm).map(e => [e.projekt, e.adresse]);", l=l, r=MIT, mm=MASCHINEN)
        assert erg == [[NAME, "laptop/t1"]]

    def test_filter_klick_und_ziel_merker(self, js):
        s = [sitzung("laptop/t1", ORDNER, status="working", ticket="")]
        erg = js("p.anzeigeSetzen(d.r); const b = m.cockpit(d.s, [], m.ausGithub(d.gh), {}), f = m.gefiltert(b.projekte, 'laeuft');"
                 "const ziel = JSON.parse(JSON.stringify(p.zielVon(f[0]))), liste = g.empfaenger([], d.r, d.mm), e = g.empfaengerVon(liste, ziel, d.mm);"
                 "return [f.map(x => x.name), ziel.projekt, d.s.filter(x => p.gleicheGruppe(x, f[0])).length,"
                 " b.projekte.filter(x => p.gleicheGruppe(x, ziel)).length, liste.length, Boolean(e.ort), p.gleicheGruppe(e, ziel)];",
                 s=s, gh=github(REPO), r=MIT, mm=MASCHINEN)
        assert erg == [[NAME], NAME, 1, 1, 1, True, True]


@braucht_node
class TestRobust:  # AC-3
    def test_gross_klein_bindestrich_unterstrich(self, js):
        r = json.dumps({"Laptop": {"anzeige": {NAME: ["ORDNER_eins", "Repo-Zwei"]}}})
        s = [sitzung("laptop/t1", "Ordner-Eins", status="working", ticket="")]
        assert js(ZEILEN, s=s, gh=github("repo_zwei"), r=r) == [[NAME, 1, 1]]
        assert js("p.anzeigeSetzen(d.r); return [p.anzeigeName('ordner-EINS'), p.anzeigeName('repo_zwei')];", r=r) == [NAME, NAME]

    def test_kaputtes_oder_fehlendes_json_wirft_nie(self, js):
        boese = ["kaputt", None, "", "[1, 2]", "null", json.dumps({"Laptop": {"anzeige": "quatsch"}}),
                 json.dumps({"Laptop": {"anzeige": {NAME: "keine-liste"}}}), json.dumps({"Laptop": {"anzeige": {NAME: [1, None, {}]}}}),
                 json.dumps({"Laptop": None})]
        erg = js("return d.boese.map(r => { p.anzeigeSetzen(d.r0); p.anzeigeSetzen(r);"
                 " return [p.anzeigeName(d.o), p.gruppe({ projekt: d.o }) === p.gruppe({ repo: d.re })]; });",
                 boese=boese, r0=MIT, o=ORDNER, re=REPO)
        assert erg == [[ORDNER, False]] * len(boese)
        assert js("p.anzeigeSetzen(); p.anzeigeSetzen(undefined); return p.anzeigeName(undefined) ?? 'leer';") in ("", "leer")


@braucht_node
class TestIssueOrt:  # AC-4
    def test_issue_repos_ueber_die_gruppe(self, js):
        r = json.dumps({"Laptop": {"anzeige": {NAME: [ORDNER, REPO]}, "issues": {NAME: ["owner-x/repo-drei", "repo-vier"]}}})
        erg = js("p.anzeigeSetzen(d.r); return [i.issueRepos({ projekt: d.o, repo: null }, d.r, []),"
                 " i.issueRepos({ projekt: d.n, repo: null }, d.r, []), i.issueRepos({ projekt: 'fremd', repo: null }, d.r, [])];",
                 r=r, o=ORDNER, n=NAME)
        assert erg == [["owner-x/repo-drei", "henemm/repo-vier"], ["owner-x/repo-drei", "henemm/repo-vier"], []]  # kein geratener Name (#1367 AC-2)

    def test_echter_eintrag_findet_playground_wild_poc(self, js):
        r = json.dumps({"MacBook Pro": {"ssh": "mbp", "anzeige": {"The Wild": ["flash-u_ontologie", "playground-wild-poc"]},
                                        "issues": {"The Wild": ["playground-wild-poc"]}}})
        erg = js("p.anzeigeSetzen(d.r); return [i.issueRepos({ projekt: 'flash-u_ontologie', repo: null }, d.r, []),"
                 " i.issueRepos({ projekt: 'The Wild', repo: null }, d.r, [])];", r=r)
        assert erg == [["henemm/playground-wild-poc"], ["henemm/playground-wild-poc"]]
