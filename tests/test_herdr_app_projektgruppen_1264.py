"""Cockpit der Herdr-App (#1264): eine Zeile je Projekt, zugeordnet über das GitHub-Ziel der Arbeitskopie. Logik über node, erfundene Daten.

Festgelegte Schnittstelle (die Umsetzung folgt diesen Tests):
- projekte.js (= openspec-projekte/modell.js): repoAusConfig(text) -> Repo-Name oder null (nur Besitzer henemm, https und ssh);
  wurzelVon(cwd) -> Teil vor /.claude/worktrees/, sonst cwd; repoZwischenspeicher(lesen) -> { lies(rechner, cwd): Promise<repo|null>,
  repo(rechner, cwd): repo|null } mit lesen(pfad, rechner) und je Wurzel (Rechner plus Pfad) genau einem Lesen, auch beim Fehlschlag;
  gruppe(x) -> Gruppenschlüssel für Sitzung, Projekt, Empfänger oder Ziel (repo, sonst projekt bzw. name, nur -/_ und Groß/Klein);
  gleicheGruppe(a, b); zielVon(projekt) -> { projekt: Anzeigename, repo } für Aufschlagen und Ziel-Merker.
- modell.js: sitzungen(agents, terminals, panes, rechnerJson, home, repoVon) -> Sitzungen mit `repo` (repoVon(vorsatz, cwd), sonst null);
  cockpit(alle, stapel, github, gemerkt) -> Projekte mit `name` und `repo`, dazu `namen` { repo: Anzeigename } zum Merken.
- issue.js: repoVon(x, repos) nimmt x.repo vor dem Namensvergleich, Zeichenketten wie bisher.
- gespraech.js: empfaenger/empfaengerVon ordnen über gruppe() zu; Einträge tragen `repo`.
"""
import json
import os
import re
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

ORDNER, REPO = "flash-u_ontologie", "playground-wild-poc"
DATEIEN = {"entscheidungen.js": "openspec-cockpit/entscheidungen.js", "modell.js": "openspec-cockpit/modell.js", "backlog.js": "openspec-cockpit/backlog.js",
           "balken.js": "openspec-cockpit/balken.js",  # modell.js nutzt beide (#1282)
           "issue.js": "openspec-cockpit/issue.js", "gespraech.js": "openspec-cockpit/gespraech.js",
           "leitstand.js": "openspec-leitstand/leitstand.js", "projekte.js": "openspec-projekte/modell.js",
           "lagebild.js": "openspec-tickets/lagebild.js"}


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


def github(*repos, heute=()):
    def epic(n, repo):
        return {"number": n, "title": f"Epic: Vorhaben {repo}", "repository": {"name": repo}, "subIssues": {"nodes": [
            {"number": n + 1, "title": "a", "state": "CLOSED"}, {"number": n + 2, "title": "b", "state": "OPEN"}]}}
    return json.dumps({"data": {
        "epics": {"nodes": [epic(100 * (k + 1), r) for k, r in enumerate(repos)]},
        "heute": {"nodes": [{"number": 9, "title": "x", "closedAt": "2026-12-18T10:00:00Z", "repository": {"name": r}} for r in heute]},
        "repos": {"repositories": {"nodes": [{"name": r} for r in repos]}}}})


BILD = "const b = m.cockpit(d.s, [], d.gh && m.ausGithub(d.gh), d.gemerkt ?? {}); return b;"


def projekt(b, name):
    treffer = [p for p in b["projekte"] if p["name"] == name]
    assert len(treffer) == 1, [p["name"] for p in b["projekte"]]
    return treffer[0]


@braucht_node
class TestEineZeile:
    def test_ordner_und_repo_ergeben_eine_zeile(self, js):  # Test 1, AC-1
        s = [sitzung("t1", ORDNER, REPO, status="working", ticket="102")]
        b = js(BILD, s=s, gh=github(REPO, heute=[REPO]))
        assert len(b["projekte"]) == 1
        p = projekt(b, ORDNER)
        assert (p["repo"], len(p["sitzungen"]), len(p["laeuft"]), len(p["heute"])) == (REPO, 1, 1, 1)
        v = p["epics"][0]
        assert (v["fertig"], v["gesamt"], v["aktiv"]) == (1, 2, True)
        assert not any("playground" in q["name"] for q in b["projekte"])

    def test_paare_je_eine_zeile(self, js):  # Test 3, AC-3
        s = [sitzung("t1", "loose-ends"), sitzung("t2", "gregor-zwanzig", "gregor_zwanzig"), sitzung("t3", "Meditationstimer", "Meditationstimer")]
        b = js(BILD, s=s, gh=github("Loose_Ends", "gregor_zwanzig", "Meditationstimer"))
        assert len(b["projekte"]) == 3
        assert all(len(p["sitzungen"]) == 1 and len(p["epics"]) == 1 for p in b["projekte"])

    def test_ohne_repo_gilt_der_name(self, js):  # Test 4
        ohne = basis.sitzung("t1", projekt="loose-ends")  # ganz ohne Feld repo
        b = js(BILD, s=[ohne, sitzung("t2", "Shop_App")], gh=github("Loose_Ends", "shop-app"))
        assert len(b["projekte"]) == 2 and all(len(p["sitzungen"]) == 1 and len(p["epics"]) == 1 for p in b["projekte"])
        assert js("return [p.gruppe({ projekt: 'Loose_Ends' }) === p.gruppe({ projekt: 'loose-ends', repo: null }), typeof p.gruppe({})];") == [True, "string"]


@braucht_node
class TestReihenfolge:
    TERM = [{"address": "t1", "cwd": f"/Users/erika/Developer/{ORDNER}/.claude/worktrees/x", "labels": {}, "state": "live"}]
    AGENT = [{"address": "t1", "pane": "p", "status": "working", "since": 1, "app": "claude-code", "space_name": "#7 Suche"}]

    def zeile(self, js, git, zuordnung):
        r = json.dumps({"iMac": {"ordner": {"alt-repo": f"~/Developer/{ORDNER}"}}}) if zuordnung else "{}"
        aus = (f"(v, cwd) => '{git}'" if git else "() => null")
        b = js(f"const s = m.sitzungen(d.a, d.t, [], d.r, '/Users/erika', {aus}); return m.cockpit(s, [], m.ausGithub(d.gh), {{}});",
               a=self.AGENT, t=self.TERM, r=r, gh=github("neu-repo", "alt-repo", ORDNER))
        mit = [p for p in b["projekte"] if p["sitzungen"]]
        assert len(mit) == 1
        return mit[0]["epics"][0]["titel"]

    def test_git_vor_zuordnung_vor_name(self, js):  # Test 2, AC-2
        assert self.zeile(js, "neu-repo", True) == "Vorhaben neu-repo"
        assert self.zeile(js, None, True) == "Vorhaben alt-repo"
        assert self.zeile(js, None, False) == f"Vorhaben {ORDNER}"

    def test_sitzung_traegt_repo_und_fragt_mit_rechner(self, js):
        term = [{"address": "srv/t1", "cwd": "/home/erika/shop", "labels": {}, "state": "live"}, *self.TERM]
        agent = [{**self.AGENT[0], "address": "srv/t1"}, *self.AGENT]
        erg = js("const fragen = []; const s = m.sitzungen(d.a, d.t, [], '{}', '/Users/erika', (v, cwd) => { fragen.push([v, cwd]); "
                 "return cwd.includes('flash') ? 'playground-wild-poc' : null; }); return [s.map(x => x.repo), fragen, m.sitzungen(d.a, d.t, [], '{}', '/Users/erika').map(x => x.repo)];",
                 a=agent, t=term)
        assert erg[0] == [None, REPO] and erg[2] == [None, None]
        assert sorted(erg[1]) == sorted([["srv", "/home/erika/shop"], ["", self.TERM[0]["cwd"]]])


@braucht_node
class TestName:
    def test_haeufigster_ordnername(self, js):  # Test 5, AC-8
        s = [sitzung("t1", ORDNER, REPO), sitzung("t2", "foo", REPO), sitzung("t3", ORDNER, REPO)]
        b = js(BILD, s=s, gh=github(REPO))
        assert [p["name"] for p in b["projekte"]] == [ORDNER] and len(b["projekte"][0]["sitzungen"]) == 3
        assert b["namen"] == {REPO: ORDNER}

    def test_gemerkter_name_ohne_laufende_sitzung(self, js):  # Test 9, AC-8
        b = js(BILD, s=[], gh=github(REPO, "nie-gesehen"), gemerkt={REPO: ORDNER})
        assert sorted((p["name"], p["repo"]) for p in b["projekte"]) == [(ORDNER, REPO), ("nie-gesehen", "nie-gesehen")]

    def test_merken_und_wiederfinden(self, js):  # Test 5 und 9 hintereinander
        erg = js("const gh = m.ausGithub(d.gh), vorher = m.cockpit(d.s, [], gh, {}); const nachher = m.cockpit([], [], gh, vorher.namen);"
                 "return nachher.projekte.map(p => p.name);", s=[sitzung("t1", ORDNER, REPO)], gh=github(REPO))
        assert erg == [ORDNER]


def leitstand(adresse="imac/t1", projekt=ORDNER, repo=REPO):
    return {"address": adresse, "projekt": projekt, "repo": repo, "rechner": "iMac", "status": "idle", "titel": f"Leitstand {projekt}",
            "terminal": {"turn": 4, "state": "live", "labels": {"openspec.rolle": "leitstand"}}}


RECHNER = json.dumps({"iMac": {"ssh": "imac", "ordner": {REPO: f"~/Developer/{ORDNER}"}}})
MASCHINEN = [{"name": "imac", "layout": "ready"}]


@braucht_node
class TestDieselbeGruppe:
    def test_filter_empfaenger_und_repo(self, js):  # Test 6, AC-4, AC-5
        s = [sitzung("imac/t1", ORDNER, REPO, status="working", ticket="")]
        erg = js("const b = m.cockpit(d.s, [], m.ausGithub(d.gh), {}), f = m.gefiltert(b.projekte, 'laeuft');"
                 "const liste = g.empfaenger([d.l], d.r, d.mm), e = g.empfaengerVon(liste, null, d.mm);"
                 "return [f.map(x => x.name), liste.length, p.gleicheGruppe(f[0], e), i.repoVon(f[0], ['shop', d.repo]),"
                 " i.repoVon({ projekt: d.ordner, repo: d.repo }, ['shop']), i.repoVon('loose-ends', ['Loose_Ends'])];",
                 s=s, gh=github(REPO), l=leitstand(), r=RECHNER, mm=MASCHINEN, repo=REPO, ordner=ORDNER)
        assert erg == [[ORDNER], 1, True, REPO, REPO, "Loose_Ends"]

    def test_ziel_fuer_aufschlagen_und_merker(self, js):  # Test 10, AC-5
        erg = js("const b = m.cockpit([], [], m.ausGithub(d.gh), d.gemerkt), q = b.projekte.find(x => x.repo === d.repo), ziel = p.zielVon(q);"
                 "const liste = g.empfaenger([], d.r, d.mm), e = g.empfaengerVon(liste, ziel, d.mm);"
                 "const wieder = JSON.parse(JSON.stringify(ziel));"  # der Merker liegt als JSON in der Ablage
                 "return [q.name, wieder, b.projekte.filter(x => p.gleicheGruppe(x, wieder)).length, Boolean(e.ort), p.gleicheGruppe(e, wieder),"
                 " m.gefiltert(b.projekte, 'offen').filter(x => p.gleicheGruppe(x, wieder)).map(x => x.name)];",
                 gh=github(REPO, "anderes"), gemerkt={REPO: ORDNER}, r=RECHNER, mm=MASCHINEN, repo=REPO)
        assert erg == [ORDNER, {"projekt": ORDNER, "repo": REPO}, 1, True, True, [ORDNER]]

    def test_eine_funktion_fuer_alle(self):  # Test 10: keine Kopien, kein Vergleich des Anzeigenamens in main.js
        haupt = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
        assert re.search(r"import\s*\{[^}]*\b(gleicheGruppe|zielVon)\b[^}]*\}\s*from\s*\"\./projekte\.js\"", haupt)
        assert not re.search(r"\.name\s*[!=]==|[!=]==\s*\w+\.name\b", haupt)
        assert "ziel: { projekt:" not in haupt
        for datei in ("openspec-cockpit/modell.js", "openspec-cockpit/gespraech.js"):
            q = (CORE / datei).read_text(encoding="utf-8")
            assert re.search(r"import\s*\{[^}]*\bgruppe\b[^}]*\}\s*from\s*\"\./projekte\.js\"", q), datei


@braucht_node
class TestGitKonfiguration:
    def test_origin_https_und_ssh(self, js):  # Test 7, AC-6
        def config(url, remote="origin"):
            return f'[core]\n\tbare = false\n[remote "{remote}"]\n\turl = {url}\n\tfetch = +refs/heads/*:refs/remotes/{remote}/*\n[branch "main"]\n\tremote = {remote}\n'
        faelle = [config(f"https://github.com/henemm/{REPO}.git"), config(f"git@github.com:henemm/{REPO}.git"),
                  config("https://github.com/henemm/shop"), config("https://github.com/erika/shop.git"),
                  config("git@github.com:erika/shop.git"), config("https://github.com/henemm/shop.git", "upstream"),
                  config("https://github.com/henemm/shop.git", "upstream") + config(f"https://github.com/henemm/{REPO}.git"),
                  "kaputt [[[", "", None]
        assert js("return d.f.map(t => p.repoAusConfig(t));", f=faelle) == [REPO, REPO, "shop", None, None, None, REPO, None, None, None]
        assert js("return [p.repoAusConfig(undefined), p.repoAusConfig(42)];") == [None, None]

    def test_wurzel(self, js):
        assert js("return [p.wurzelVon('/Users/erika/Developer/shop/.claude/worktrees/issue-7/src'), p.wurzelVon('/Users/erika/Developer/shop'), p.wurzelVon('')];") == [
            "/Users/erika/Developer/shop", "/Users/erika/Developer/shop", ""]

    def test_einmal_je_wurzel_auch_beim_fehlschlag(self, js):  # Test 7, AC-6
        erg = js("""
          const gelesen = [], antwort = {
            '/u/shop/.git/config': '[remote "origin"]\\n\\turl = git@github.com:henemm/shop.git\\n',
            '/u/fremd/.git/config': '[remote "origin"]\\n\\turl = https://github.com/erika/fremd.git\\n',
            '/u/leer/.git/config': '[core]\\n\\tbare = false\\n' };
          const z = p.repoZwischenspeicher(async (pfad, rechner) => {
            gelesen.push([rechner, pfad]);
            if (pfad.startsWith('/u/weg/')) throw new Error('Rechner nicht erreichbar');
            if (pfad.startsWith('/u/fehlt/')) return null;
            return antwort[pfad] ?? null; });
          const vorab = z.repo('imac', '/u/shop');
          const erste = await Promise.all(['/u/shop', '/u/shop/.claude/worktrees/a', '/u/shop/.claude/worktrees/b', '/u/fremd', '/u/leer', '/u/weg', '/u/fehlt']
            .map(c => z.lies('imac', c)));
          const zweite = await Promise.all(['/u/weg', '/u/fehlt', '/u/shop/.claude/worktrees/c'].map(c => z.lies('imac', c)));
          await z.lies('mbp', '/u/shop');
          return [vorab, erste, zweite, z.repo('imac', '/u/shop/.claude/worktrees/z'), z.repo('imac', '/u/weg'), gelesen];""")
        vorab, erste, zweite, spaeter, weg, gelesen = erg
        assert vorab is None and erste == ["shop", "shop", "shop", None, None, None, None] and zweite == [None, None, "shop"]
        assert (spaeter, weg) == ("shop", None)
        # Ohne <Wurzel>/.git/config wird einmal <Wurzel>/.git als gitdir-Verweis gelesen (#1367 AC-1).
        assert sorted(gelesen) == sorted([["imac", f"/u/{n}/.git/config"] for n in ("shop", "fremd", "leer", "weg", "fehlt")]
                                         + [["imac", "/u/weg/.git"], ["imac", "/u/fehlt/.git"], ["mbp", "/u/shop/.git/config"]])


class TestKeineSonderregel:
    def test_app_quelltext_nennt_kein_einzelprojekt(self):  # Test 8, AC-7
        dateien = [d for d in CORE.rglob("*") if d.is_file() and d.suffix in {".js", ".json", ".mjs"}]
        assert dateien, CORE
        treffer = [str(d.relative_to(CORE)) for d in dateien if "playground" in d.read_text(encoding="utf-8").lower()]
        assert treffer == []


# Zusatz (PO, #1264): Issue-Repos eines Projekts getrennt von Ordner und Git-Ziel, in Reihenfolge, Repo mit Besitzer.
# issue.js: issueRepos(x, rechnerJson, repos) -> ["besitzer/repo", ...]; Einstellung in rechner.json je Rechner
# "issues": {"<Ordner- oder Projektname>": ["besitzer/repo", "repo"]} (ohne Besitzer gilt henemm); ohne Eintrag
# "henemm/<x.repo bzw. Repo nach Ordnername>". issueSuche(liste, frage) fragt in Reihenfolge, weiter nur bei "unbekannt".
EINSTELLUNG = json.dumps({"iMac": {"ssh": "imac", "ordner": {"ordner-a": "~/Developer/ordner-a"},
                                   "issues": {"ordner-a": ["owner-x/repo-b", "ordner-a"]}}, "MBP": {"ssh": "mbp"}})


@braucht_node
class TestIssueRepos:
    def test_reihenfolge_aus_der_einstellung(self, js):
        erg = js("return [i.issueRepos({ projekt: 'ordner-a', repo: null }, d.r, []), i.issueRepos({ projekt: 'Ordner_A', repo: 'git-ziel' }, d.r, []),"
                 " i.issueRepos({ projekt: 'anders', repo: null }, d.r, ['Anders']), i.issueRepos({ projekt: 'anders', repo: 'repo-g' }, d.r, []),"
                 " i.issueRepos({ projekt: 'ordner-a' }, 'kaputt', ['ordner-a']), i.issueRepos({ projekt: 'ordner-a' }, undefined, undefined)];",
                 r=EINSTELLUNG)
        assert erg == [["owner-x/repo-b", "henemm/ordner-a"], ["owner-x/repo-b", "henemm/ordner-a"], ["henemm/Anders"],
                       ["henemm/repo-g"], ["henemm/ordner-a"], []]  # ohne Ziel, Einstellung und bekanntes Repo kein geratener Name (#1367 AC-2)

    def test_erstes_repo_gilt_weitere_nur_bei_unbekannt(self, js):
        erg = js("""
          const lauf = async antworten => { const gefragt = [];
            const r = await i.issueSuche(['owner-x/repo-b', 'henemm/ordner-a'], async (besitzer, repo) => { gefragt.push(`${besitzer}/${repo}`); return antworten.shift(); });
            return [r.art, r.repo, r.issue?.nr ?? null, gefragt]; };
          const da = { art: 'da', issue: { nr: '86' } }, weg = { art: 'unbekannt' }, aus = { art: 'getrennt' };
          return [await lauf([da, da]), await lauf([weg, da]), await lauf([aus, da]), await lauf([weg, weg]), await i.issueSuche([], async () => da)];""")
        assert erg[0] == ["da", "owner-x/repo-b", "86", ["owner-x/repo-b"]]
        assert erg[1] == ["da", "henemm/ordner-a", "86", ["owner-x/repo-b", "henemm/ordner-a"]]
        assert erg[2] == ["getrennt", "owner-x/repo-b", None, ["owner-x/repo-b"]]
        assert erg[3] == ["unbekannt", "owner-x/repo-b", None, ["owner-x/repo-b", "henemm/ordner-a"]]
        assert erg[4]["art"] == "unbekannt"

    def test_besitzer_kommt_aus_der_angabe(self, js):
        abfrage = js("return i.ISSUE_ABFRAGE;")
        assert "$owner: String!" in abfrage and "owner: $owner" in abfrage and '"henemm"' not in abfrage
        haupt = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
        assert "issueSuche" in haupt and "issueRepos" in haupt and "owner=" in haupt
        assert "gibt es im Projekt ${x.projekt}" not in haupt  # die Leiste nennt das tatsächlich gefragte Repo


# Zusatz (PO, #1264): laufender Leitstand ohne Labels, erkannt am Bereichsnamen mit „Leitstand“ und am Ordner bzw. der Gruppe.
def bereich(adresse, titel, labels=None, projekt="alpha-ordner", repo="beta-repo"):
    return {"address": adresse, "projekt": projekt, "repo": repo, "rechner": "Wild", "status": "idle", "titel": titel,
            "terminal": {"turn": 1, "state": "live", "labels": labels or {}}}


WILD = json.dumps({"Wild": {"ssh": "wild", "ordner": {"beta-repo": "~/Developer/alpha-ordner"}}})
WILD_M = [{"name": "wild", "layout": "ready"}]
AUSWAHL = "const l = g.empfaenger(d.s, d.r, d.m); return [l.map(e => [e.adresse, p.gruppe(e)]), g.empfaengerVon(l, d.ziel, d.m)?.adresse ?? null];"


@braucht_node
class TestLeitstandOhneLabels:
    def test_name_mit_leitstand_und_ordner(self, js):
        s = [bereich("wild/t2", "Bau an der Suche"), bereich("wild/t1", "alpha Leitstand")]
        erg = js(AUSWAHL, s=s, r=WILD, m=WILD_M, ziel={"projekt": "alpha-ordner", "repo": "beta-repo"})
        assert erg == [[["wild/t1", "betarepo"]], "wild/t1"]

    def test_andere_sitzung_des_ordners_ist_kein_leitstand(self, js):
        erg = js(AUSWAHL, s=[bereich("wild/t2", "Bau an der Suche")], r=WILD, m=WILD_M, ziel={"projekt": "alpha-ordner", "repo": "beta-repo"})
        assert erg == [[[None, "betarepo"]], None]

    def test_label_vor_name_und_ein_eintrag_je_projekt(self, js):
        s = [bereich("wild/t1", "alpha Leitstand"), bereich("wild/t3", "Steuerung", {"openspec.rolle": "leitstand"}),
             bereich("wild/t4", "Zweiter Leitstand")]
        erg = js(AUSWAHL, s=s, r=WILD, m=WILD_M, ziel={"projekt": "alpha-ordner", "repo": "beta-repo"})
        assert erg == [[["wild/t3", "betarepo"]], "wild/t3"]
        ohne = js(AUSWAHL, s=[s[0], s[2]], r=WILD, m=WILD_M, ziel=None)
        assert len(ohne[0]) == 1 and ohne[0][0][1] == "betarepo"


@braucht_node
class TestLeitstandNamensregel:  # Gegenprüfung F001: nur „… Leitstand“ oder „Leitstand …“, ohne Ticketnummer
    def adressen(self, js, s):
        return js("return g.empfaenger(d.s, d.r, d.m).map(e => e.adresse);", s=s, r=WILD, m=WILD_M)

    def test_arbeitssitzungen_mit_dem_wort_sind_keine_leitstaende(self, js):
        nein = [bereich("wild/t1", "Leitstand-Bug beheben"), dict(bereich("wild/t2", "Leitstand Eingabefeld"), ticket="1257"),
                dict(bereich("wild/t3", "Bau"), bereich="#1257 Leitstand Eingabefeld")]
        for s in nein:
            assert self.adressen(js, [s]) == [None], s

    def test_leitstand_am_ende_oder_am_anfang(self, js):
        assert self.adressen(js, [bereich("wild/t1", "flash-u Leitstand")]) == ["wild/t1"]
        assert self.adressen(js, [bereich("wild/t1", "Leitstand alpha")]) == ["wild/t1"]

    def test_bereichsname_vor_pane_titel(self, js):
        s = dict(bereich("wild/t1", "Claude Code"), bereich="flash-u Leitstand")
        assert self.adressen(js, [s]) == ["wild/t1"]
        term = [{"address": "t1", "cwd": "/Users/erika/Developer/shop", "labels": {}, "state": "live"}]
        agent = [{"address": "t1", "pane": "p", "status": "idle", "since": 1, "app": "claude-code", "pane_name": "Claude Code", "space_name": "shop Leitstand"}]
        assert js("return m.sitzungen(d.a, d.t, [], '{}', '/Users/erika').map(s => s.bereich);", a=agent, t=term) == ["shop Leitstand"]
