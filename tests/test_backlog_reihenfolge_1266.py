"""Backlog-Reihenfolge und Epic-Zuordnung im Cockpit (#1266): reine Logik in reihenfolge.js über node, erfundene Daten.

Spec: docs/specs/fast/backlog-reihenfolge-1266.md (AC-1 bis AC-6). Kein Netz: GitHub und die Datei
`backlog-reihenfolge.json` werden als injizierte Funktionen nachgestellt.

API von core/herdr-app/openspec-cockpit/reihenfolge.js (ES-Modul, rein, ohne Netz), die diese Tests festlegen:

  Begriffe
    id        "repo#nr" (immer Repo + Nummer).
    projekte  Ergebnis von backlog.gliedern(...) (Projekt > Epic > Issue, Felder wie dort: name, repos, epics,
              ohneEpic, hinweise; Knoten mit repo, nr, titel, prio, epic, unter, issues).
    datei     Inhalt von backlog-reihenfolge.json: {version: 1, epics: [id, ...], ohneEpic: [id, ...]}, je eine
              Liste über alle Projekte; die Folge eines Projekts ist die Teilfolge seiner Einträge. null = leer.
    teile     {epicId: [id, ...]}: Reihenfolge der Unter-Issues je Epic, wie GitHub sie liefert.
    platz     0-basiert (Index in der Gruppe); Texte zählen ab 1.
    Gruppe    die Epics eines Projekts, „Ohne Epic“ eines Projekts, oder die Teile (issues) eines Epics.

  sortieren(projekte, datei, teile) -> projekte
    Epics und „Ohne Epic“ je Projekt: Einsortiertes zuerst in gespeicherter Folge, danach der Rest nach Priorität
    (hoch, mittel, niedrig, ohne), dann Nummer. Teile eines Epics nach `teile`, nicht Gelistetes dahinter nach
    Priorität und Nummer; Unter-Epics bleiben in `unter` (vor den Issues). Einträge geschlossener oder inzwischen
    zugeordneter Issues werden ignoriert.
  wo(projekte, id) -> {epic: epicId | null, platz}     epic null = oberste Ebene (Epics bzw. „Ohne Epic“).
  platzText(projekte, id) -> "Platz 1 von 4 in „Ohne Epic“" bzw. "Platz 2 von 3 in „Bezahlen“".

  Plan (Ergebnis von umordnen/zuordnen/rueckgaengig): {datei, schritte, meldung, ...intern}
    datei     neue vollständige Datei bei Änderungen der obersten Ebene, sonst null.
    schritte  GitHub-Änderungen in Reihenfolge:
                {art: "zuordnen", epic, issue, ersetzen}   addSubIssue (ersetzen = replaceParent, Issue hatte ein Epic)
                {art: "loesen",   epic, issue}             removeSubIssue
                {art: "reihen",   epic, issue, nach, vor}  reprioritizeSubIssue; nach/vor = Nachbar-id oder null
    Abgelehnt: {fehler: Text} (ohne schritte/datei).
  umordnen(projekte, datei, id, platz) -> Plan
    Oberste Ebene: neue Teilfolge des Projekts = gezeigte Folge nach dem Verschieben bis einschließlich zum
    Eintrag bzw. zum letzten schon Einsortierten (beim ersten Umordnen also er und alle darüber). Einträge anderer
    Projekte behalten ihre Folge; veraltete Einträge fallen weg, aber nur, wenn ihr Repo vollständig geladen ist.
    In einem Epic: datei null, ein Schritt "reihen".
  zuordnen(projekte, id, epicId | null, platz = null) -> Plan
    epicId null = herausnehmen. platz null = ans Ende des Epics (Taste E). Nur Epics desselben Projekts,
    nur Issues (kein Epic unter ein Epic). meldung: "#131 steht jetzt in „Bezahlen“, Platz 2." bzw.
    "#131 gehört zu keinem Epic mehr."
  anwenden(projekte, datei, plan) -> {projekte, datei}     sofortige Anzeige (optimistisch).
  rueckgaengig(projekte, datei, plan | null) -> Plan | null  stellt vorheriges Epic und vorherigen Platz her;
    projekte/datei = Stand nach der Änderung. Ohne letzte Änderung null.
  async speichern(plan, io) -> Ergebnis; io = {gh(art, nutzlast), lesen() -> {datei, sha}, schreiben(datei, sha)}
    gh("teile", {epic}) -> [id, ...] liest den Stand eines Epics neu; sonst gh(schritt.art, schritt).
    schreiben wirft {status: 409} bei veraltetem sha, sonst Error bei Ausfall.
    Vor dem Schreiben wird die betroffene Gruppe neu gelesen; weicht sie ab oder kommt 409: nichts schreiben,
      {ok: false, art: "konflikt", meldung: "Inzwischen wurde die Reihenfolge woanders geändert. Du siehst jetzt
      den neuen Stand, #131 wurde nicht verschoben.", datei: neu gelesene Datei (nur bei Datei-Plänen)}.
    Schreiben auf eine frisch gelesene Datei: nur die Teilfolge des Projekts ersetzen, fremde Einträge bleiben.
    Ausfall: {ok: false, art: "fehler", meldung: "Nicht gespeichert: GitHub antwortet nicht. #131 steht wieder in
      „Ohne Epic“.", knopf: "Nochmal versuchen"}.
    Zuordnen gelungen, Einreihen gescheitert: {ok: false, neuLaden: true} (wirklichen Stand laden, nie den gewünschten).
    Erfolg: {ok: true, meldung: plan.meldung, knopf: "Rückgängig ⌘Z"}.
  epicAuswahl(projekte, id, suche) -> {suchfeld: "Epic in shop suchen", eintraege: [{epic, titel, hinweis}]}
    Epics desselben Projekts (Suche ohne Groß/Klein), das jetzige mit hinweis "jetzt hier", dazu
    {epic: null, titel: "Ohne Epic"}.
  vorschau(projekte, id, ziel) -> "In „Bezahlen“ einordnen, Platz 2" | null (Ziel nimmt nichts an).

  Bedienung; zustand = {ansicht, projekte, gewaehlt, filter, erreichbar, geladen, stand, letzte, speichert}
  Aktionen: {art: "umordnen", id, platz} · {art: "zuordnen", id, epic, platz} · {art: "epic-waehlen", id} ·
            {art: "rueckgaengig"} · {art: "gesperrt", meldung} · null (nicht zuständig, nichts zu tun).
  taste(ereignis, zustand) -> Aktion   ereignis wie KeyboardEvent {key, altKey, metaKey, shiftKey, ctrlKey}:
    ⌥↑/⌥↓ umordnen der gewählten Zeile, E epic-waehlen, ⌘Z rueckgaengig; alle anderen Tasten und alle
    anderen Ansichten -> null.
  ziehen(zustand, id, ziel) -> Aktion   ziel = {projekt, epic: epicId | null, platz: Zahl | null}.
  knoepfe(zustand) -> [{text, aktion}]   "↑ Höher", "↓ Tiefer", "Ganz nach oben", "Epic zuordnen".
  Sperren: ohne GitHub (erreichbar false) alles: "GitHub ist nicht erreichbar. Stand von 08:40 Uhr, Ändern ist
    gesperrt."; mit Filter nur Umordnen: "Reihenfolge ändern geht nur ohne Filter"; Reihenfolge nicht geladen
    (geladen false) oder Speichern läuft (speichert true): alles; Projekt nicht vollständig geladen: Umordnen.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "core/herdr-app"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
TAG = 86_400_000
JETZT = 20_000 * TAG


def issue(repo, nr, *labels, epic=None, titel=None):
    epic_repo, epic_nr = epic if epic else (None, None)
    return {"repo": repo, "nr": str(nr), "titel": titel or f"Aufgabe {nr}", "erstellt": JETZT - 5 * TAG,
            "labels": list(labels), "epicRepo": epic_repo, "epicNr": None if epic_nr is None else str(epic_nr), "hatKinder": False}


# shop: Epics #1 „Bezahlen“ (Teile 11, 12, 13), #2 „Versand“ (Teil 21), #3 „Konto“ (hoch); ohne Epic 5 (hoch),
# 131 (mittel), 8 (niedrig), 9 (ohne). lager: Epic #40 „Inventur“, ohne Epic 41, 42 (hoch).
SHOP = [issue("shop", 1, "epic", titel="Bezahlen"), issue("shop", 2, "epic", titel="Versand"),
        issue("shop", 3, "epic", "priority:high", titel="Konto"),
        issue("shop", 11, epic=("shop", 1), titel="Karte"), issue("shop", 12, "priority:high", epic=("shop", 1), titel="Rechnung"),
        issue("shop", 13, "priority:low", epic=("shop", 1), titel="Gutschein"), issue("shop", 21, epic=("shop", 2), titel="Paket"),
        issue("shop", 5, "priority:high"), issue("shop", 131, "priority:medium", titel="Warenkorb leeren"),
        issue("shop", 8, "priority:low"), issue("shop", 9)]
LAGER = [issue("lager", 40, "epic", titel="Inventur"), issue("lager", 41), issue("lager", 42, "priority:high")]
TEILE = {"shop#1": ["shop#13", "shop#11", "shop#12"], "shop#2": ["shop#21"]}


def github(shop=SHOP, lager=LAGER, lager_gesamt=None):
    return {"repos": [{"name": "shop", "gesamt": len(shop), "geladen": len(shop), "weiter": None, "issues": shop},
                      {"name": "lager", "gesamt": lager_gesamt or len(lager), "geladen": len(lager),
                       "weiter": "c1" if lager_gesamt else None, "issues": lager}]}


def datei(epics=(), ohne=()):
    return {"version": 1, "epics": list(epics), "ohneEpic": list(ohne)}


def teil(liste, repo):
    return [x for x in liste if x.startswith(f"{repo}#")]


VORSPANN = """import fs from 'node:fs'; import * as b from './backlog.js'; import * as r from './reihenfolge.js';
const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = %d;
const datei = d.datei ?? null, teile = d.teile ?? {};
const ps = r.sortieren(b.gliedern(d.gh, [], [], jetzt, {}), datei, teile);
const P = (q, n) => q.find(x => x.name === n);
const nrs = l => l.map(i => i.nr);
const epicVon = (q, n) => q.flatMap(x => x.epics).find(e => e.nr === n);
const wo = (q, id) => { const w = r.wo(q, id); return [w.epic, w.platz]; };
const zustand = { ansicht: 'backlog', projekte: ps, gewaehlt: null, filter: {}, erreichbar: true, geladen: true,
  stand: '08:40', letzte: null, speichert: false, ...(d.z ?? {}) };
const T = (key, mod = {}) => ({ key, altKey: false, metaKey: false, shiftKey: false, ctrlKey: false, ...mod });
// io: lesen liefert nacheinander d.lesen (oder wirft bei "fehler"), schreiben nach d.schreiben, gh nach d.ghJetzt/d.ghFehler.
const log = [];
const io = {
  lesen: async () => { log.push(['lesen']); const x = (d.lesen ?? []).shift(); if (!x || x === 'fehler') throw new Error('timeout'); return x; },
  schreiben: async (inhalt, sha) => { log.push(['schreiben', inhalt, sha]);
    if (d.schreiben === '409') throw Object.assign(new Error('conflict'), { status: 409 });
    if (d.schreiben === 'fehler') throw new Error('timeout'); return { sha: 'neu' }; },
  gh: async (art, nutzlast) => { log.push([art, nutzlast]);
    if (art === 'teile') return (d.ghJetzt ?? {})[nutzlast.epic] ?? [];
    if ((d.ghFehler ?? []).includes(art)) throw new Error('timeout'); return {}; },
};
""" % JETZT


@pytest.fixture
def js(tmp_path):
    quellen = {"backlog.js": "openspec-cockpit/backlog.js", "projekte.js": "openspec-projekte/modell.js",
               "lagebild.js": "openspec-tickets/lagebild.js", "reihenfolge.js": "openspec-cockpit/reihenfolge.js"}
    for name, quelle in quellen.items():
        if (CORE / quelle).exists():  # fehlt reihenfolge.js, scheitert der Import im Lauf (RED aus dem richtigen Grund)
            shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        daten.setdefault("gh", github())
        (tmp_path / "lauf.mjs").write_text(
            VORSPANN + f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n",
            encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


OBEN = "return { shop: { epics: nrs(P(ps,'shop').epics), ohne: nrs(P(ps,'shop').ohneEpic) }, lager: nrs(P(ps,'lager').ohneEpic) };"


@braucht_node
def test_sortierung(js):  # AC-1
    # Given keine gespeicherte Reihenfolge / Then Priorität, dann Nummer
    erg = js(OBEN)
    assert erg == {"shop": {"epics": ["3", "1", "2"], "ohne": ["5", "131", "8", "9"]}, "lager": ["42", "41"]}

    # Given gespeicherte Folge für „Ohne Epic“ / Then Einsortiertes zuerst in dieser Folge, der Rest nach Priorität
    erg = js(OBEN, datei=datei(ohne=["shop#9", "lager#41", "shop#8"]))
    assert erg["shop"]["ohne"] == ["9", "8", "5", "131"]
    assert erg["lager"] == ["41", "42"]  # einsortiert vor höherer Priorität
    assert erg["shop"]["epics"] == ["3", "1", "2"]

    # Given gespeicherte Folge der Epics / Then Einsortiertes zuerst, dann Priorität
    assert js(OBEN, datei=datei(epics=["shop#2"]))["shop"]["epics"] == ["2", "3", "1"]

    # Given Einträge geschlossener (shop#77) und inzwischen zugeordneter Issues (shop#11) / Then ignoriert
    erg = js(OBEN, datei=datei(ohne=["shop#77", "shop#11", "shop#8"]))
    assert erg["shop"]["ohne"] == ["8", "5", "131", "9"]
    assert js("return nrs(epicVon(ps, '1').issues);", datei=datei(ohne=["shop#11"]), teile=TEILE) == ["13", "11", "12"]

    # Given Teile eines Epics / Then ohne Reihenfolge von GitHub nach Priorität, mit ihr in dieser Folge
    assert js("return nrs(epicVon(ps, '1').issues);") == ["12", "13", "11"]
    assert js("return nrs(epicVon(ps, '1').issues);", teile=TEILE) == ["13", "11", "12"]

    # Given ein Teil fehlt in der Liste von GitHub und ein Unter-Epic / Then Fehlendes dahinter, Unter-Epic bleibt in `unter`
    mehr = SHOP + [issue("shop", 14, "priority:high", epic=("shop", 1)), issue("shop", 15, "epic", epic=("shop", 1))]
    erg = js("const e = epicVon(ps, '1'); return [nrs(e.unter), nrs(e.issues)];", gh=github(shop=mehr),
             teile={"shop#1": ["shop#13", "shop#11", "shop#15", "shop#12"]})
    assert erg == [["15"], ["13", "11", "12", "14"]]


@braucht_node
def test_erstes_umordnen(js):  # AC-2
    d0 = datei(epics=["lager#40"], ohne=["lager#42", "lager#41"])
    um = "const pl = r.umordnen(ps, datei, d.id, d.platz); return pl.datei;"

    # Given „Ohne Epic“ ohne gespeicherte Folge / When #8 nach ganz oben / Then nur er (nichts steht darüber)
    neu = js(um, datei=d0, id="shop#8", platz=0)
    assert teil(neu["ohneEpic"], "shop") == ["shop#8"]
    assert teil(neu["ohneEpic"], "lager") == ["lager#42", "lager#41"]  # andere Projekte behalten ihre Folge
    assert neu["epics"] == ["lager#40"] and neu["version"] == 1

    # When #5 zwei Plätze tiefer / Then er und alle darüber in der gezeigten Folge
    neu = js(um, datei=d0, id="shop#5", platz=2)
    assert teil(neu["ohneEpic"], "shop") == ["shop#131", "shop#8", "shop#5"]

    # Given schon gespeicherte Folge [8, 5] / When #9 auf Platz 2 / Then eingefügt, Rest bleibt
    neu = js(um, datei=datei(ohne=["shop#8", "shop#5"]), id="shop#9", platz=1)
    assert teil(neu["ohneEpic"], "shop") == ["shop#8", "shop#9", "shop#5"]

    # Given Epics ohne gespeicherte Folge / When #1 nach oben / Then nur die Epic-Liste ändert sich
    neu = js(um, datei=d0, id="shop#1", platz=0)
    assert teil(neu["epics"], "shop") == ["shop#1"] and teil(neu["epics"], "lager") == ["lager#40"]
    assert neu["ohneEpic"] == d0["ohneEpic"]

    # Given veraltete Einträge / Then im vollständig geladenen Repo entfernt, im unvollständig geladenen behalten
    alt = datei(ohne=["lager#42", "shop#77", "lager#99", "shop#8", "lager#41"])
    neu = js(um, datei=alt, id="shop#5", platz=0, gh=github(lager_gesamt=9))
    assert teil(neu["ohneEpic"], "shop") == ["shop#5", "shop#8"]
    assert teil(neu["ohneEpic"], "lager") == ["lager#42", "lager#99", "lager#41"]

    # Then die Anzeige folgt sofort der neuen Liste
    erg = js("const pl = r.umordnen(ps, datei, 'shop#8', 0); const n = r.anwenden(ps, datei, pl);"
             "return nrs(P(n.projekte, 'shop').ohneEpic);", datei=d0)
    assert erg == ["8", "5", "131", "9"]

    # Given Teile eines Epics / When #12 nach oben / Then keine Datei, ein Schritt „reihen“ bei GitHub
    erg = js("const pl = r.umordnen(ps, datei, 'shop#12', 0); return [pl.datei, pl.schritte];", datei=d0, teile=TEILE)
    assert erg == [None, [{"art": "reihen", "epic": "shop#1", "issue": "shop#12", "nach": None, "vor": "shop#13"}]]
    erg = js("const pl = r.umordnen(ps, datei, 'shop#13', 2); return pl.schritte;", teile=TEILE)
    assert erg == [{"art": "reihen", "epic": "shop#1", "issue": "shop#13", "nach": "shop#12", "vor": None}]


ZU = "const pl = r.zuordnen(ps, d.id, d.epic, d.platz ?? null); return pl;"


@braucht_node
def test_zuordnen(js):  # AC-3
    # Given Issue ohne Epic / When über E zugeordnet / Then addSubIssue, landet am Ende
    pl = js(ZU, teile=TEILE, id="shop#131", epic="shop#1")
    assert pl["schritte"] == [{"art": "zuordnen", "epic": "shop#1", "issue": "shop#131", "ersetzen": False}]
    assert pl["meldung"] == "#131 steht jetzt in „Bezahlen“, Platz 4."

    # When zwischen die Teile gezogen (Platz 2) / Then zuordnen und einreihen
    pl = js(ZU, teile=TEILE, id="shop#131", epic="shop#1", platz=1)
    assert pl["schritte"] == [{"art": "zuordnen", "epic": "shop#1", "issue": "shop#131", "ersetzen": False},
                              {"art": "reihen", "epic": "shop#1", "issue": "shop#131", "nach": "shop#13", "vor": "shop#11"}]
    assert pl["meldung"] == "#131 steht jetzt in „Bezahlen“, Platz 2."

    # Given Issue in einem Epic / When in ein anderes Epic verschoben / Then addSubIssue mit replaceParent
    pl = js(ZU, teile=TEILE, id="shop#11", epic="shop#2")
    assert pl["schritte"] == [{"art": "zuordnen", "epic": "shop#2", "issue": "shop#11", "ersetzen": True}]
    assert pl["meldung"] == "#11 steht jetzt in „Versand“, Platz 2."

    # When herausgenommen / Then removeSubIssue
    pl = js(ZU, teile=TEILE, id="shop#11", epic=None)
    assert pl["schritte"] == [{"art": "loesen", "epic": "shop#1", "issue": "shop#11"}]
    assert pl["meldung"] == "#11 gehört zu keinem Epic mehr."

    # When Ziel in einem anderen Projekt / Then abgelehnt, keine GitHub-Änderung
    pl = js(ZU, teile=TEILE, id="shop#131", epic="lager#40")
    assert pl.get("fehler") and not pl.get("schritte")
    # When ein Epic unter ein Epic gehängt werden soll / Then abgelehnt
    pl = js(ZU, teile=TEILE, id="shop#2", epic="shop#1")
    assert pl.get("fehler") and not pl.get("schritte")

    # Auswahl über E: Suchfeld, jetziges mit „jetzt hier“, dazu „Ohne Epic“, nur Epics desselben Projekts
    aw = js("return r.epicAuswahl(ps, 'shop#11', '');", teile=TEILE)
    assert aw["suchfeld"] == "Epic in shop suchen"
    titel = [e["titel"] for e in aw["eintraege"]]
    assert {"Bezahlen", "Versand", "Konto", "Ohne Epic"} <= set(titel) and "Inventur" not in titel
    assert [e["hinweis"] for e in aw["eintraege"] if e["titel"] == "Bezahlen"] == ["jetzt hier"]
    assert [e["epic"] for e in aw["eintraege"] if e["titel"] == "Ohne Epic"] == [None]
    gefunden = [e["titel"] for e in js("return r.epicAuswahl(ps, 'shop#11', 'bez');")["eintraege"]]
    assert "Bezahlen" in gefunden and "Versand" not in gefunden and "Konto" not in gefunden

    # Vorschau beim Ziehen
    assert js("return r.vorschau(ps, 'shop#131', { projekt: 'shop', epic: 'shop#1', platz: 1 });", teile=TEILE) \
        == "In „Bezahlen“ einordnen, Platz 2"
    assert js("return r.vorschau(ps, 'shop#131', { projekt: 'lager', epic: 'lager#40', platz: 0 });") is None


@braucht_node
def test_rueckgaengig(js):  # AC-4
    los = "const pl = r.zuordnen(ps, d.id, d.epic, d.platz ?? null); "
    zurueck = ("const n = r.anwenden(ps, datei, pl), nachher = wo(n.projekte, d.id);"
               "const z = r.rueckgaengig(n.projekte, n.datei, pl), w = r.anwenden(n.projekte, n.datei, z);"
               "return { vorher: wo(ps, d.id), nachher, schritte: z.schritte, wieder: wo(w.projekte, d.id) };")

    # Given #131 aus „Ohne Epic“ in „Bezahlen“ eingeordnet / When Rückgängig / Then wieder ohne Epic am alten Platz
    erg = js(los + zurueck, teile=TEILE, id="shop#131", epic="shop#1", platz=1)
    assert erg["vorher"] == [None, 1] and erg["nachher"] == ["shop#1", 1]
    assert erg["schritte"] == [{"art": "loesen", "epic": "shop#1", "issue": "shop#131"}]
    assert erg["wieder"] == erg["vorher"]

    # Given #13 von Platz 1 in „Bezahlen“ nach „Versand“ verschoben / Then zurück in „Bezahlen“, Platz 1
    erg = js(los + zurueck, teile=TEILE, id="shop#13", epic="shop#2")
    assert erg["vorher"] == ["shop#1", 0] and erg["nachher"] == ["shop#2", 1]
    assert erg["schritte"] == [{"art": "zuordnen", "epic": "shop#1", "issue": "shop#13", "ersetzen": True},
                               {"art": "reihen", "epic": "shop#1", "issue": "shop#13", "nach": None, "vor": "shop#11"}]
    assert erg["wieder"] == ["shop#1", 0]

    # Given #11 herausgenommen / Then wieder in „Bezahlen“ an Platz 2
    erg = js(los + zurueck, teile=TEILE, id="shop#11", epic=None)
    assert erg["vorher"] == ["shop#1", 1] and erg["nachher"][0] is None
    assert erg["schritte"] == [{"art": "zuordnen", "epic": "shop#1", "issue": "shop#11", "ersetzen": False},
                               {"art": "reihen", "epic": "shop#1", "issue": "shop#11", "nach": "shop#13", "vor": "shop#12"}]
    assert erg["wieder"] == ["shop#1", 1]

    # Given Umordnen in einem Epic / Then alter Platz
    erg = js("const pl = r.umordnen(ps, datei, 'shop#12', 0), n = r.anwenden(ps, datei, pl);"
             "const z = r.rueckgaengig(n.projekte, n.datei, pl), w = r.anwenden(n.projekte, n.datei, z);"
             "return [nrs(epicVon(n.projekte, '1').issues), z.schritte, nrs(epicVon(w.projekte, '1').issues)];", teile=TEILE)
    assert erg == [["12", "13", "11"], [{"art": "reihen", "epic": "shop#1", "issue": "shop#12", "nach": "shop#11", "vor": None}],
                   ["13", "11", "12"]]

    # Given erstes Umordnen in „Ohne Epic“ / Then alte Anzeige und alte Teilfolge in der Datei
    d0 = datei(ohne=["lager#42"])
    erg = js("const pl = r.umordnen(ps, datei, 'shop#8', 0), n = r.anwenden(ps, datei, pl);"
             "const z = r.rueckgaengig(n.projekte, n.datei, pl), w = r.anwenden(n.projekte, n.datei, z);"
             "return [nrs(P(n.projekte, 'shop').ohneEpic), nrs(P(w.projekte, 'shop').ohneEpic), z.datei];", datei=d0)
    assert erg[0] == ["8", "5", "131", "9"] and erg[1] == ["5", "131", "8", "9"]
    assert teil(erg[2]["ohneEpic"], "shop") == [] and teil(erg[2]["ohneEpic"], "lager") == ["lager#42"]

    # Ohne letzte Änderung nichts zurückzunehmen
    assert js("return r.rueckgaengig(ps, datei, null);") is None


KONFLIKT = "Inzwischen wurde die Reihenfolge woanders geändert. Du siehst jetzt den neuen Stand, #131 wurde nicht verschoben."
FEHLER = "Nicht gespeichert: GitHub antwortet nicht. #131 steht wieder in „Ohne Epic“."
SPEICHERN = "const pl = %s; const e = await r.speichern(pl, io); return { e, log };"
UM_131 = SPEICHERN % "r.umordnen(ps, datei, 'shop#131', 0)"
ZU_131 = SPEICHERN % "r.zuordnen(ps, 'shop#131', 'shop#1', 1)"


def schreibende(log):
    return [x for x in log if x[0] not in ("lesen", "teile")]


@braucht_node
def test_fehler_und_konflikt(js):  # AC-5
    d0 = datei(ohne=["lager#41"])

    # Given Stand unverändert, aber woanders kam ein Eintrag in lager dazu / Then geschrieben mit sha, fremdes bleibt
    frisch = datei(ohne=["lager#41", "lager#42"])
    erg = js(UM_131, datei=d0, lesen=[{"datei": frisch, "sha": "abc"}], schreiben="ok")
    assert erg["e"]["ok"] is True and erg["e"]["knopf"] == "Rückgängig ⌘Z"
    [(art, inhalt, sha)] = schreibende(erg["log"])
    assert art == "schreiben" and sha == "abc"
    assert teil(inhalt["ohneEpic"], "shop") == ["shop#131"] and teil(inhalt["ohneEpic"], "lager") == ["lager#41", "lager#42"]

    # Given die Gruppe wurde woanders geändert / Then nicht schreiben, neuen Stand zeigen
    anders = datei(ohne=["lager#41", "shop#9"])
    erg = js(UM_131, datei=d0, lesen=[{"datei": anders, "sha": "def"}], schreiben="ok")
    assert schreibende(erg["log"]) == []
    assert erg["e"]["ok"] is False and erg["e"]["art"] == "konflikt" and erg["e"]["meldung"] == KONFLIKT
    assert erg["e"]["datei"] == anders

    # Given sha veraltet (409) / Then neu lesen und den neuen Stand zeigen
    neuer = datei(ohne=["shop#8", "lager#41"])
    erg = js(UM_131, datei=d0, lesen=[{"datei": d0, "sha": "abc"}, {"datei": neuer, "sha": "xyz"}], schreiben="409")
    assert erg["e"]["ok"] is False and erg["e"]["art"] == "konflikt" and erg["e"]["meldung"] == KONFLIKT
    assert erg["e"]["datei"] == neuer

    # Given Schreiben schlägt fehl / Then Meldung mit „Nochmal versuchen“
    erg = js(UM_131, datei=d0, lesen=[{"datei": d0, "sha": "abc"}], schreiben="fehler")
    assert erg["e"]["ok"] is False and erg["e"]["art"] == "fehler"
    assert erg["e"]["meldung"] == FEHLER and erg["e"]["knopf"] == "Nochmal versuchen"
    # Given schon das Lesen schlägt fehl / Then gleiche Meldung, nichts geschrieben
    erg = js(UM_131, datei=d0, lesen=["fehler"], schreiben="ok")
    assert erg["e"]["art"] == "fehler" and erg["e"]["meldung"] == FEHLER and schreibende(erg["log"]) == []

    # Given Zuordnen und Einreihen, Teile unverändert / Then beide Schritte in Folge
    erg = js(ZU_131, teile=TEILE, ghJetzt=TEILE)
    assert [x[0] for x in schreibende(erg["log"])] == ["zuordnen", "reihen"]
    assert erg["e"] == {**erg["e"], "ok": True, "meldung": "#131 steht jetzt in „Bezahlen“, Platz 2.", "knopf": "Rückgängig ⌘Z"}

    # Given Teile des Epics woanders umgeordnet / Then nichts geändert, neuer Stand
    erg = js(ZU_131, teile=TEILE, ghJetzt={"shop#1": ["shop#11", "shop#13", "shop#12"]})
    assert schreibende(erg["log"]) == []
    assert erg["e"]["ok"] is False and erg["e"]["meldung"] == KONFLIKT

    # Given Zuordnen scheitert / Then Meldung, kein Einreihen
    erg = js(ZU_131, teile=TEILE, ghJetzt=TEILE, ghFehler=["zuordnen"])
    assert [x[0] for x in schreibende(erg["log"])] == ["zuordnen"]
    assert erg["e"]["ok"] is False and erg["e"]["meldung"] == FEHLER and erg["e"]["knopf"] == "Nochmal versuchen"

    # Given Zuordnen gelingt, Einreihen scheitert / Then wirklichen Stand neu laden, nie den gewünschten zeigen
    erg = js(ZU_131, teile=TEILE, ghJetzt=TEILE, ghFehler=["reihen"])
    assert [x[0] for x in schreibende(erg["log"])] == ["zuordnen", "reihen"]
    assert erg["e"]["ok"] is False and erg["e"]["neuLaden"] is True


GESPERRT_GH = "GitHub ist nicht erreichbar. Stand von 08:40 Uhr, Ändern ist gesperrt."
GESPERRT_FILTER = "Reihenfolge ändern geht nur ohne Filter"
AUF, AB = "T('ArrowUp', { altKey: true })", "T('ArrowDown', { altKey: true })"
KZ = "T('z', { metaKey: true })"


@braucht_node
def test_bedienung(js):  # AC-6
    z8 = {"gewaehlt": "shop#8"}
    # Tastatur: ⌥↑ ⌥↓ E ⌘Z auf der gewählten Zeile
    erg = js(f"return [r.taste({AUF}, zustand), r.taste({AB}, zustand), r.taste(T('e'), zustand),"
             f" r.taste(T('E', {{ shiftKey: true }}), zustand), r.taste({KZ}, zustand), r.taste({KZ}, {{ ...zustand, letzte: {{}} }})];",
             z=z8)
    assert erg == [{"art": "umordnen", "id": "shop#8", "platz": 1}, {"art": "umordnen", "id": "shop#8", "platz": 3},
                   {"art": "epic-waehlen", "id": "shop#8"}, {"art": "epic-waehlen", "id": "shop#8"}, None, {"art": "rueckgaengig"}]

    # Maus und Tastatur gleich: Ziehen und Knöpfe ergeben dieselbe Aktion wie die Taste
    erg = js(f"const k = Object.fromEntries(r.knoepfe(zustand).map(x => [x.text, x.aktion]));"
             f"return [r.ziehen(zustand, 'shop#8', {{ projekt: 'shop', epic: null, platz: 1 }}), r.taste({AUF}, zustand),"
             f" r.ziehen(zustand, 'shop#8', {{ projekt: 'shop', epic: null, platz: 3 }}), r.taste({AB}, zustand),"
             f" k['↑ Höher'], k['↓ Tiefer'], k['Ganz nach oben'], k['Epic zuordnen'], r.taste(T('e'), zustand)];", z=z8)
    assert erg[0] == erg[1] == erg[4] and erg[2] == erg[3] == erg[5]
    assert erg[6] == {"art": "umordnen", "id": "shop#8", "platz": 0} and erg[7] == erg[8]
    assert js("return r.platzText(ps, 'shop#5');") == "Platz 1 von 4 in „Ohne Epic“"

    # Ziehen auf ein Epic, auf „Ohne Epic“, in ein fremdes Projekt
    erg = js("return [r.ziehen(zustand, 'shop#8', { projekt: 'shop', epic: 'shop#1', platz: 1 }),"
             " r.ziehen(zustand, 'shop#11', { projekt: 'shop', epic: null, platz: null }),"
             " r.ziehen(zustand, 'shop#8', { projekt: 'lager', epic: null, platz: 0 }),"
             " r.ziehen(zustand, 'shop#8', { projekt: 'lager', epic: 'lager#40', platz: 0 })];", teile=TEILE)
    assert erg == [{"art": "zuordnen", "id": "shop#8", "epic": "shop#1", "platz": 1},
                   {"art": "zuordnen", "id": "shop#11", "epic": None, "platz": None}, None, None]

    # Mit Filter: nur Umordnen gesperrt, Zuordnen geht
    zf = {"gewaehlt": "shop#8", "filter": {"prio": "niedrig"}}
    erg = js(f"return [r.taste({AUF}, zustand), r.ziehen(zustand, 'shop#8', {{ projekt: 'shop', epic: null, platz: 0 }}),"
             " r.taste(T('e'), zustand), r.ziehen(zustand, 'shop#8', { projekt: 'shop', epic: 'shop#1', platz: null })];", z=zf)
    assert erg[0] == erg[1] == {"art": "gesperrt", "meldung": GESPERRT_FILTER}
    assert erg[2] == {"art": "epic-waehlen", "id": "shop#8"}
    assert erg[3] == {"art": "zuordnen", "id": "shop#8", "epic": "shop#1", "platz": None}

    # Ohne GitHub: alles gesperrt, mit Uhrzeit des Stands
    zg = {"gewaehlt": "shop#8", "erreichbar": False, "letzte": {}}
    erg = js(f"return [r.taste({AUF}, zustand), r.taste(T('e'), zustand), r.taste({KZ}, zustand),"
             " r.ziehen(zustand, 'shop#8', { projekt: 'shop', epic: 'shop#1', platz: 0 })];", z=zg)
    assert erg == [{"art": "gesperrt", "meldung": GESPERRT_GH}] * 4

    # Reihenfolge nicht geladen oder Speichern läuft: gesperrt
    for z in ({"gewaehlt": "shop#8", "geladen": False}, {"gewaehlt": "shop#8", "speichert": True}):
        erg = js(f"return [r.taste({AUF}, zustand), r.taste(T('e'), zustand)];", z=z)
        assert [a["art"] for a in erg] == ["gesperrt", "gesperrt"], z

    # Projekt nicht vollständig geladen: Umordnen gesperrt, Zuordnen geht
    erg = js(f"return [r.taste({AB}, zustand), r.taste(T('e'), zustand)];", z={"gewaehlt": "lager#42"}, gh=github(lager_gesamt=9))
    assert erg[0]["art"] == "gesperrt" and erg[1] == {"art": "epic-waehlen", "id": "lager#42"}

    # Ränder: oben kein ⌥↑, unten kein ⌥↓, ohne Auswahl nichts, Epic nicht zuordenbar
    erg = js(f"return [r.taste({AUF}, {{ ...zustand, gewaehlt: 'shop#5' }}), r.taste({AB}, {{ ...zustand, gewaehlt: 'shop#9' }}),"
             f" r.taste({AUF}, {{ ...zustand, gewaehlt: null }}), r.taste(T('e'), {{ ...zustand, gewaehlt: 'shop#1' }})];")
    assert erg == [None, None, None, None]

    # Bestehende Tasten bleiben: ohne ⌥/⌘ und in anderen Ansichten nicht zuständig
    erg = js("return [T('ArrowUp'), T('ArrowDown'), T('Enter'), T('Escape'), T('/'), T('z'), T('ArrowLeft', { altKey: true })]"
             ".map(e => r.taste(e, zustand));", z=z8)
    assert erg == [None] * 7
    erg = js(f"return [{AUF}, {AB}, T('e'), {KZ}].map(e => r.taste(e, {{ ...zustand, ansicht: 'tickets', letzte: {{}} }}));", z=z8)
    assert erg == [None] * 4


@braucht_node
def test_fortschritt_folgt_verschieben_1355(js):  # #1355
    """Die Epic-Zahl „f von g fertig“ folgt der Anzeige sofort (GitHub-Summe ist nach einer Änderung noch alt)."""
    gh = github()
    gh["repos"][0]["summen"] = {"shop#1": {"gesamt": 3, "fertig": 1}, "shop#2": {"gesamt": 1, "fertig": 0}}
    los = "const pl = r.zuordnen(ps, d.id, d.epic, d.platz ?? null), n = r.anwenden(ps, datei, pl); "
    fp = ("const f = (q, nr) => { const z = b.fortschritt(epicVon(q, nr)); return [z.fertig, z.gesamt]; };"
          "const z = r.rueckgaengig(n.projekte, n.datei, pl), w = r.anwenden(n.projekte, n.datei, z);")
    zahlen = "return { vorher: [f(ps, '1'), f(ps, '2')], nachher: [f(n.projekte, '1'), f(n.projekte, '2')], zurueck: [f(w.projekte, '1'), f(w.projekte, '2')] };"

    # Ohne Epic -> „Bezahlen“: 1 von 3 wird 1 von 4; Rückgängig stellt 1 von 3 her
    erg = js(los + fp + zahlen, gh=gh, teile=TEILE, id="shop#131", epic="shop#1")
    assert erg["vorher"] == [[1, 3], [0, 1]] and erg["nachher"] == [[1, 4], [0, 1]] and erg["zurueck"] == erg["vorher"]
    # „Bezahlen“ -> „Versand“: 3 wird 2, 1 wird 2; zurück wie vorher
    erg = js(los + fp + zahlen, gh=gh, teile=TEILE, id="shop#13", epic="shop#2")
    assert erg["nachher"] == [[1, 2], [0, 2]] and erg["zurueck"] == erg["vorher"]
    # Herausnehmen: 3 wird 2
    erg = js(los + fp + zahlen, gh=gh, teile=TEILE, id="shop#11", epic=None)
    assert erg["nachher"] == [[1, 2], [0, 1]] and erg["zurueck"] == erg["vorher"]
    # Umordnen im selben Epic ändert die Zahl nicht
    erg = js("const pl = r.zuordnen(ps, 'shop#11', 'shop#1', 2), n = r.anwenden(ps, datei, pl);"
             "const z = b.fortschritt(epicVon(n.projekte, '1')); return [z.fertig, z.gesamt];", gh=gh, teile=TEILE)
    assert erg == [1, 3]
