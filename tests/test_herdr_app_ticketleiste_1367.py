"""Ticket-Leiste in „Klassisch“ (#1367): richtiges Projekt, Ticket aus Name/Zweig/Workflow, Projektstand, Wegklappen.

Logik über node mit erfundenen Daten (Muster test_herdr_app_ticketleiste_1278.py). Festgelegte Schnittstelle:

- projekte.js (openspec-projekte/modell.js):
  gitdirAus(inhalt, wurzel) -> absoluter Pfad aus „gitdir: …“ (relativ zur Wurzel möglich), sonst null.
  repoZwischenspeicher(lesen): findet die Arbeitskopie auch, wenn `.git` eine Datei mit gitdir-Verweis ist (Konfiguration im
  gemeinsamen Ordner `<repo>/.git/config`) oder die Sitzung in einem Unterordner steht (sucht aufwärts). Gelesen wird stets über
  lesen(pfad, rechner), also auch auf entfernten Rechnern.
  ortVon(lesen, cwd) -> { zweig, workflow }: Zweig aus HEAD der Arbeitskopie, Workflow aus <Arbeitskopie>/.claude/active_workflow.
- issue.js:
  issueRepos(x, rechnerJson, repos): ohne GitHub-Ziel, Einstellung und bekanntes Repo -> [] (kein geratener Name, AC-2).
  issueOrt(x, nr, rechnerJson, repos) -> { repos, nr, key } | null (null ohne Nummer oder ohne Repo).
  nummerAus(name) -> Nummer aus „#N…“, „…issue-N…“, „…-N“, sonst "".
  ticketKandidaten(s, ort, gemerkt) -> Nummern in Rangfolge Label > „#N“ vorn im Namen > Workflow der eigenen Arbeitskopie >
  gemerkt > geteilter Workflow-Zeiger des Haupt-Checkouts > Zweig > übriger Name, jede einmal. ortVon liefert dazu `eigen`.
  Gemerkt wird { nr, zweig } je Sitzung, erst mit gelesenem Ort, gültig nur auf demselben Zweig.
  sitzungsTicket(s, { ort, gemerkt, issues, issueVon, getrennt }) -> { i, liste, gemerkt, getrennt }: i das erste Ticket, das es
  gibt (ladend und „nicht erreichbar“ zählen als Treffer), gemerkt die Merkliste je Sitzung (nur Label-Tickets, die es gibt).
  istLeitstand(s), spalteZustand({ s, wahl, aelter, bereit, ortGeladen }) -> "leer" | "offen" | "da", spalteLeer(…) (= "leer"),
  ticketSichtbar({ …, leer }), ticketKnopf({ an, zustand }) (nur bei bestätigtem Ticket), issueFaellig(e, jetzt), githubFaellig({ github, leitstand }),
  standLage({ ghFehler, github, um }).
- modell.js: projektStand(bild, s) -> { projekt, wartetKopf, wartet: [{nr, titel, dauer}], laeuftKopf, laeuft: [{nr, titel, schritt}],
  epics: [{nr, titel, fertig, gesamt, text}] }.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

CORE = Path(__file__).resolve().parents[1] / "core/herdr-app"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
MIN = 60_000
JETZT = 1_000_000 * MIN

DATEIEN = {"issue.js": "openspec-cockpit/issue.js", "modell.js": "openspec-cockpit/modell.js", "backlog.js": "openspec-cockpit/backlog.js",
           "balken.js": "openspec-cockpit/balken.js", "entscheidungen.js": "openspec-cockpit/entscheidungen.js",
           "projekte.js": "openspec-projekte/modell.js", "lagebild.js": "openspec-tickets/lagebild.js"}
ORIGIN = '[core]\n\tbare = false\n[remote "origin"]\n\turl = git@github.com:henemm/shop.git\n'


@pytest.fixture
def js(tmp_path):
    for name, quelle in DATEIEN.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as i from './issue.js'; import * as p from './projekte.js'; import * as m from './modell.js';\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


# Erfundener Rechner: Dateien je Pfad; fehlende werfen (wie ein Ordner oder eine fehlende Datei beim Lesen).
LESER = """const gelesen = [], lesen = async (pfad, rechner) => { gelesen.push([rechner, pfad]);
  if (pfad in d.f) return d.f[pfad]; throw new Error('ENOENT'); };"""


def sitzung(adresse="t1", name="Texte glätten", label=None, cwd="/u/shop", status="idle", ticket="", **mehr):
    labels = {"openspec.ticket": label} if label else {}
    labels.update({f"openspec.{k}": v for k, v in mehr.pop("labels", {}).items()})
    return {"address": adresse, "name": name, "titel": name, "ticket": ticket, "status": status, "projekt": "shop", "repo": "shop",
            "rechner": "iMac", "since": JETZT - 12 * MIN, "schritt": mehr.pop("schritt", ""),
            "terminal": {"address": adresse, "cwd": cwd, "labels": labels, "created_ms": 1}, **mehr}


# --- AC-1: GitHub-Ziel aus origin, auch mit gitdir-Verweis oder im Unterordner, auf jedem Rechner ----------------------------

@braucht_node
def test_gitdir_verweis(js):  # AC-1
    erg = js("return [p.gitdirAus('gitdir: /u/repo/.git/worktrees/wt\\n', '/u/wt'), p.gitdirAus('gitdir: ../repo/.git/worktrees/wt', '/u/wt'),"
             " p.gitdirAus('kaputt', '/u/wt'), p.gitdirAus(null, '/u/wt'), p.gitdirAus('gitdir: ./.git/modules/a', '/u/x')];")
    assert erg == ["/u/repo/.git/worktrees/wt", "/u/repo/.git/worktrees/wt", None, None, "/u/x/.git/modules/a"]


@braucht_node
def test_repo_aus_gitdir_und_unterordner_auf_entferntem_rechner(js):  # AC-1
    f = {"/u/shop-121/.git": "gitdir: /u/shop/.git/worktrees/shop-121\n", "/u/shop/.git/config": ORIGIN,
         "/u/rel/.git": "gitdir: ../shop/.git/worktrees/rel\n"}
    erg = js(LESER + """const z = p.repoZwischenspeicher(lesen);
      const r = await Promise.all(['/u/shop-121', '/u/shop/src/app', '/u/rel/lib', '/u/nichts/da'].map(c => z.lies('srv', c)));
      return [r, z.repo('srv', '/u/shop-121'), [...new Set(gelesen.map(g => g[0]))]];""", f=f)
    assert erg == [["shop", "shop", "shop", None], "shop", ["srv"]]  # jeder Lesevorgang auf dem Rechner der Sitzung


@braucht_node
def test_zweig_und_workflow_der_arbeitskopie(js):  # AC-1 / AC-3: auch über gitdir-Verweis, auf dem Rechner der Sitzung
    f = {"/u/wt/.git": "gitdir: /u/shop/.git/worktrees/wt\n", "/u/shop/.git/worktrees/wt/HEAD": "ref: refs/heads/worktree-issue-118\n",
         "/u/wt/.claude/active_workflow": "issue-118-gutscheine", "/u/shop/.git/HEAD": "8f3c2a1b\n", "/u/shop/.git/config": ORIGIN}
    erg = js(LESER + "return [await p.ortVon(p => lesen(p, 'srv'), '/u/wt/src'), await p.ortVon(p => lesen(p, 'srv'), '/u/shop'),"
             " await p.ortVon(p => lesen(p, 'srv'), '/u/fremd')];", f=f)
    # eigen: .git ist eine Datei (eigene Arbeitskopie, eigener Workflow-Zeiger), im Haupt-Checkout geteilt (F010)
    assert erg == [{"zweig": "worktree-issue-118", "workflow": "issue-118-gutscheine", "eigen": True},
                   {"zweig": "", "workflow": "", "eigen": False}, {"zweig": "", "workflow": "", "eigen": False}]


# --- AC-2: kein geratener Name -------------------------------------------------------------------------------------------

@braucht_node
def test_kein_geratener_repo_name(js):  # AC-2
    r = json.dumps({"iMac": {"issues": {"laden": ["henemm/shop"]}}})
    erg = js("return [i.issueRepos({ projekt: 'shop-121', repo: null }, '{}', ['shop']), i.issueRepos({ projekt: 'shop-121', repo: null }, '{}', undefined),"
             " i.issueRepos({ projekt: 'Shop', repo: null }, '{}', ['shop']), i.issueRepos({ projekt: 'x', repo: 'shop' }, '{}', []),"
             " i.issueRepos({ projekt: 'laden', repo: null }, d.r, []), i.issueOrt({ projekt: 'shop-121', repo: null }, '120', '{}', ['shop']),"
             " i.issueOrt({ projekt: 'x', repo: 'shop' }, '120', '{}', []), i.issueOrt({ projekt: 'x', repo: 'shop' }, '', '{}', [])];", r=r)
    assert erg == [[], [], ["henemm/shop"], ["henemm/shop"], ["henemm/shop"], None,
                   {"repos": ["henemm/shop"], "nr": "120", "key": "henemm/shop#120"}, None]


@braucht_node
def test_ohne_repo_geht_keine_abfrage_hinaus(js):  # AC-2
    erg = js("const gefragt = []; const s = d.s, ort = { workflow: 'issue-120-x' };"
             " const w = i.sitzungsTicket(s, { ort, issueVon: (x, nr) => i.issueOrt(x, nr, '{}', ['anderes']) });"
             " await i.issueSuche(w.liste.flatMap(k => k.repos), async (b, r) => { gefragt.push(r); return { art: 'unbekannt' }; });"
             " return [w.i, w.liste, gefragt];", s=sitzung(name="shop-121", repo=None, projekt="shop-121"))
    assert erg == [None, [], []]


# --- AC-3: Nummer aus Label, Workflow, Zweig oder Sitzungsname, nur wenn es das Issue gibt ---------------------------------

@braucht_node
def test_nummer_aus_namen(js):  # AC-3
    namen = ["#120 Gutscheine", "issue-120-gutscheine", "worktree-issue-120", "shop-120", "Texte glätten", "", None, "Version 2.0", "#x 12"]
    assert js("return d.n.map(n => i.nummerAus(n));", n=namen) == ["120", "120", "120", "120", "", "", "", "", ""]


@braucht_node
def test_rangfolge_label_workflow_zweig_name(js):  # AC-3
    s = sitzung(name="shop-40", label="henemm/shop#10")
    erg = js("return [i.ticketKandidaten(d.s, d.o, ''), i.ticketKandidaten(d.s, d.o, '5'), i.ticketKandidaten(d.ohne, d.o, ''),"
             " i.ticketKandidaten(d.ohne, { workflow: 'issue-40-x', zweig: 'worktree-issue-40' }, ''), i.ticketKandidaten(d.ohne, {}, ''), i.ticketKandidaten(null, null, '')];",
             s=s, o={"workflow": "issue-20-x", "zweig": "worktree-issue-30", "eigen": True}, ohne=sitzung(name="shop-40"))
    assert erg == [["10", "20", "30", "40"], ["10", "20", "5", "30", "40"], ["20", "30", "40"], ["40"], ["40"], []]


WAHL = """const von = (x, nr) => i.issueOrt(x, nr, '{}', ['shop']), k = nr => `henemm/shop#${nr}`;
  const wahl = (s, ort, issues, mehr = {}) => i.sitzungsTicket(s, { ort, issues, issueVon: von, ...mehr });"""


@braucht_node
def test_erstes_ticket_das_es_gibt(js):  # AC-3
    erg = js(WAHL + """const da = { art: 'da', issue: { nr: 'x' }, um: 1 }, weg = { art: 'unbekannt', um: 1 }, aus = { art: 'getrennt', um: 1 };
      const o = { workflow: 'issue-20-x', zweig: 'worktree-issue-30' };
      return [wahl(d.l, o, { [k(10)]: da, [k(20)]: da }).i?.nr, wahl(d.l, o, { [k(10)]: weg, [k(20)]: da }).i?.nr,
        wahl(d.l, o, { [k(10)]: weg, [k(20)]: weg, [k(30)]: da }).i?.nr, wahl(d.l, o, { [k(10)]: weg, [k(20)]: weg, [k(30)]: weg, [k(40)]: da }).i?.nr,
        wahl(d.l, o, { [k(10)]: weg, [k(20)]: weg, [k(30)]: weg, [k(40)]: weg }).i, wahl(d.l, o, {}).i?.nr, wahl(d.l, o, { [k(10)]: aus }).i?.nr,
        wahl(d.l, o, {}).liste.map(x => x.nr)];""", l=sitzung(name="shop-40", label="10"))
    assert erg == ["10", "20", "30", "40", None, "10", "10", ["10", "20", "30", "40"]]


# --- AC-4: das zuletzt bearbeitete Ticket bleibt ---------------------------------------------------------------------------

@braucht_node
def test_zuletzt_bearbeitetes_ticket_bleibt(js):  # AC-4
    erg = js(WAHL + """const da = { art: 'da', issue: { nr: '120' }, um: 1 }, issues = { [k(120)]: da, [k(7)]: da };
      const erst = wahl(d.mit, {}, issues), danach = wahl(d.ohne, {}, issues, { gemerkt: erst.gemerkt });
      const fremd = wahl(d.ander, {}, issues, { gemerkt: erst.gemerkt }), unbekannt = wahl(d.mit, {}, { [k(120)]: { art: 'unbekannt', um: 1 } });
      const laedt = wahl(d.mit, {}, {});
      return [erst.gemerkt, danach.i?.nr, fremd.i, unbekannt.gemerkt, laedt.gemerkt, wahl(d.ohne, { workflow: 'issue-7-neu', eigen: true }, issues, { gemerkt: erst.gemerkt }).i?.nr];""",
             mit=sitzung(label="120"), ohne=sitzung(), ander=sitzung(adresse="t2"))
    # ein neuerer Workflow der eigenen Arbeitskopie verdrängt das gemerkte Ticket (F007)
    assert erg == [{"t1": {"nr": "120", "zweig": ""}}, "120", None, {}, {}, "7"]


# --- AC-5: Leitstand zeigt den Stand des Projekts ------------------------------------------------------------------------

@braucht_node
def test_stand_des_projekts(js):  # AC-5
    leit = sitzung(adresse="t0", name="Leitstand shop", status="working", labels={"rolle": "leitstand"})
    arbeit = [sitzung(adresse="t2", name="Gutscheine", status="working", ticket="120", schritt="Bau"),
              sitzung(adresse="t3", name="Zoll", status="working", ticket="131", schritt="Tests"),
              sitzung(adresse="t9", name="Anderes", status="working", ticket="5", projekt="foto", repo="foto")]
    frage = {"id": "f1", "ticket": "116", "tickets": ["116"], "dauer": "seit 12 Min.", "steht": False, "projekt": "shop", "repo": "shop",
             "sitzung": sitzung(adresse="t4", name="Versand", status="blocked", ticket="116")}
    teile = lambda *t: [{"nr": n, "titel": ti, "fertig": f, "repo": "shop"} for n, ti, f in t]
    github = {"heute": [], "repos": ["shop"], "epics": [
        {"repo": "shop", "nr": "100", "titel": "Bezahlen", "ziel": "", "unter": [], "teile": teile(
            ("116", "Versandkosten", False), ("120", "Gutscheine", False), ("101", "a", True), ("102", "b", True), ("103", "c", False))},
        {"repo": "shop", "nr": "130", "titel": "Versand ins Ausland", "ziel": "", "unter": [], "teile": teile(
            ("131", "Zollangaben", False), ("132", "d", True), ("133", "e", False), ("134", "f", False))}]}
    erg = js("const alle = [d.leit, ...d.arbeit, d.frage.sitzung], bild = m.cockpit(alle, [d.frage], d.gh);"
             " return [m.projektStand(bild, d.leit), i.istLeitstand(d.leit), i.istLeitstand(d.arbeit[0])];",
             leit=leit, arbeit=arbeit, frage=frage, gh=github)
    stand, ja, nein = erg
    assert (ja, nein) == (True, False)
    assert stand["projekt"] == "shop"
    assert stand["wartetKopf"] == "Wartet auf dich · 1" and stand["wartet"] == [{"nr": "116", "titel": "Versandkosten", "dauer": "12 Min."}]
    assert stand["laeuftKopf"] == "Läuft · 2"
    assert stand["laeuft"] == [{"nr": "120", "titel": "Gutscheine", "schritt": "Bau"}, {"nr": "131", "titel": "Zollangaben", "schritt": "Tests"}]
    assert [(e["nr"], e["titel"], e["text"]) for e in stand["epics"]] == [("100", "Bezahlen", "2 von 5 fertig"), ("130", "Versand ins Ausland", "1 von 4 fertig")]


def test_stand_des_projekts_in_der_leiste():  # AC-5: Kopf und Teile in main.js
    haupt = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    for teil in ("Stand des Projekts", "projektStand", "istLeitstand", "wartetKopf", "laeuftKopf", "Ticket dieser Sitzung"):
        assert teil in haupt, teil


# --- AC-6: ohne Ticket klappt die Spalte weg ---------------------------------------------------------------------------

@braucht_node
def test_spalte_klappt_weg(js):  # AC-6
    erg = js(WAHL + """const weg = { art: 'unbekannt', um: 1 }, aus = { art: 'getrennt', um: 1 };
      const leer = (s, issues, mehr = {}) => i.spalteLeer({ s, wahl: wahl(s, {}, issues), aelter: false, bereit: true, ortGeladen: true, ...mehr });
      return [leer(d.ohne, {}), leer(d.nirgends, { [k(999)]: weg }), leer(d.mit, {}), leer(d.mit, { [k(120)]: aus }), leer(d.leit, {}),
        leer(null, {}), leer(d.ohne, {}, { aelter: true }), leer(d.ohne, {}, { bereit: false }),
        i.spalteLeer({ s: d.ohne, wahl: { i: null, getrennt: true }, aelter: false, bereit: true, ortGeladen: true })];""",
             ohne=sitzung(), nirgends=sitzung(name="#999 Tippfehler"), mit=sitzung(label="120"), leit=sitzung(labels={"rolle": "leitstand"}))
    assert erg == [True, True, False, False, False, True, False, False, False]


@braucht_node
def test_weggeklappt_ohne_knopf_und_wieder_da(js):  # AC-6
    erg = js("return [i.ticketSichtbar({ gemerkt: true, breite: 1600, leer: true }), i.ticketSichtbar({ breite: 1600, leer: true }),"
             " i.ticketSichtbar({ gemerkt: true, breite: 1100, trotzdem: true, leer: true }), i.ticketSichtbar({ breite: 1600, leer: false }),"
             " i.ticketKnopf({ an: false, zustand: 'leer' }), i.ticketKnopf({ an: false, zustand: 'da' }), i.ticketKnopf({ an: true, zustand: 'da' })];")
    assert erg == [False, False, False, True, False, True, False]


def test_keine_meldung_ohne_ticket_in_der_leiste():  # AC-6: der Kopf zeigt „Ticket zeigen“ nur bei nicht leerer Spalte
    haupt = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    assert "ticketKnopf(" in haupt and "ticketArt" in haupt and "spalteZustand(" in haupt


# --- Was sich nicht ändern darf ------------------------------------------------------------------------------------------

@braucht_node
def test_ausgeblendet_bleibt_ausgeblendet(js):  # gemerkte Wahl und schmales Fenster wie #1278
    erg = js("return [{ gemerkt: false, breite: 1600, leer: false }, { gemerkt: true, breite: 1100, leer: false },"
             " { gemerkt: true, breite: 1100, trotzdem: true, leer: false }, { gemerkt: false, breite: 1600 }].map(x => i.ticketSichtbar(x));")
    assert erg == [False, False, True, False]


@braucht_node
def test_nicht_erreichbar_bleibt_sichtbar(js):  # GitHub nicht erreichbar: Meldung und letzter Stand, Spalte bleibt
    erg = js(WAHL + """const s = d.mit, alt = { art: 'getrennt', issue: { nr: '120', kurz: null }, um: 2, geladen: 1 };
      const w = wahl(s, {}, { [k(120)]: alt }), ohneRepo = i.sitzungsTicket(d.ohneRepo, { ort: {}, issues: {}, issueVon: (x, nr) => i.issueOrt(x, nr, '{}', undefined), getrennt: true });
      return [w.i?.nr, i.ticketLage(w.i, alt).inhalt, i.ticketLage(w.i, alt).lage.startsWith('GitHub ist gerade nicht erreichbar.'),
        i.spalteLeer({ s, wahl: w, aelter: false, bereit: true, ortGeladen: true }), ohneRepo.getrennt, i.spalteLeer({ s: d.ohneRepo, wahl: ohneRepo, aelter: false, bereit: true, ortGeladen: true })];""",
             mit=sitzung(label="120"), ohneRepo=sitzung(label="120", repo=None, projekt="laden"))
    assert erg == ["120", True, True, False, True, False]


def test_leiste_nimmt_nie_die_tastatur():
    haupt = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    assert 'if (this.teil === "ticket") return; // die Leiste nimmt der Sitzung nie die Tastatur' in haupt
    assert '"lw-t-zurueck"' in haupt and '"lw-t-vor"' in haupt  # Verlauf-Pfeile wie bisher (#1310)


# --- Gegenprüfung (F001–F008) ------------------------------------------------------------------------------------------
GELADEN = 1_797_685_500_000  # 2026-12-19T13:05:00Z, in Berlin 14:05


@braucht_node
def test_f001_leitstand_laedt_github_neu(js):
    erg = js("return [i.githubFaellig({ github: {}, leitstand: true }), i.githubFaellig({ github: {}, leitstand: false }),"
             " i.githubFaellig({ github: null, leitstand: false })];")
    assert erg == [True, False, True]
    assert "githubFaellig(" in (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")


@braucht_node
def test_f002_nur_bestaetigte_tickets_in_den_verlauf(js):
    erg = js(WAHL + """const da = { art: 'da', issue: { nr: '120' }, um: 1 }, aus = { art: 'getrennt', um: 1 };
      return [wahl(d.mit, {}, {}).da, wahl(d.mit, {}, { [k(120)]: da }).da, wahl(d.mit, {}, { [k(120)]: aus }).da];""", mit=sitzung(label="120"))
    assert erg == [False, True, False]
    haupt = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    assert "if (!w?.da || aelter) return;" in haupt


@braucht_node
def test_f003_knopf_nur_bei_bestaetigtem_ticket_und_nachschlagen_auch_ausgeblendet(js):
    erg = js(WAHL + """const da = { art: 'da', issue: { nr: '120' }, um: 1 }, weg = { art: 'unbekannt', um: 1 }, aus = { art: 'getrennt', um: 1 };
      const z = (s, issues, mehr = {}) => i.spalteZustand({ s, wahl: wahl(s, {}, issues), aelter: false, bereit: true, ortGeladen: true, ...mehr });
      return [z(d.mit, {}), z(d.mit, { [k(120)]: da }), z(d.mit, { [k(120)]: aus }), z(d.mit, { [k(120)]: weg }), z(d.leit, {}),
        z(d.mit, {}, { bereit: false }), z(d.mit, { [k(120)]: weg }, { aelter: true })];""",
             mit=sitzung(label="120"), leit=sitzung(labels={"rolle": "leitstand"}))
    assert erg == ["offen", "da", "da", "leer", "da", "offen", "da"]
    haupt = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    assert "ticketAn && bereit" not in haupt  # ausgeblendet oder schmal wird trotzdem nachgeschlagen


@braucht_node
def test_f004_unbekannt_wird_nach_ablauf_neu_gefragt(js):
    erg = js("const j = 1_000_000; return [i.issueFaellig({ art: 'unbekannt', um: j - 61000 }, j), i.issueFaellig({ art: 'unbekannt', um: j - 1000 }, j),"
             " i.issueFaellig({ art: 'getrennt', um: j - 16000 }, j), i.issueFaellig({ art: 'getrennt', um: j - 1000 }, j),"
             " i.issueFaellig({ um: 0 }, j), i.issueFaellig({ um: 0, laedt: true }, j)];")
    assert erg == [True, False, True, False, True, False]
    assert "issueFaellig(" in (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")


@braucht_node
def test_f005_jedes_bestaetigte_ticket_wird_gemerkt(js):
    erg = js(WAHL + """const da = { art: 'da', issue: { nr: 'x' }, um: 1 }, issues = { [k(7)]: da, [k(8)]: da };
      const ausName = wahl(d.name, {}, issues), ausZweig = wahl(d.ohne, { zweig: 'worktree-issue-8' }, issues);
      return [ausName.gemerkt, ausZweig.gemerkt, wahl(d.ohne, {}, issues, { gemerkt: ausName.gemerkt }).i?.nr,
        wahl(d.label, {}, issues, { gemerkt: { t1: { nr: '8', zweig: '' } } }).i?.nr];""",
             name=sitzung(name="#7 Texte"), ohne=sitzung(), label=sitzung(label="7"))
    assert erg == [{"t1": {"nr": "7", "zweig": ""}}, {"t1": {"nr": "8", "zweig": "worktree-issue-8"}}, "7", "7"]


@braucht_node
def test_f006_datum_ist_keine_ticketnummer(js):
    namen = ["notizen-2026-12-21", "release-2026-1-5", "shop-121", "issue-120-2026-12-21"]
    assert js("return d.n.map(n => i.nummerAus(n));", n=namen) == ["", "", "121", "120"]


@braucht_node
def test_f007_rangfolge_name_vor_geteiltem_workflow(js):
    erg = js("return [i.ticketKandidaten(d.a, d.o, '5'), i.ticketKandidaten(d.b, d.o, '5'), i.ticketKandidaten(d.l, d.o, '5')];",
             a=sitzung(name="#7 Texte"), b=sitzung(name="shop-40"), l=sitzung(name="#7 Texte", label="9"),
             o={"workflow": "issue-20-x", "zweig": "worktree-issue-30", "eigen": True})
    assert erg == [["7", "20", "5", "30"], ["20", "5", "30", "40"], ["9", "7", "20", "5", "30"]]


@braucht_node
def test_f008_leitstand_meldet_nicht_erreichbar(js):
    erg = js("return [i.standLage({ ghFehler: true, github: {}, um: d.g }), i.standLage({ ghFehler: true, github: null, um: 0 }),"
             " i.standLage({ ghFehler: false, github: {}, um: d.g })];", g=GELADEN)
    assert erg == ["GitHub ist gerade nicht erreichbar. Stand von 14:05.", "GitHub ist gerade nicht erreichbar.", ""]
    assert "standLage(" in (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")


@braucht_node
def test_klappt_erst_weg_wenn_der_ort_geladen_ist(js):
    erg = js(WAHL + "return [false, true].map(o => i.spalteZustand({ s: d.ohne, wahl: wahl(d.ohne, {}, {}), aelter: false, bereit: true, ortGeladen: o }));",
             ohne=sitzung())
    assert erg == ["offen", "leer"]


# --- Zweite Gegenprüfung (F009–F011) -------------------------------------------------------------------------------------
DA = "const da = { art: 'da', issue: { nr: 'x' }, um: 1 };"


@braucht_node
def test_f009_zweigwechsel_verdraengt_das_gemerkte_ticket(js):  # Probe 1: Zweig …-30 wechselt auf …-50
    erg = js(WAHL + DA + """const issues = { [k(30)]: da, [k(50)]: da };
      const erst = wahl(d.s, { zweig: 'worktree-issue-30', workflow: '', eigen: true }, issues);
      const dann = wahl(d.s, { zweig: 'worktree-issue-50', workflow: '', eigen: true }, issues, { gemerkt: erst.gemerkt });
      const zurueck = wahl(d.s, { zweig: 'main', workflow: '', eigen: false }, issues, { gemerkt: dann.gemerkt });
      return [erst.i?.nr, erst.gemerkt, dann.i?.nr, dann.gemerkt, zurueck.i];""", s=sitzung())
    assert erg == ["30", {"t1": {"nr": "30", "zweig": "worktree-issue-30"}}, "50", {"t1": {"nr": "50", "zweig": "worktree-issue-50"}}, None]


@braucht_node
def test_f009_nichts_merken_solange_der_ort_laedt(js):  # Probe 2: Sitzung „shop-2“, Zweig …-50 kommt erst später
    erg = js(WAHL + DA + """const issues = { [k(2)]: da, [k(50)]: da };
      const vorher = wahl(d.s, undefined, issues);
      const nachher = wahl(d.s, { zweig: 'worktree-issue-50', workflow: '', eigen: true }, issues, { gemerkt: vorher.gemerkt });
      return [vorher.i?.nr, vorher.gemerkt, nachher.i?.nr, nachher.gemerkt];""", s=sitzung(name="shop-2"))
    assert erg == ["2", {}, "50", {"t1": {"nr": "50", "zweig": "worktree-issue-50"}}]


@braucht_node
def test_f010_geteilter_workflow_zeiger_im_haupt_checkout(js):  # Label 120 gezeigt, Label weg, geteilter Zeiger issue-200
    erg = js(WAHL + DA + """const issues = { [k(120)]: da, [k(200)]: da }, haupt = { zweig: 'main', workflow: 'issue-200-x', eigen: false };
      const erst = wahl(d.mit, { zweig: 'main', workflow: '', eigen: false }, issues);
      return [wahl(d.ohne, haupt, issues, { gemerkt: erst.gemerkt }).i?.nr, wahl(d.ohne, { ...haupt, eigen: true }, issues, { gemerkt: erst.gemerkt }).i?.nr,
        wahl(d.ohne, haupt, issues).i?.nr, i.ticketKandidaten(d.ohne, haupt, '120'), i.ticketKandidaten(d.ohne, { ...haupt, eigen: true }, '120')];""",
             mit=sitzung(label="120"), ohne=sitzung())
    assert erg == ["120", "200", "200", ["120", "200"], ["200", "120"]]

@braucht_node
def test_phasenspur_stand_1600(js):
    """#1600: Die Ticket-Leiste bekommt die Phasenspur; spurStand ordnet Phase und Segment zu."""
    erg = js("return [m.spurStand('Kontext'), m.spurStand('Bau'), m.spurStand('Abnahme'), m.spurStand('Auslieferung'), m.spurStand(''), m.spurStand('x'), m.SPUR.length];")
    assert erg == [0, 5, 7, 7, -1, -1, 8]


def test_ticketseite_zeigt_phasenspur_1600():
    """#1600: ticketSeite baut die Spur für die Phase der gewählten Sitzung ein (Quelle: s.schritt)."""
    quelle = (CORE / "openspec-cockpit/main.js").read_text(encoding="utf-8")
    seite = quelle[quelle.index("  ticketSeite(t, alle) {"):quelle.index("  projektTeile(t, st)")]
    assert "this.phaseBlock(t, ziel.s)" in seite
    assert "spurStand(s?.schritt)" in quelle and '"lw-t-spur"' in quelle
