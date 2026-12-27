"""PO findet jede Sitzung mit einem Klick (#1652): Verweis, Befehlssuche, Cockpit-Knopf, Übergabe.

Spec: docs/specs/features/po-findet-sitzung-1652.md (AC-1 bis AC-12; AC-13/14 sind Belege in der echten App).

Schnittstellen, die diese Tests festlegen:
- sitzung.js (ohne App-Import): `leseVerweis(url)` -> {repo, ticket} | null;
  `waehleSitzung(terminals, {repo, ticket}, repoVon(vorsatz, cwd))` -> Terminal | null;
  `suchliste(terminals, {repoVon, rechnerJson})` -> Einträge für `palette`.
- link.js: `handleLink(click)` -> "handled" | "pass" (LinkClick der App).
- Die Kopfzeile (main.js, teil "kopf") schreibt `<appHome>/mods/openspec-sitzung/mod.json` mit `writeTextFile`.

JavaScript läuft über node mit nachgebildetem gpui/herdr; `hc`, `herdr-app` und `ssh` sind Attrappen.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_herdr_app_cockpit_1229 import CORE, JETZT, NODE, ROOT, braucht_node, heim  # noqa: E402,F401
from test_herdr_app_uebergabe_1116 import ICH, NEU, App  # noqa: E402
from test_handoff_667 import HOOKS_DIR, _handoff, _kv, _parse  # noqa: E402

COCKPIT = CORE / "openspec-cockpit"
MIN = 60_000


# --- node-Helfer -------------------------------------------------------------

def terminal(adresse="t1", ticket="412", cwd="/home/po/beispiel", where=None, status="working", state="live",
             created=1000, parent=None, **labels):
    """Ein Eintrag aus `terminals()` der App (wie `hc ls --json`, `status` als Wort)."""
    alle = {"openspec." + k: v for k, v in labels.items()}
    if ticket:
        alle["openspec.ticket"] = ticket
    if where:
        alle["where"] = where
    return {"address": adresse, "state": state, "status": status, "cwd": cwd, "created_ms": created, "labels": alle,
            "argv": ["claude"], "turn": 4, **({"where": where} if where else {}), **({"parent": parent} if parent else {})}


def kopiere_mods(ziel):
    for datei in COCKPIT.glob("*.js"):
        shutil.copy(datei, ziel / datei.name)
    shutil.copy(CORE / "openspec-projekte/modell.js", ziel / "projekte.js")
    shutil.copy(CORE / "openspec-leitstand/leitstand.js", ziel / "leitstand.js")


def node(tmp_path, skript, daten):
    (tmp_path / "lauf.mjs").write_text(skript, encoding="utf-8")
    r = subprocess.run([NODE, "lauf.mjs"], cwd=tmp_path, input=json.dumps(daten), capture_output=True, text=True,
                       timeout=30, env=dict(os.environ, TZ="Europe/Berlin"))
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.fixture
def rein(tmp_path):
    """Ausdruck gegen sitzung.js (Modul `s`); `d` sind die Daten, `repoVon` liest d.repos[cwd]."""
    def lauf(ausdruck, **daten):
        assert (COCKPIT / "sitzung.js").exists(), "core/herdr-app/openspec-cockpit/sitzung.js fehlt"
        kopiere_mods(tmp_path)
        return node(tmp_path, "import fs from 'node:fs'; import * as s from './sitzung.js';\n"
                    "const d = JSON.parse(fs.readFileSync(0, 'utf8')), repoVon = (_v, cwd) => d.repos?.[cwd] ?? null;\n"
                    f"const erg = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(erg ?? null));\n", daten)
    return lauf


def herdr_stub(quelle, eigene):
    """Alle von `quelle` aus "herdr" importierten Namen; nicht nachgebildete liefern undefined."""
    namen = set()
    for block in re.findall(r"import\s*\{([^}]*)\}\s*from\s*\"herdr\"", quelle, re.S):
        namen |= {n.split(" as ")[0].strip() for n in block.split(",") if n.strip()}
    definiert = set(re.findall(r"export const (\w+)", eigene))
    definiert |= set(re.findall(r",\s*(\w+) = ", eigene))
    return "".join(f"export const {n} = () => undefined;\n" for n in sorted(namen - definiert)) + eigene


APP_STUB = r'''const g = () => globalThis.__d, log = () => globalThis.__log;
export const terminals = () => g().t;
export const agents = () => g().agenten ?? [];
export const panes = () => g().panes ?? [];
export const machines = () => g().rechner ?? [];
export const run = (name, args) => { log().run.push([name, args ?? {}]); return null; };
export const notify = n => { log().notify.push(n); return "n1"; };
export const exec = async (befehl, args) => { log().exec.push([befehl, ...(args ?? [])]);
  const name = befehl === "hostname" ? g().hostname : null; return { code: name ? 0 : 1, stdout: name ? name + "\n" : "", stderr: "" }; };
export const hc = async args => { log().hc.push(args); return { code: 1, stdout: "", stderr: "" }; };
export const readTextFile = async (pfad, o) => {
  if (pfad in log().dateien) return log().dateien[pfad];
  return g().dateien?.[`${o?.on ?? ""}:${pfad}`] ?? null;
};
export const writeTextFile = async (pfad, text, erwartet) => {
  if ((log().dateien[pfad] ?? null) !== (erwartet ?? null)) throw new Error("stale " + pfad);
  log().dateien[pfad] = text; log().geschrieben.push([pfad, text]); return null;
};
export const home = () => "/home/po";
export const appHome = () => "/app";
export const settings = () => ({});
export const shared = () => ({ ansicht: "cockpit", ...(g().shared ?? {}), ...Object.assign({}, ...log().geteilt) });
export const setShared = (_k, v) => { log().geteilt.push(v); return null; };
export const checking = () => Boolean(g().checking);
export const focused = () => null;
'''

LOG = ("const d = globalThis.__d = JSON.parse(fs.readFileSync(0, 'utf8'));\n"
       "const log = globalThis.__log = { run: [], notify: [], exec: [], hc: [], geteilt: [], geschrieben: [], dateien: {} };\n")


@pytest.fixture
def klick(tmp_path):
    """`handleLink` aus link.js mit einem Klick auf `url`; Rückgabe (Ergebnis, Protokoll)."""
    def lauf(url, t, agenten=None, panes=None, dateien=None):
        assert (COCKPIT / "link.js").exists(), "core/herdr-app/openspec-cockpit/link.js fehlt"
        kopiere_mods(tmp_path)
        quelle = (tmp_path / "link.js").read_text(encoding="utf-8")
        (tmp_path / "link.js").write_text(quelle.replace('"herdr"', '"./herdr.mjs"'), encoding="utf-8")
        (tmp_path / "herdr.mjs").write_text(herdr_stub(quelle, APP_STUB), encoding="utf-8")
        click = {"link": {"kind": "url", "raw": url, "url": url},
                 "source": {"terminal": "t99", "machine": None, "cwd": "/home/po", "pane": "p99", "tab": "tb1", "space": "sp1"}}
        erg = node(tmp_path, "import fs from 'node:fs';\n" + LOG +
                   "const { handleLink } = await import('./link.js');\n"
                   "const ergebnis = await handleLink(d.click);\n"
                   "console.log(JSON.stringify({ ergebnis, log }));\n",
                   {"click": click, "t": t, "agenten": agenten or [], "panes": panes or [], "dateien": dateien or {}})
        return erg["ergebnis"], erg["log"]
    return lauf


# --- AC-1 bis AC-4: Verweis --------------------------------------------------

def fenster(adresse, pane):
    return {"address": adresse, "pane": pane, "app": "claude-code", "status": "working"}, {"pane": pane, "terminal": adresse}


@braucht_node
def test_ac1_verweis_oeffnet_passende_sitzung(klick, rein):
    muster = json.loads((COCKPIT / "mod.json").read_text(encoding="utf-8")).get("link_handlers")
    assert muster and [m["kind"] for m in muster] == ["url"], muster
    trifft = lambda u: bool(re.search(muster[0]["pattern"], u))  # noqa: E731
    assert trifft("http://sitzung/beispiel/412") and trifft("http://sitzung/agent-os.x_y/7/")
    for fremd in ("https://github.com/henemm/beispiel/issues/412", "http://sitzung/beispiel", "http://sitzung/beispiel/abc",
                  "http://sitzung/beispiel/412/mehr", "http://sitzung.example.org/beispiel/412"):
        assert not trifft(fremd), fremd
    assert rein("return [s.leseVerweis('http://sitzung/beispiel/412/'), s.leseVerweis('https://github.com/a/b')];") == [
        {"repo": "beispiel", "ticket": "412"}, None]

    t = [terminal("t1", cwd="/home/po/anderes", created=9000),  # anderes Repo
         terminal("t2", ticket="4120", created=9000),
         terminal("t3", cwd="/home/po/klon-7", created=8000),  # Ordner passt nicht, GitHub-Ziel schon
         terminal("t4", cwd="/home/po/beispiel-fork/beispiel", created=9500)]  # Ordner passt, GitHub-Ziel nicht
    config = lambda repo: f'[remote "origin"]\n\turl = git@github.com:henemm/{repo}.git\n'  # noqa: E731
    dateien = {":/home/po/klon-7/.git/config": config("Beispiel"),
               ":/home/po/beispiel-fork/beispiel/.git/config": config("anderes")}
    paare = [fenster(a, "p" + a[1:]) for a in ("t1", "t2", "t3", "t4")]
    ergebnis, log = klick("http://sitzung/beispiel/412", t, [a for a, _ in paare], [p for _, p in paare], dateien)
    assert ergebnis == "handled"
    assert ["pane.focus", {"pane": "p3"}] in log["run"], log["run"]
    assert ["layout.select", {"stack": "leitstand", "child": "arbeit"}] in log["run"], log["run"]
    assert [g.get("ansicht") for g in log["geteilt"]][-1] == "klassisch", log["geteilt"]
    assert [r for r in log["run"] if r[0] in ("pane.focus", "terminal.peek")] == [["pane.focus", {"pane": "p3"}]]
    assert log["notify"] == []

    # ohne Label zählt „#N“ am Anfang von `where`; ohne GitHub-Ziel zählt ein Ordner im cwd, auch beim Arbeitsbaum
    ohne = terminal("t5", ticket="", where="#412 Gutscheine / 1", cwd="/home/po/Beispiel/.claude/worktrees/x")
    a, p = fenster("t5", "p5")
    _, log = klick("http://sitzung/beispiel/412", [ohne], [a], [p])
    assert ["pane.focus", {"pane": "p5"}] in log["run"], log["run"]


@braucht_node
def test_ac2_wahl_bei_mehreren(rein):
    wahl = "return s.waehleSitzung(d.t, { repo: 'beispiel', ticket: '412' }, repoVon)?.address ?? null;"
    tot = [terminal("t1", state="finished", status="blocked", created=9000),
           terminal("t2", status="blocked", created=9000, nachfolge="t3"),
           terminal("t6", status="blocked", created=9000, parent="t3")]
    alt, jung = terminal("t3", created=100), terminal("t4", created=200)
    assert rein(wahl, t=tot) is None
    assert rein(wahl, t=[*tot, jung, alt]) == "t4"
    assert rein(wahl, t=[*tot, alt, jung]) == "t4"
    for wartet in (terminal("t5", status="blocked", created=50), terminal("t5", status="done", created=50, turn="du")):
        assert rein(wahl, t=[*tot, jung, wartet, alt]) == "t5", wartet


@braucht_node
@pytest.mark.parametrize("adresse", ["t12", "imac/t12"])
def test_ac3_fensterlose_sitzung_wird_sichtbar(klick, adresse):
    ergebnis, log = klick("http://sitzung/beispiel/412", [terminal(adresse)])
    assert ergebnis == "handled"
    assert [r for r in log["run"] if r[0] in ("pane.focus", "terminal.peek")] == [["terminal.peek", {"terminal": adresse}]]
    assert log["notify"] == []


@braucht_node
def test_ac4_ohne_treffer_meldung_kein_browser(klick):
    ergebnis, log = klick("http://sitzung/beispiel/412", [terminal("t1", ticket="4120"), terminal("t2", state="finished")])
    assert ergebnis == "handled"  # „pass“ öffnete den Browser
    assert len(log["notify"]) == 1, log["notify"]
    meldung = f"{log['notify'][0].get('title', '')} {log['notify'][0].get('body', '')}"
    assert "412" in meldung and "beispiel" in meldung, meldung
    assert [r for r in log["run"] if r[0] in ("pane.focus", "terminal.peek")] == []
    assert not [e for e in log["exec"] if e[0] in ("open", "xdg-open")], log["exec"]


# --- Shell ohne Claude im Bereich der Sitzung (Gegenprüfung F001) -------------

def shell(adresse, **mehr):
    """Zweiter Reiter im selben Bereich: erbt `where`, hat kein eigenes Ticket."""
    return dict(terminal(adresse, ticket="", where="#412 Gutscheine / 2", created=9999, **mehr), argv=["/bin/zsh", "-li"])


@braucht_node
def test_f001_shell_im_selben_bereich_zaehlt_nicht(klick, rein):
    claude = terminal("t1", where="#412 Gutscheine / 1", created=100)
    wahl = "return s.waehleSitzung(d.t, { repo: 'beispiel', ticket: '412' }, repoVon, d.agenten)?.address ?? null;"
    liste = "return s.suchliste(d.t, { repoVon, agenten: d.agenten }).map(e => e.args.terminal);"
    assert rein(wahl, t=[claude, shell("t2")], agenten=[]) == "t1"
    assert rein(liste, t=[claude, shell("t2")], agenten=[]) == ["t1"]
    assert rein(wahl, t=[shell("t2")], agenten=[]) is None
    assert rein(liste, t=[shell("t2")], agenten=[]) == []
    # frische Nachfolgerin: Label schon da, Claude noch nicht erkannt
    frisch = dict(terminal("t3"), argv=["/bin/zsh"])
    assert rein(wahl, t=[frisch], agenten=[]) == "t3" and rein(liste, t=[frisch], agenten=[]) == ["t3"]
    # von Hand in einer Shell gestartetes Claude: nur `agents()` erkennt es
    assert rein(wahl, t=[shell("t2")], agenten=[{"address": "t2", "app": "claude-code"}]) == "t2"

    a, p = fenster("t1", "p1")
    _, log = klick("http://sitzung/beispiel/412", [claude, shell("t2")], [a], [p, {"pane": "p2", "terminal": "t2"}])
    assert [r for r in log["run"] if r[0] in ("pane.focus", "terminal.peek")] == [["pane.focus", {"pane": "p1"}]]
    _, log = klick("http://sitzung/beispiel/412", [shell("t2")])
    assert len(log["notify"]) == 1 and not [r for r in log["run"] if r[0] == "terminal.peek"], log


# --- AC-5: einrichten und entfernen ------------------------------------------

def test_ac5_einrichten_und_entfernen(heim):  # noqa: F811
    layouts = heim.ordner / "layouts"
    main = json.loads((layouts / "main.json").read_text())
    main["link_handlers"] = ["fremd"]
    (layouts / "main.json").write_text(json.dumps(main))
    (layouts / "eigen.json").write_text(json.dumps({"id": "root", "type": "row", "children": []}))
    (heim.ordner / "mods/fremd").mkdir(parents=True)
    (heim.ordner / "mods/fremd/mod.json").write_text("{}")
    lies = lambda name: json.loads((layouts / f"{name}.json").read_text())  # noqa: E731
    vorher = {name: lies(name) for name in ("main", "eigen")}

    for _ in range(2):
        r = heim("einrichten")
        assert r.returncode == 0, r.stderr
    mods = heim.ordner / "mods"
    for name in ("sitzung.js", "link.js", "mod.json", "main.js"):
        assert (mods / "openspec-cockpit" / name).exists(), name
        assert (mods / "openspec-cockpit" / name).read_bytes() == (COCKPIT / name).read_bytes(), name
    assert lies("main")["link_handlers"] == ["fremd", "openspec-cockpit"]
    assert lies("eigen")["link_handlers"] == ["openspec-cockpit"]
    assert lies("leitstand")["link_handlers"].count("openspec-cockpit") == 1
    assert json.loads((mods / "openspec-sitzung/mod.json").read_text())["place"] == "none"

    r = heim("entfernen")
    assert r.returncode == 0, r.stderr
    assert {name: lies(name) for name in vorher} == vorher
    assert not (mods / "openspec-sitzung").exists() and not (mods / "openspec-cockpit").exists()
    assert (mods / "fremd/mod.json").exists()


# --- AC-6 und AC-7: Cockpit (main.js wirklich ausgeführt) --------------------

COCKPIT_HARNESS = r'''
const baum = () => { const n = { kids: [] };
  const p = new Proxy(n, { get(t, k) { if (k === "__n") return t; if (typeof k === "symbol" || k === "then") return undefined;
    return (...a) => { if (k === "child") t.kids.push(a[0]); else if (k === "children") t.kids.push(...a[0]);
      else if (k === "when") { if (a[0]) a[1](p); } else if (k === "hover") a[0](baum());
      else if (k === "on_click") t.click = a[0]; else if (k === "id") t.id = a[0]; else if (k === "on_link_click") t.link = a[0];
      return p; }; } });
  return p; };
const T = new Proxy({}, { get: (_, k) => (typeof k === "string" ? "#123456" : undefined) });
globalThis.__baum = baum; globalThis.__T = T;
Date.now = () => d.jetzt;
for (const [f, t] of Object.entries({ "gpui-kit.mjs": `export class View {}
export const div = () => globalThis.__baum(), svg = () => globalThis.__baum(), image = () => globalThis.__baum();`,
  "gpui-base.mjs": `export const h_flex = () => globalThis.__baum(), v_flex = () => globalThis.__baum();
export const InputState = { new: () => ({ on() {}, value: () => "", focus() {}, blur() {}, set_value() {} }) }, Input = { new: () => globalThis.__baum() }, TextView = { markdown: (id, md) => { const p = globalThis.__baum(); Object.assign(p.__n, { md, mdId: id }); return p; } };` })) fs.writeFileSync(f, t);
for (const f of ["main.js", "leiste.js", "link.js"]) if (fs.existsSync(f)) fs.writeFileSync(f.replace(".js", "2.mjs"), fs.readFileSync(f, "utf8")
  .replace('"gpui-kit"', '"./gpui-kit.mjs"').replace('"gpui-base"', '"./gpui-base.mjs"').replace('"herdr"', '"./herdr.mjs"').replace('"./leiste.js"', '"./leiste2.mjs"')
  .replace('"./link.js"', '"./link2.mjs"'));
const { default: C } = await import("./main2.mjs");
const takte = [], still = () => new Promise(r => setTimeout(r, 20));
const cx = { notify() {}, stop_propagation() {}, focus_handle: () => ({ focus() {} }), open_url() {},
  timer: { every: (_ms, f) => takte.push(f) }, spawn: f => { Promise.resolve(f(cx)).catch(e => console.error(String(e))); } };
const k = Object.create(C.prototype);
k.init({}, cx);
'''

COCKPIT_APP = APP_STUB + r'''export const theme = () => globalThis.__T, props = () => ({ teil: globalThis.__d.teil });
export const window = () => ({ visible: true }), nextCommand = () => new Promise(() => {});
'''


def cockpit(tmp_path, schritte, **daten):
    kopiere_mods(tmp_path)
    quelle = (tmp_path / "main.js").read_text(encoding="utf-8")
    (tmp_path / "herdr.mjs").write_text(herdr_stub(quelle, COCKPIT_APP), encoding="utf-8")
    return node(tmp_path, "import fs from 'node:fs';\n" + LOG + COCKPIT_HARNESS + schritte, {"jetzt": JETZT, **daten})


SUCHLISTE = [terminal("t1", where="#412 Gutscheine / 1", status="blocked", created=100),
             terminal("t2", where="#412 Gutscheine / 2", created=900),  # gleiches Ticket: ein Eintrag, die Wartende
             terminal("imac/t3", ticket="7", where="#7 Suche / 1", cwd="/Users/po/foto"),
             terminal("t4", ticket="8", where="#8 Karte / 1", status="idle"),
             terminal("t5", ticket="9", where="#9 Alt / 1", state="finished")]
ERWARTET = {"t1": ("412", "Gutscheine", "dieser mac", "wartet auf dich"),
            "imac/t3": ("7", "Suche", "imac", "arbeitet"),
            "t4": ("8", "Karte", "dieser mac", "fertig")}


def pruefe_eintraege(eintraege):
    nach = {e["args"]["terminal"]: e for e in eintraege}
    assert set(nach) == set(ERWARTET) and len(eintraege) == len(ERWARTET), eintraege
    for adresse, (nr, titel, rechner, zustand) in ERWARTET.items():
        e = nach[adresse]
        assert e["command"] == "terminal.peek" and e["args"] == {"terminal": adresse}, e
        teile = e["title"].split(" · ")
        assert teile[:2] == [f"Sitzung #{nr}", titel] and teile[2].lower() == rechner and teile[3:] == [zustand], e["title"]
        assert nr in e["words"] and e["group"], e


@braucht_node
def test_ac6_suchliste(tmp_path, rein):
    pruefe_eintraege(rein("return s.suchliste(d.t, { repoVon, rechnerJson: null });", t=SUCHLISTE))

    runde = r'''
const takt = async () => { for (const f of takte) { f(cx); } k.render(); await still(); await still(); };
const stand = [];
for (let i = 0; i < 3; i++) await takt();
stand.push(log.geschrieben.length);
for (let i = 0; i < 3; i++) await takt();
stand.push(log.geschrieben.length);
d.t = d.t.map(x => x.address === "t4" ? { ...x, status: "working" } : x);
for (let i = 0; i < 3; i++) await takt();
stand.push(log.geschrieben.length);
console.log(JSON.stringify({ stand, geschrieben: log.geschrieben }));
process.exit(0);
'''
    erg = cockpit(tmp_path, runde, teil="kopf", t=SUCHLISTE)
    pfad = "/app/mods/openspec-sitzung/mod.json"
    assert {p for p, _ in erg["geschrieben"]} == {pfad}, erg["geschrieben"]
    erst, unveraendert, geaendert = erg["stand"]
    assert erst >= 1 and unveraendert == erst and geaendert == erst + 1, erg["stand"]
    mod = json.loads(erg["geschrieben"][erst - 1][1])
    assert mod["place"] == "none"
    pruefe_eintraege(mod["palette"])
    neu = json.loads(erg["geschrieben"][-1][1])["palette"]
    assert [e["title"].split(" · ")[-1] for e in neu if e["args"]["terminal"] == "t4"] == ["arbeitet"], neu

    assert cockpit(tmp_path, runde, teil="kopf", t=SUCHLISTE, checking=True)["geschrieben"] == []


ZEICHNEN = r'''
k.breite = 1400;
k.themen = { zeit: {}, roh: d.roh ?? {} };
const texte = n => n.kids.flatMap(c => c && c.__n ? texte(c.__n) : typeof c === "string" ? [c] : []);
const knoepfe = (n, raus = [], in_ = []) => {
  const pfad = n.id ? [...in_, n.id] : in_;
  if (n.click && texte(n).join("") === "Sitzung öffnen ›") raus.push({ n, pfad });
  for (const c of n.kids) if (c && c.__n) knoepfe(c.__n, raus, pfad);
  return raus;
};
await still();
const wurzel = k.render().__n, gefunden = knoepfe(wurzel), ergebnis = [];
for (const { n, pfad } of gefunden) {
  log.run.length = 0;
  n.click({ }, cx);
  ergebnis.push({ pfad, run: log.run.filter(r => r[0] === "pane.focus" || r[0] === "terminal.peek") });
}
console.log(JSON.stringify({ knoepfe: ergebnis, alles: texte(wurzel) }));
process.exit(0);
'''



# --- Nachtrag: Verweis im Cockpit-Text (Leitstand-Antwort, Themenkarten, Issue-Stand) --------------

@braucht_node
def test_f003_verweis_im_text_wird_link(rein):
    """Der Leitstand schreibt den Verweis nackt oder in Backticks; beides wird zum anklickbaren Link."""
    url = "http://sitzung/beispiel/412"
    faelle = {f"Sitzung: `{url}`.": f"Sitzung: [{url}]({url}).",
              f"Sitzung: {url}, bitte": f"Sitzung: [{url}]({url}), bitte",
              f"[#412]({url}) bleibt": f"[#412]({url}) bleibt",
              f"<{url}> bleibt": f"<{url}> bleibt",
              "https://github.com/x/y bleibt": "https://github.com/x/y bleibt",
              f"zwei: {url} und `http://sitzung/foto/7/`": f"zwei: [{url}]({url}) und [http://sitzung/foto/7/](http://sitzung/foto/7/)"}
    erg = rein("return d.f.map(x => s.verlinkeVerweise(x));", f=list(faelle))
    assert erg == list(faelle.values()), erg
    assert rein("return [s.verlinkeVerweise(null), s.verlinkeVerweise('')];") == ["", ""]


KLICKEN = r"""
const alle = [];
const sammle = n => { if (n.md !== undefined) alle.push(n); for (const c of n.kids) if (c && c.__n) sammle(c.__n); };
k.gelesen = { um: 5, gelesen: true, antwort: "Sitzung: `http://sitzung/beispiel/412`" };
sammle(k.mdText(__T, "x", "Stand: http://sitzung/beispiel/412").__n);
sammle(k.gespraech(__T, { um: 5, adresse: "t90", projekt: "beispiel", text: "Wo?" }, []).__n);
const ergebnis = [];
for (const n of alle) {
  const ein = { md: n.md, link: typeof n.link === "function" };
  for (const url of ["http://sitzung/beispiel/412", "https://github.com/x/y"]) {
    log.run.length = 0; const offen = [];
    if (ein.link) n.link(url, { ...cx, open_url: u => offen.push(u) });
    await still();
    ein[url] = { run: log.run.filter(r => r[0] === "pane.focus" || r[0] === "terminal.peek"), offen };
  }
  ergebnis.push(ein);
}
console.log(JSON.stringify(ergebnis));
process.exit(0);
"""


@braucht_node
def test_f003_klick_im_cockpit_text_zeigt_sitzung(tmp_path):
    """Cmd-Klick auf den Verweis in einer Leitstand-Antwort zeigt die Sitzung, andere Links gehen in den Browser."""
    url = "http://sitzung/beispiel/412"
    t = [terminal("t7", cwd="/home/po/beispiel")]
    agenten = [{"address": "t7", "pane": "p7", "app": "claude-code", "status": "working"}]
    erg = cockpit(tmp_path, KLICKEN, teil="buehne", t=t, agenten=agenten, panes=[{"pane": "p7", "terminal": "t7"}])
    assert len(erg) == 2, erg
    assert [e["md"] for e in erg] == [f"Stand: [{url}]({url})", f"Sitzung: [{url}]({url})"], erg
    for e in erg:
        assert e["link"], e
        assert e[url] == {"run": [["pane.focus", {"pane": "p7"}]], "offen": []}, e
        assert e["https://github.com/x/y"] == {"run": [], "offen": ["https://github.com/x/y"]}, e

def thema(schluessel, adresse=None, entschieden=False, turn=4):
    d = {"thema": f"Thema {schluessel}", "ticket": "beispiel#412", "leitstand": "t90", "grundlage": "g" + schluessel,
         "zustand": "offen", "abgelegt": JETZT / 1000 - 600, "verlauf": [{"von": "Leitstand", "text": "Was nun?"}],
         "moeglichkeiten": [{"id": "a", "titel": "So"}]}
    if adresse:
        d.update(fuer=adresse, wartestelle={"adresse": adresse, "turn": turn})
    if entschieden:
        d.update(zustand="entschieden", entschieden_von="Leitstand", satz="Ich habe So gewählt.", wahl="a",
                 entschieden=datetime.fromtimestamp((JETZT - 60 * MIN) / 1000).strftime("%Y-%m-%d %H:%M"))
    live = None if entschieden else ({"state": "live", "turn": turn, "status": "done"} if adresse
                                     else {"state": "live", "rolle": "leitstand"})
    return {"schluessel": schluessel, "text": json.dumps(d), "live": live}


@braucht_node
def test_ac7_karten_springen_in_die_sitzung(tmp_path):
    def zeichne(t, mit_fenster=(), **mehr):
        paare = {a: fenster(a, "p" + a.rsplit("t", 1)[1]) for a in mit_fenster}
        agenten = [paare[x["address"]][0] if x["address"] in paare  # `agents()` kennt auch fensterlose Sitzungen
                   else {"address": x["address"], "pane": None, "app": "claude-code", "status": x["status"]} for x in t]
        return cockpit(tmp_path, ZEICHNEN, teil="buehne", t=t, agenten=agenten, panes=[p for _, p in paare.values()], **mehr)

    # Karte unter „Braucht dich“: mit Fenster pane.focus, ohne Fenster terminal.peek
    wartet = terminal("t7", status="blocked")
    erg = zeichne([wartet], mit_fenster=["t7"])
    assert [k["run"] for k in erg["knoepfe"]] == [[["pane.focus", {"pane": "p7"}]]], erg
    erg = zeichne([dict(wartet, address="imac/t7")])
    assert [k["run"] for k in erg["knoepfe"]] == [[["terminal.peek", {"terminal": "imac/t7"}]]], erg

    # „Mit dir zu klären“ und „Für dich entschieden“: nur mit bekannter und lebender Wartestelle
    ruht = terminal("imac/t8", status="done")
    roh = {"": [thema("offen", "imac/t8"), thema("ohne"), thema("tot", "t66"),
                thema("fertig", "imac/t8", entschieden=True), thema("fertigtot", "t66", entschieden=True),
                thema("fertigohne", entschieden=True)]}
    erg = zeichne([ruht], roh=roh)
    assert "Mit dir zu klären" in erg["alles"] or "MIT DIR ZU KLÄREN" in erg["alles"], erg["alles"]
    zeilen = sorted(next(p for p in k["pfad"] if p in ("lw-th-offen", "lw-th-ohne", "lw-th-tot", "lw-te-fertig",
                                                       "lw-te-fertigtot", "lw-te-fertigohne")) for k in erg["knoepfe"])
    assert zeilen == ["lw-te-fertig", "lw-th-offen"], erg["knoepfe"]
    assert all(k["run"] == [["terminal.peek", {"terminal": "imac/t8"}]] for k in erg["knoepfe"]), erg["knoepfe"]

    # Kopf der Themenansicht
    for schluessel, anzahl in (("offen", 1), ("ohne", 0), ("tot", 0)):
        erg = zeichne([ruht], roh=roh, shared={"thema": {"schluessel": schluessel, "rechner": ""}})
        assert f"Thema {schluessel}" in erg["alles"], erg["alles"]
        assert [k["run"] for k in erg["knoepfe"]] == [[["terminal.peek", {"terminal": "imac/t8"}]]] * anzahl, schluessel


@braucht_node
def test_f002_wartestelle_mit_eigenem_rechnernamen(tmp_path):
    """`<eigener Rechner>/t8` meint die hier als `t8` geführte Sitzung; ein fremder Name trifft sie nie."""
    def knoepfe(adresse, hostname="MacBook-Pro", rechner=()):
        erg = cockpit(tmp_path, ZEICHNEN, teil="buehne", t=[terminal("t8", status="done")],
                      agenten=[{"address": "t8", "pane": None, "app": "claude-code", "status": "done"}],
                      roh={"": [thema("offen", adresse)]}, hostname=hostname, rechner=[{"name": n} for n in rechner])
        return [k["run"] for k in erg["knoepfe"]]

    peek = [[["terminal.peek", {"terminal": "t8"}]]]
    assert knoepfe("macbook-pro/t8") == peek
    assert knoepfe("t8") == peek
    assert knoepfe("imac/t8") == []
    assert knoepfe("macbook-pro/t8", hostname=None) == []  # Name unbekannt: nicht raten
    assert knoepfe("macbook-pro/t8", rechner=("macbook-pro",)) == []  # so heißt ein anderer Rechner der App


# --- AC-8 bis AC-10: Übergabe -------------------------------------------------

def aufrufe_label(calls, ident):
    """(Stelle, Labels) je `hc label <ident> k=v …`."""
    return [(i, c[3:]) for i, c in enumerate(calls) if c[:3] == ["hc", "label", ident]]


def sofort_beschriftet(calls, ident, wert):
    """`wert` steht am neuen Terminal, bevor auf Claude gewartet wird (erstes `hc get <ident>`), oder schon im `hc run`."""
    if any(c[:2] == ["hc", "run"] and wert in c for c in calls):
        return True
    warten = next((i for i, c in enumerate(calls) if c[:3] == ["hc", "get", ident]), len(calls))
    return any(i < warten and wert in labels for i, labels in aufrufe_label(calls, ident))


def uebergabe(root, *args, phase="phase5_tdd_red", **umwelt):
    app = App(root, auftrag=False, phase=phase) if args == ("--same",) else App(root, phase=phase)
    if args == ("--same",):
        app.feld(red_test_done=True)
    res = _handoff(app.proj, *args, "--start", env=app.umwelt(**umwelt))
    lines, _ = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    return app


def test_ac8_uebergabe_vererbt_ticket_und_namen(tmp_path, monkeypatch):
    # handoff --same
    app = uebergabe(tmp_path / "same", "--same")
    assert sofort_beschriftet(app.calls(), NEU, "openspec.ticket=547"), app.calls()
    assert json.loads(app.calls("herdr-app")[0][3])["name"].startswith("#547")
    assert any(f"openspec.nachfolge={NEU}" in labels for _, labels in aufrufe_label(app.calls(), ICH)), app.calls()

    # nächstes Ticket
    app = uebergabe(tmp_path / "next", phase="phase8_complete")
    assert sofort_beschriftet(app.calls(), NEU, "openspec.ticket=548"), app.calls()
    assert json.loads(app.calls("herdr-app")[0][3])["name"].startswith("#548")
    assert not any("openspec.nachfolge" in x for c in app.calls() for x in c[1:3] + c[3:4]), app.calls()

    # Rückfall `hc run`: auch `where`
    app = uebergabe(tmp_path / "run", "--same", STUB_APP="fehler")
    assert sofort_beschriftet(app.calls(), NEU, "openspec.ticket=547"), app.calls()
    werte = [x for c in app.calls("hc") for x in c if x.startswith("where=")]
    assert werte and re.match(r"where=#547\b.* / 1$", werte[0]), app.calls()

    # ein Label-Fehler verhindert den Start nie
    app = App(tmp_path / "kaputt", auftrag=False)
    app.feld(red_test_done=True)
    hc = tmp_path / "kaputt/appbin/hc"
    hc.write_text(hc.read_text().replace('if args[0] == "run":', 'if args[0] == "label":\n    sys.exit(1)\nif args[0] == "run":'))
    res = _handoff(app.proj, "--same", "--start", env=app.umwelt())
    assert "STARTED=yes" in res.stdout, (res.stdout, res.stderr)

    # Start per ssh auf dem MacBook
    monkeypatch.syspath_prepend(str(HOOKS_DIR))
    import herdr_app
    import herdr_bridge
    import workflow
    echt, fern = subprocess.run, []

    def ssh(cmd, *a, **k):
        if not (isinstance(cmd, list) and cmd and cmd[0] == "ssh"):
            return echt(cmd, *a, **k)
        fern.append(cmd[-1])
        aus = {"terminals": [{"address": "t12"}]} if " ls " in cmd[-1] else {"terminal": "t12"}
        return subprocess.CompletedProcess(cmd, 0, json.dumps(aus), "")

    monkeypatch.setattr(herdr_app.subprocess, "run", ssh)
    monkeypatch.setattr(herdr_bridge, "_plugin_key", lambda: None)
    monkeypatch.setattr(workflow, "_handoff_own_issue", lambda: None)
    monkeypatch.setattr(workflow, "_handoff_own_pane", lambda: None)
    monkeypatch.setattr(workflow, "handoff_prompt", lambda *a, **k: "Auftrag")
    monkeypatch.setattr(workflow, "_handoff_label", lambda n: f"#{n} Suche")
    ok, grund = workflow._handoff_start_mac(tmp_path, 251, {}, {"quelle": "server"}, "/Users/po/beispiel")
    assert ok, grund
    assert '"#251 Suche"' in fern[0], fern
    gesetzt = [i for i, c in enumerate(fern) if "hc label t12 " in c and "openspec.ticket=251" in c]
    warten = next((i for i, c in enumerate(fern) if " ls " in c), len(fern))
    assert gesetzt and gesetzt[0] < warten, fern


def test_ac8_zweiter_start_ueberspringt_das_eigene_ticket_nicht(tmp_path):
    """Das sofort gesetzte Ticket der Nachfolgerin schiebt `handoff --start` nicht zum naechsten Issue."""
    app = uebergabe(tmp_path, phase="phase8_complete")
    welt = json.loads((tmp_path / "welt.json").read_text())
    welt[NEU]["labels"] = {"openspec.ticket": "548"}
    (tmp_path / "welt.json").write_text(json.dumps(welt))
    res = _handoff(app.proj, "--start", env=app.umwelt())
    lines, _ = _parse(res.stdout)
    assert (_kv(lines, "NEXT"), _kv(lines, "STARTED")) == ("548", "already"), res.stdout
    assert len(app.starts()) == 1, app.calls()


def test_ac9_sessionstart_behaelt_ticket(tmp_path):
    app = App(tmp_path, auftrag=False)
    hooks = app.proj / ".claude/hooks"

    def melde(code):
        (tmp_path / "calls.log").unlink(missing_ok=True)
        r = subprocess.run([sys.executable, "-c", f"import herdr_bridge; herdr_bridge.{code}"], cwd=str(app.proj),
                           env=dict(app.umwelt(), PYTHONPATH=str(hooks)), capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr
        return [x for _, labels in aufrufe_label(app.calls(), ICH) for x in labels]

    assert "openspec.ticket=547" in melde("report_active()")  # mit Workflow: gemeldet
    (app.proj / ".claude/active_workflow").unlink()
    assert "openspec.ticket=" not in melde("report_active()")  # Nachfolgerin noch ohne Workflow
    assert "openspec.ticket=" in melde("clear()")  # Abbruch
    assert "openspec.ticket=" in melde(  # Abschluss
        "report_workflow({'name': 'feat-547-x', 'current_phase': 'phase8_complete'})")


def test_ac10_automatischer_bereichsname(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(HOOKS_DIR))
    import herdr_bridge
    import herdr_env
    import workflow
    haupt = tmp_path / "beispiel"
    haupt.mkdir()
    sauber = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.org", *a],  # noqa: E731
                                    cwd=haupt, check=True, capture_output=True, env=sauber)
    git("init", "-q")
    git("commit", "-q", "--allow-empty", "-m", "x")
    baum = haupt / ".claude/worktrees/jolly-sleeping-grove"
    git("worktree", "add", "-q", str(baum))
    for key in [k for k in os.environ if k.startswith("GIT_")] + ["CLAUDE_PROJECT_DIR"]:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(baum)
    stubs = tmp_path / "bin"
    stubs.mkdir()
    monkeypatch.setenv("PATH", f"{stubs}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("HC_TERMINAL_ID", "t9")
    monkeypatch.setattr(herdr_env, "umgebung", lambda: "hc")

    def bereich(name):
        ls = {"spaces": [{"id": "sp2", "name": name, "tabs": [{"terminals": [{"terminal": "t9"}]}]}]}
        (stubs / "herdr-app").write_text("#!/bin/sh\ncat <<'EOF'\n" + json.dumps(ls) + "\nEOF\n")
        (stubs / "herdr-app").chmod(0o755)

    seen = []
    monkeypatch.setattr(herdr_bridge, "start_session", lambda prompt, cwd, label, **kw: (seen.append(label), (False, "x"))[1])
    monkeypatch.setattr(workflow, "_handover_note", lambda *a, **k: None)
    monkeypatch.setattr(workflow, "_handoff_own_pane", lambda: None)
    monkeypatch.setattr(workflow, "_handoff_label", lambda n: f"#{n} Gutscheine")
    for name, erwartet in (("jolly-sleeping-grove", "#412 Gutscheine"), ("beispiel", "#412 Gutscheine"),
                           ("Mein Bereich", "Mein Bereich")):
        bereich(name)
        workflow._handoff_same_start("x", {"issue_number": 412, "current_phase": "phase5_tdd_red"}, "/50-implement", "p")
        assert seen[-1] == erwartet, name


# --- AC-11 und AC-12: Anweisungen und Anleitung -------------------------------

VERWEIS = "http://sitzung/<repo>/<ticket>"


def rumpf(pfad):
    text = (ROOT / pfad).read_text(encoding="utf-8").split("---", 2)[2]
    return [z for z in text.splitlines() if z.strip() and not z.startswith("<!-- openspec-cloud-agent")]


def test_ac11_anweisungen_verbieten_verweis(monkeypatch):
    """Nachtrag 27.12. (#1683): Claude Code öffnet einen angeklickten Link in der Herdr-App selbst im Browser
    (Vollbild fängt die Maus, TERM_PROGRAM=ghostty). Der Verweis kommt nicht mehr an den PO, das Gate verlangt ihn nicht."""
    text = (ROOT / "core/agents/leitstand.md").read_text(encoding="utf-8")
    punkt = re.search(r"^7\. \*\*.*?(?=^\S|\Z)", text, re.M | re.S)
    assert punkt, "Punkt 7 fehlt"
    punkt = " ".join(punkt.group(0).split())
    assert "Ticket und Rechner" in punkt, punkt
    assert "http://sitzung/" in punkt and "keinen Verweis" in punkt and "#1683" in punkt, punkt
    assert "eigene Zeile den Verweis" not in punkt and "Nie „in der Sitzung zu #N“ ohne" not in punkt, punkt
    assert rumpf(".claude/agents/leitstand.md") == rumpf("core/agents/leitstand.md")

    monkeypatch.syspath_prepend(str(HOOKS_DIR))
    import io
    import leitstand_warte_hinweis as hook
    meldungen = []
    monkeypatch.setattr(hook, "framework_disabled", lambda: False)
    monkeypatch.setattr(hook, "adopt_payload_cwd", lambda p: None)
    monkeypatch.setattr(hook, "_ist_leitstand", lambda: True)
    monkeypatch.setattr(hook, "_hc_get", lambda a: {"status": {"state": "blocked"}, "labels": {}, "name": "x"})
    monkeypatch.setattr(hook, "block", meldungen.append)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"last_assistant_message": "❗ Du: t5 wartet auf dich"})))
    hook.main()
    assert len(meldungen) == 1, meldungen
    assert "http://sitzung/" not in meldungen[0] and "Verweis" not in meldungen[0], meldungen[0]
    assert "Ticket und Rechner" in meldungen[0], meldungen[0]


def test_ac12_anleitung_und_notiz():
    anleitung = (ROOT / "docs/bedienung.md").read_text(encoding="utf-8")
    for begriff in ("Befehlssuche", "Sitzung öffnen ›"):
        assert begriff in anleitung, begriff
    absatz = re.search(r"^\*\*Sitzung finden.*$", anleitung, re.M).group(0)
    assert "http://sitzung/" not in absatz and "Browser" in absatz and "#1683" in absatz, absatz
    notiz = ROOT / "changes/1652-po-findet-sitzung.md"
    # release.yml baut Notizen in das CHANGELOG ein und löscht sie
    if notiz.exists():
        text = notiz.read_text(encoding="utf-8")
        assert re.match(r"bump: (patch|minor|major)\n", text) and re.search(r"^### .*#1652", text, re.M), text
    else:
        assert "#1652" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), "changes/1652-po-findet-sitzung.md fehlt"
