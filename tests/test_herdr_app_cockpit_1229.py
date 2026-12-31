"""Leitstand der Herdr-App (#1229): Entscheidungsstapel und Cockpit. Logik über node, Skript gegen Wegwerf-Ordner."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORE, SKRIPT = ROOT / "core/herdr-app", ROOT / "scripts/herdr_app_cockpit.py"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
MIN = 60_000
JETZT = 1_000_000 * MIN

DIALOG = """❯ Bitte bauen
 1. Alte Liste aus dem Verlauf
 2. Noch etwas Altes

Sollen Gutscheine gelten?
❯ 1. Nein, nur volle Preise (Recommended)
     schützt den Gewinn
  2. Ja, auf alles
     einfacher
  3. Type something.
  4. Chat about this
"""


@pytest.fixture
def js(tmp_path):
    for name, quelle in {"entscheidungen.js": "openspec-cockpit/entscheidungen.js", "modell.js": "openspec-cockpit/modell.js",
                         "backlog.js": "openspec-cockpit/backlog.js", "balken.js": "openspec-cockpit/balken.js",  # modell.js nutzt beide (#1282)
                         "projekte.js": "openspec-projekte/modell.js"}.items():
        shutil.copy(CORE / quelle, tmp_path / name)

    def lauf(ausdruck, **daten):
        (tmp_path / "lauf.mjs").write_text(
            "import fs from 'node:fs'; import * as e from './entscheidungen.js'; import * as m from './modell.js';\n"
            f"const d = JSON.parse(fs.readFileSync(0, 'utf8')), jetzt = {JETZT};\n"
            f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", encoding="utf-8")
        r = subprocess.run([NODE, str(tmp_path / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True,
                           timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout)
    return lauf


def sitzung(adresse="t1", status="blocked", seit=3, projekt="shop", ticket="120", report=None, turn=4, **labels):
    return {"address": adresse, "pane": "p" + adresse, "status": status, "since": JETZT - seit * MIN, "ticket": ticket,
            "titel": "Gutscheine", "schritt": "", "rechner": "iMac", "projekt": projekt,
            "terminal": {"address": adresse, "turn": turn, "status": status, "report": report,
                         "labels": {"openspec." + k: v for k, v in labels.items()}}}


FRAGE = {"app": "claude-code", "kind": "question", "msg": "answer: Sollen Gutscheine gelten? (Nein / Ja (alles))"}
GELESEN = {"t1": {"turn": 4, "status": "blocked", "msg": FRAGE["msg"], "text": DIALOG}}
STAPEL = "return e.stapel(d.s, d.lesen ?? {}, { jetzt, spaeter: d.spaeter, vorn: d.vorn, weg: new Set(d.weg), lebend: new Set(d.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) });"


@braucht_node
class TestStapel:
    def test_dialog_mit_empfehlung_ohne_alten_verlauf(self, js):
        [x] = js(STAPEL, s=[sitzung(report=FRAGE)], lesen=GELESEN)
        assert (x["art"], x["frage"], x["dauer"], x["steht"]) == ("Rückfrage", "Sollen Gutscheine gelten?", "seit 3 Min.", False)
        assert [(a["n"], a["text"], a["empfohlen"], a["beschreibung"]) for a in x["antworten"]] == [
            (1, "Nein, nur volle Preise", True, "schützt den Gewinn"), (2, "Ja, auf alles", False, "einfacher")]

    def test_alter_bildschirm_und_mehrere_fragen_liefern_keine_antworten(self, js):
        alt = {"t1": dict(GELESEN["t1"], turn=3)}
        viele = {"t1": dict(GELESEN["t1"], text="←  ☐ Farbe  ☐ Form  →\n❯ 1. Rot (Recommended)")}
        assert js(STAPEL, s=[sitzung(report=FRAGE)], lesen=alt)[0]["antworten"] == []
        assert js(STAPEL, s=[sitzung(report=FRAGE)], lesen=viele)[0]["antworten"] == []

    def test_blockiert_ohne_meldung_erscheint_trotzdem(self, js):  # #1227
        assert len(js(STAPEL, s=[sitzung()])) == 1

    def test_freigabe_hat_keine_empfehlung_und_laeuft_nicht_auf_enter(self, js):
        erg = js("const [x] = e.stapel(d.s, {}, { jetzt }); return [x.antworten[0], e.taste('enter', x), e.taste('1', x)];", s=[freigabe_sitzung()])
        assert erg[0]["wort"] == "approved" and erg[0]["empfohlen"] is False
        assert erg[1] is None and erg[2]["wahl"]["antwort"]["wort"] == "approved"

    def test_fusszeile_entscheidet_vor_dem_label(self, js):
        s = freigabe_sitzung()
        fertig = {"t1": {"turn": 4, "status": "idle", "msg": "", "text": "❯ los\n⏺ fertig\n✅ Ausgeliefert"}}
        du = {"t1": {"turn": 4, "status": "idle", "msg": "", "text": "❯ los\n❗ Du: Logo wählen — Welches Logo soll es sein?"}}
        assert js(STAPEL, s=[s], lesen=fertig) == []
        assert js(STAPEL, s=[s], lesen=du)[0]["frage"] == "Welches Logo soll es sein?"

    def test_du_nichts_ist_keine_rueckfrage(self, js):  # #1205
        nichts = {"t1": {"turn": 4, "status": "idle", "msg": "", "text": "❯ los\n❗ Du: nichts, die Sitzung t72 arbeitet selbständig weiter"}}
        assert js(STAPEL, s=[freigabe_sitzung()], lesen=nichts) == []

    def test_reihenfolge_spaeter_vorn_weg_und_steht(self, js):
        s = [sitzung("t1", seit=5), sitzung("t2", seit=130), sitzung("t3", seit=20)]
        ids = {x["sitzung"]["address"]: x["id"] for x in js(STAPEL, s=s)}
        adressen = lambda **k: [x["sitzung"]["address"] for x in js(STAPEL, s=s, **k)]  # noqa: E731
        assert adressen() == ["t2", "t3", "t1"]
        assert adressen(spaeter={ids["t2"]: 1}) == ["t3", "t1", "t2"]
        assert adressen(vorn=ids["t1"], weg=[ids["t2"]]) == ["t1", "t3"]
        assert [x["steht"] for x in js(STAPEL, s=s)] == [True, False, False]

    def test_tasten(self, js):
        erg = js("const [x] = e.stapel(d.s, d.lesen, { jetzt }); return ['enter','2','9','a','o','right','backspace','x'].map(k => e.taste(k, x));",
                 s=[sitzung(report=FRAGE)], lesen=GELESEN)
        assert erg[0]["wahl"]["antwort"]["n"] == 1 and erg[1]["wahl"]["antwort"]["n"] == 2
        assert erg[2:] == [None, None, {"tun": "oeffnen"}, {"tun": "spaeter"}, {"tun": "rueckgaengig"}, None]


def freigabe_sitzung():
    s = sitzung(status="done")
    s["terminal"]["labels"] = {"openspec.turn": "du", "openspec.next": "approved"}
    return s


ZUSTELLEN = """const [x] = e.stapel(d.s, d.lesen ?? {}, { jetzt, lebend: new Set(d.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) }), rufe = []; let i = 0;
const hc = async a => { rufe.push(a.join(" ")); if (a[0] === "get") return { code: 0, stdout: JSON.stringify(d.staende[Math.min(i++, d.staende.length - 1)]) }; return { code: d.code ?? 0, stdout: "" }; };
return [await e.zustellen(x, d.wahl ?? { antwort: x.antworten[0] }, { hc, schlafen: async () => {} }), rufe.filter(r => !r.startsWith("get"))];"""


@braucht_node
class TestZustellen:
    def stand(self, status="blocked", msg=FRAGE["msg"], turn=4):
        return {"state": "live", "turn": turn, "status": {"state": status, "msg": msg}}

    def test_dialog_ziffer_und_enter_nur_wenn_noetig(self, js):
        daten = {"s": [sitzung(report=FRAGE)], "lesen": GELESEN}
        assert js(ZUSTELLEN, staende=[self.stand(), self.stand(turn=5)], **daten) == ["gesendet", ["keys t1 1"]]
        assert js(ZUSTELLEN, staende=[self.stand()], **daten) == ["gesendet", ["keys t1 1", "keys t1 enter"]]

    def test_inzwischen_erledigt_sendet_nichts(self, js):
        assert js(ZUSTELLEN, s=[sitzung(report=FRAGE)], lesen=GELESEN, staende=[self.stand(turn=5)]) == ["erledigt", []]

    def test_freigabe_und_freitext_auch_nach_dem_ansehen(self, js):
        ruhig = self.stand("idle", "")  # aus „done“ wurde beim Ansehen „idle“
        assert js(ZUSTELLEN, s=[freigabe_sitzung()], staende=[ruhig]) == ["gesendet", ["send --json t1 approved"]]
        assert js(ZUSTELLEN, s=[freigabe_sitzung()], staende=[ruhig], wahl={"text": "Lieber blau"}) == ["gesendet", ["send --json t1 Lieber blau"]]

    def test_fehler(self, js):
        assert js(ZUSTELLEN, s=[freigabe_sitzung()], staende=[self.stand("idle", "")], code=1)[0] == "fehler"


def leitstand(status="working", report=None, **fragen):
    s = sitzung("t6", status=status, report=report, rolle="leitstand")
    s["terminal"]["labels"].update({f"openspec.frage.{k[1:]}": v for k, v in fragen.items()})
    return s


SEIT = JETZT // 1000  # Sekunden, wie `date +%s`


@braucht_node
class TestOffeneEntscheidungen:  # #1205: abgelegte Entscheidungen hängen nicht am Zustand der Sitzung
    def fragen(self, **k):
        return leitstand(**{f"_{SEIT - 7200}": "Erst A oder erst B?", f"_{SEIT - 60}": "Logo blau?"}, **k)

    def test_bleiben_einzeln_stehen_auch_wenn_er_arbeitet(self, js):
        for status in ("working", "idle", "done", "blocked"):
            bericht = {"app": "openspec", "msg": "zwei Entscheidungen offen"} if status == "blocked" else None
            erg = js(STAPEL, s=[self.fragen(status=status, report=bericht)])
            assert [(x["frage"], x["dauer"], x["steht"]) for x in erg] == [
                ("Erst A oder erst B?", "seit 2 Std.", True), ("Logo blau?", "seit 1 Min.", False)], status

    def test_neuer_zug_aendert_die_kennung_nicht(self, js):
        nachher = self.fragen()
        nachher["terminal"]["turn"] = 9
        ids = lambda s: [x["id"] for x in js(STAPEL, s=[s])]  # noqa: E731
        vorher = ids(self.fragen(status="idle"))
        assert len(set(vorher)) == 2 and vorher == ids(nachher)

    def test_dialog_erscheint_zusaetzlich_und_geleertes_label_nicht(self, js):
        assert len(js(STAPEL, s=[self.fragen(status="blocked", report=FRAGE)])) == 3
        assert js(STAPEL, s=[leitstand(**{f"_{SEIT}": ""})]) == []

    def stand(self, status="working", app="claude-code", **labels):
        return {"state": "live", "turn": 9, "status": {"state": status, "app": app, "msg": "x"}, "labels": labels}

    def test_antwort_nennt_die_frage_und_raeumt_nur_sie(self, js):
        k = f"openspec.frage.{SEIT - 7200}"
        da = {k: "Erst A oder erst B?"}
        text = "send --json {}t6 Antwort auf deine Frage „Erst A oder erst B?“: Erst B"
        los = lambda g, **d: js(ZUSTELLEN, s=[self.fragen()], staende=[g], wahl={"text": "Erst B"}, **d)  # noqa: E731
        assert los(self.stand(**da)) == ["gesendet", [text.format(""), f"label t6 {k}="]]
        assert los(self.stand("blocked", "openspec", **da)) == ["gesendet", [text.format("--force "), f"label t6 {k}="]]
        # ein Erlaubnis-Dialog wird nie übertippt; ohne Zustellung bleibt die Entscheidung stehen
        assert los(self.stand("blocked", **da), code=1) == ["fehler", [text.format("")]]

    def test_zurueckgenommene_frage_sendet_nichts(self, js):
        assert js(ZUSTELLEN, s=[self.fragen()], staende=[self.stand()], wahl={"text": "Erst B"}) == ["erledigt", []]


def test_rolle_leitstand_legt_entscheidungen_ab():  # #1205
    text = (ROOT / "core/agents/leitstand.md").read_text(encoding="utf-8")
    assert "entscheidung.py ablegen" in text and "❗ Du:" in text  # #1378: kein nacktes Label, kein Frage-Dialog


def github():
    def teil(n, fertig=False):
        return {"number": n, "title": f"Teil {n}", "state": "CLOSED" if fertig else "OPEN"}
    return json.dumps({"data": {
        "epics": {"nodes": [
            {"number": 10, "title": "Epic: Suche", "repository": {"name": "shop"}, "subIssues": {"nodes": [teil(11, True)]}},
            {"number": 20, "title": "Epic: Bezahlen", "repository": {"name": "shop"},
             "subIssues": {"nodes": [teil(115, True), teil(120), teil(118), teil(121)]}}, {}, None]},
        "heute": {"nodes": [{"number": 115, "title": "Kartenzahlung", "closedAt": "2026-12-18T18:55:00Z", "repository": {"name": "shop"}},
                            {"number": 3, "title": "Logo", "closedAt": "2026-12-18T10:00:00Z", "repository": {"name": "Foto_Buch"}}]}}})


@braucht_node
class TestCockpit:
    def bild(self, js, filter=None, gh=True):
        s = [sitzung("t1", seit=3), sitzung("t2", status="working", ticket="118"), sitzung("t3", status="idle", projekt="foto-buch", ticket="")]
        return js("const s = e.stapel(d.s, {}, { jetzt }), b = m.cockpit(d.s, s, d.gh && m.ausGithub(d.gh)); b.liste = m.gefiltert(b.projekte, d.filter).map(p => p.name); return b;",
                  s=s, gh=github() if gh else None, filter=filter)

    def test_platzhalter_wird_nie_gemerkt_und_nie_angezeigt_1244(self, js):
        s = [sitzung("t1", projekt="Ohne Projekt", ticket="")]
        for s0 in s:
            s0["repo"] = "home-assistant-config"
        b = js("return m.cockpit(d.s, [], null, { 'home-assistant-config': 'Ohne Projekt' });", s=s)
        assert b["projekte"][0]["name"] == "home-assistant-config" and b["namen"].get("home-assistant-config") != "Ohne Projekt"

    def test_projekt_mit_epics_und_naechstem(self, js):  # #1282: Epic-Zeilen statt „Vorhaben“
        b = self.bild(js)
        shop, foto = b["projekte"]
        assert (shop["name"], shop["zustandText"], foto["name"], foto["zustand"]) == ("shop", "wartet auf dich", "foto-buch", "fertig")  # Ordnername (#1264)
        v = shop["epics"][0]
        assert (v["titel"], v["fertig"], v["gesamt"], v["naechstes"]["nr"]) == ("Bezahlen", 1, 4, "121")
        assert ([x["ticket"] for x in v["wartet"]], [x["address"] for x in v["laeuft"]]) == (["120"], ["t2"])

    def test_zahlen_rechner_und_filter(self, js):
        b = self.bild(js, filter="laeuft")
        assert [(z["id"], z["n"], z["text"]) for z in b["zahlen"]] == [("wartet", 1, "braucht dich"), ("steht", 0, "davon steht"),
            ("laeuft", 1, "läuft"), ("heute", 2, "heute fertig"), ("offen", 2, "von 5 fertig")]
        assert b["zahlen"][4]["zusatz"] == "in 2 offenen Epics"  # #1282
        assert b["rechner"] == [{"name": "iMac", "n": 1}] and b["liste"] == ["shop"]

    def test_ohne_github_bleibt_die_zahl_offen(self, js):
        assert [z["n"] for z in self.bild(js, gh=False)["zahlen"]][3:] == [None, None]
        assert js("return [m.ausGithub('kaputt'), m.ausGithub('{\"data\":null}')];") == [None, None]

    def test_viele_schritte_ein_durchgehender_balken(self, js):  # #1282: Zahlen für balken(), keine Strecke je Schritt
        gh = json.dumps({"data": {"heute": {"nodes": []}, "epics": {"nodes": [{"number": 1, "title": "Groß", "repository": {"name": "a"},
            "subIssues": {"nodes": [{"number": n, "title": "x", "state": "CLOSED" if n < 30 else "OPEN"} for n in range(2, 42)]}}]}}})
        z = js("return m.cockpit([], [], m.ausGithub(d.gh)).projekte[0].epics[0];", gh=gh)
        assert (z["fertig"], z["inArbeit"], z["gesamt"]) == (28, 0, 40) and "strecke" not in z

    def test_sitzungen_aller_rechner_ohne_teilagenten_und_shells(self, js):
        def agent(a, **k):
            return {"address": a, "pane": "p", "status": "idle", "since": 1, "app": "claude-code", "space_name": "#7 Suche", **k}
        term = [{"address": "srv/t1", "cwd": "/home/erika/shop", "labels": {"openspec.step": "IMPLEMENT"}, "state": "live"},
                {"address": "t2", "cwd": "/Users/erika/Developer/foto/.claude/worktrees/x", "labels": {}, "state": "live"},
                {"address": "t3", "parent": "t2", "cwd": "/", "labels": {}}, {"address": "t4", "cwd": "/", "labels": {}}]
        erg = js("return m.sitzungen(d.a, d.t, [], d.r, '/Users/erika');", t=term, r='{"Server": {"ssh": "srv"}}',
                 a=[agent("srv/t1"), agent("t2", pane_name="Formular"), agent("t3"), agent("t4", app="vim")])
        assert [(s["projekt"], s["rechner"], s["ticket"], s["titel"], s["schritt"]) for s in erg] == [
            ("shop", "rennwienix", "7", "Suche", "Bau"), ("foto", "dieser Mac", "", "Formular", "")]

    def test_hilfen(self, js):
        assert js("return m.letzteAusgabe('⏺ alt\\n\\n⏺ Prüfe Umlaute\\n  und Seiten\\n\\n❯ ');") == "Prüfe Umlaute\nund Seiten"
        assert js("return m.tagesbeginn(Date.parse('2026-12-18T22:00:00Z'));") == "2026-12-17T23:00:00Z"
        t = "[{address:'t1',state:'live'},{address:'t2',state:'live'}]"
        assert js(f"return [m.nachVorn('t1','t2',{t}), m.nachVorn('t9','t2',{t}), m.nachVorn(null,'t2',{t}), m.nachVorn('t1','t1',{t})];") == [True, False, False, False]


STUB = """#!/usr/bin/env python3
import os, sys
open(os.environ["PROTOKOLL"], "a").write(" ".join(sys.argv[1:]) + "\\n")
print('{"layout": "projekte"}' if sys.argv[1] == "status" else "ok")
sys.exit(int(os.environ.get("CHECK", "0")) if sys.argv[1] == "check" else 0)
"""


@pytest.fixture
def heim(tmp_path):
    ordner, binaer = tmp_path / "app", tmp_path / "bin"
    (ordner / "layouts").mkdir(parents=True)
    binaer.mkdir()
    (binaer / "herdr-app").write_text(STUB, encoding="utf-8")
    (binaer / "herdr-app").chmod(0o755)
    (ordner / "layouts/main.json").write_text(json.dumps({"id": "root", "type": "row", "title": "Herdr", "titlebar": "none", "children": [
        {"id": "sidebar", "type": "column", "children": []}, {"id": "work", "type": "column", "children": [{"id": "tabs", "type": "block"}]}]}))
    (ordner / "keys.json").write_text(json.dumps({"global": {"cmd-1": "tab.select:1"}}))

    def lauf(befehl, **umgebung):
        env = dict(os.environ, HERDR_APP_HOME=str(ordner), PROTOKOLL=str(tmp_path / "protokoll"),
                   PATH=f"{binaer}{os.pathsep}{os.environ['PATH']}", **umgebung)
        return subprocess.run([sys.executable, str(SKRIPT), befehl], capture_output=True, text=True, env=env, timeout=60)
    lauf.ordner, lauf.protokoll = ordner, tmp_path / "protokoll"
    return lauf


class TestEinrichten:
    def test_richtet_ein_ohne_umzuschalten_auch_beim_zweiten_mal(self, heim):  # #1238
        for _ in range(2):
            r = heim("einrichten")
            assert r.returncode == 0, r.stderr
        assert "layout.switch" not in heim.protokoll.read_text()
        layout = json.loads((heim.ordner / "layouts/leitstand.json").read_text())
        kopf, stapel, _leiste = layout["children"]
        assert (layout["type"], layout["titlebar"], kopf["content"]["props"]) == ("column", "none", {"teil": "kopf"})
        assert [k["id"] for k in stapel["children"]] == ["buehne", "arbeit"] and stapel["children"][1]["children"][1]["id"] == "work"
        tasten = json.loads((heim.ordner / "keys.json").read_text())
        assert tasten["global"] == {"cmd-1": "tab.select:1"} and tasten["layout:leitstand"]["cmd-2"] == "openspec-cockpit.klassisch"  # ⌘2 seit #1380
        assert {p.name for p in (heim.ordner / "mods/openspec-cockpit").iterdir()} == {
            "entscheidungen.js", "modell.js", "gespraech.js", "issue.js", "backlog.js", "main.js", "mod.json", "projekte.js", "leitstand.js",
            "balken.js", "auslastung.js", "karte.js", "grundlage.js", "leiste.js", "reihenfolge.js", "themen.js", "thema.js", "sitzung.js", "link.js", "bildklick.js", "fuerdich.js", "installation.json"}  # auslastung.js seit #1262, karte/grundlage seit #1297, leiste.js seit #1334, reihenfolge.js seit #1266, themen.js seit #1380, thema.js seit #1394
        assert tasten["layout:leitstand"]["cmd-l"] == "openspec-cockpit.fragen"

    def test_belegung_der_vorversion_wird_ergaenzt_eigene_bleibt(self, heim):  # #1257
        alt = {"cmd-1": "openspec-cockpit.entscheidungen", "cmd-2": "openspec-cockpit.cockpit", "cmd-3": "openspec-cockpit.beide"}
        pfad = heim.ordner / "keys.json"
        pfad.write_text(json.dumps({"global": {}, "layout:leitstand": alt}))
        heim("einrichten")
        assert json.loads(pfad.read_text())["layout:leitstand"]["cmd-l"] == "openspec-cockpit.fragen"
        pfad.write_text(json.dumps({"global": {}, "layout:leitstand": {"cmd-1": "app.help"}}))
        heim("einrichten")
        assert json.loads(pfad.read_text())["layout:leitstand"] == {
            "cmd-1": "app.help", "cmd-ö": "openspec-cockpit.zurueck", "cmd-ä": "openspec-cockpit.vor"}  # freie neue Tasten seit #1707

    def test_fehlgeschlagene_pruefung_aendert_nichts(self, heim):
        assert heim("einrichten", CHECK="1").returncode != 0
        assert not (heim.ordner / "layouts/leitstand.json").exists() and not (heim.ordner / "mods").exists()

    def test_fremdes_layout_bleibt(self, heim):
        (heim.ordner / "layouts/leitstand.json").write_text("{}")
        assert heim("einrichten").returncode != 0
        assert (heim.ordner / "layouts/leitstand.json").read_text() == "{}"

    def test_entfernen_stellt_tasten_zurueck(self, heim):
        heim("einrichten")
        assert heim("entfernen").returncode == 0
        assert json.loads((heim.ordner / "keys.json").read_text()) == {"global": {"cmd-1": "tab.select:1"}}
        assert not (heim.ordner / "layouts/leitstand.json").exists() and not (heim.ordner / "mods/openspec-cockpit").exists()
