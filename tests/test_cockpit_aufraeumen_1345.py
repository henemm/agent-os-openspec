"""Cockpit räumt nach einer beantworteten Entscheidung auf (#1345).

Spec: docs/specs/fast/cockpit-aufraeumen-1345.md (AC-1 bis AC-6).
AC-1 bis AC-4 an `zustellen` (entscheidungen.js) in node mit nachgebautem `hc`, dessen `exec` lokal ausgeführt
wird (ohne `--on`/`--cwd`), damit das Löschen an echten Wegwerf-Dateien sichtbar ist. AC-5 an der Bildcache-Räumung
aus #1343 (Befehl BILD_LADEN aus main.js mit ersetztem `gh`/`sips`), AC-6 an `antworten` in main.js (nachgebautes
gpui/herdr wie in #1344). Nur erfundene Daten.
"""
import json
import os
import re
import shutil
import subprocess
import time

import pytest

from test_herdr_app_cockpit_1229 import JETZT, NODE, braucht_node, sitzung
from test_entscheidungskarte_1297 import COCKPIT

ID = str(JETZT // 1000 - 60)
FRAGE_LABEL, GRUNDLAGE_LABEL = f"openspec.frage.{ID}", f"openspec.grundlage.{ID}"
FRAGE = "Soll der Gutschein auch im Sale gelten?"

LAUF = r"""
import fs from "node:fs";
import { spawnSync } from "node:child_process";
import * as e from "./entscheidungen.js";
const d = JSON.parse(fs.readFileSync(0, "utf8")), jetzt = %(jetzt)s, rufe = [];
// Nachgebautes hc: get liefert d.stand, send d.sendCode, exec läuft lokal (Rechner-Wahl wird nur aufgezeichnet).
const hc = async a => {
  rufe.push(a);
  if (a[0] === "get") return { code: 0, stdout: JSON.stringify(d.stand) };
  if (a[0] === "send") return { code: d.sendCode ?? 0, stdout: "" };
  if (a[0] === "exec") {
    if (d.execWirft) throw new Error("Rechner antwortet nicht");
    if (d.execCode) return { code: d.execCode, stdout: "" };
    const rest = [];
    for (let i = 1; i < a.length; i++) { if (a[i] === "--on" || a[i] === "--cwd") { i++; continue; } rest.push(a[i]); }
    if (rest[0] === "--") rest.shift();
    const r = spawnSync(rest[0], rest.slice(1), { encoding: "utf8" });
    return { code: r.status ?? 1, stdout: r.stdout ?? "" };
  }
  return { code: 0, stdout: "" };
};
const [x] = e.stapel(d.s, {}, { jetzt, lebend: new Set(d.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) });
const erg = await e.zustellen(x, d.wahl, { hc, schlafen: async () => {} });
console.log(JSON.stringify({ erg, exec: rufe.filter(a => a[0] === "exec") }));
"""


def zustellen(tmp_path, s, stand, wahl=None, **extra):
    lauf = tmp_path / "lauf"
    lauf.mkdir(exist_ok=True)
    shutil.copy(COCKPIT / "entscheidungen.js", lauf / "entscheidungen.js")
    (lauf / "lauf.mjs").write_text(LAUF % {"jetzt": JETZT}, encoding="utf-8")
    daten = {"s": [s], "stand": stand, "wahl": wahl or {"text": "Nein, nur volle Preise"}, **extra}
    r = subprocess.run([NODE, str(lauf / "lauf.mjs")], input=json.dumps(daten), capture_output=True, text=True, timeout=30,
                       cwd=lauf, env=dict(os.environ, TZ="Europe/Berlin"))
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def ablage(tmp_path):
    """Ordner mit der Grundlage dieser Frage und einer fremden Grundlage daneben."""
    ordner = tmp_path / "entscheidungen"
    ordner.mkdir(exist_ok=True)
    datei, fremd = ordner / f"{ID}.json", ordner / "1600000000.json"
    for f in (datei, fremd):
        f.write_text('{"id": "erfunden"}\n', encoding="utf-8")
    return datei, fremd


def abgelegt(pfad, adresse="t6"):
    s = sitzung(adresse, status="working", report=None)
    s["terminal"]["labels"] = {FRAGE_LABEL: FRAGE, GRUNDLAGE_LABEL: str(pfad)}
    return s


def stand_mit(labels):
    return {"state": "live", "turn": 4, "status": {"state": "working", "app": "claude-code", "msg": ""}, "labels": labels}


def offen(pfad):
    return stand_mit({FRAGE_LABEL: FRAGE, GRUNDLAGE_LABEL: str(pfad)})


@braucht_node
def test_gesendet_loescht_grundlage(tmp_path):  # AC-1
    datei, fremd = ablage(tmp_path)
    r = zustellen(tmp_path, abgelegt(datei), offen(datei))
    assert r["erg"] == "gesendet"
    assert not datei.exists(), r["exec"]
    assert fremd.exists(), "nur genau diese Grundlage"
    assert r["exec"] and all("--on" not in a for a in r["exec"]), r["exec"]  # eigener Rechner: ohne --on


@braucht_node
@pytest.mark.parametrize("fall", ["gesendet", "erledigt"])
def test_fremder_rechner_und_erledigt(tmp_path, fall):  # AC-2
    datei, fremd = ablage(tmp_path)
    stand = offen(datei) if fall == "gesendet" else stand_mit({})  # erledigt: Frage-Label schon geleert
    r = zustellen(tmp_path, abgelegt(datei, "mbp/t6"), stand)
    assert r["erg"] == fall
    assert r["exec"], "auf dem Rechner der Sitzung löschen"
    for a in r["exec"]:
        assert "--on" in a and a[a.index("--on") + 1] == "mbp", a
    assert not datei.exists() and fremd.exists()


@braucht_node
@pytest.mark.parametrize("fall", ["fehler", "neue-frage"])
def test_fehler_und_neue_frage_behalten_datei(tmp_path, fall):  # AC-3
    datei, _ = ablage(tmp_path)
    if fall == "fehler":
        r = zustellen(tmp_path, abgelegt(datei), offen(datei), sendCode=1)
    else:  # unter demselben Label steht inzwischen eine andere Frage
        r = zustellen(tmp_path, abgelegt(datei), stand_mit({FRAGE_LABEL: "Andere Frage?", GRUNDLAGE_LABEL: str(datei)}))
    assert r["erg"] == ("fehler" if fall == "fehler" else "erledigt")
    assert r["exec"] == [] and datei.exists()


@braucht_node
@pytest.mark.parametrize("fall", ["fremder-name", "relativ", "punktpunkt", "briefing"])
def test_fremder_pfad_und_briefing_bleiben(tmp_path, fall):  # AC-4
    datei, fremd = ablage(tmp_path)
    (tmp_path / "unter").mkdir()
    if fall == "briefing":  # Freigabe-Karte mit Briefing: Datei im Projekt, wird nie gelöscht
        briefing = tmp_path / f"{ID}.json"
        briefing.write_text("# Briefing\n", encoding="utf-8")
        s = sitzung(status="idle", report=None)
        s["terminal"]["labels"] = {"openspec.turn": "du", "openspec.next": "approved", "openspec.briefing": str(briefing)}
        r = zustellen(tmp_path, s, {"state": "live", "turn": 4, "status": {"state": "idle", "msg": ""}},
                      wahl={"antwort": {"n": 1, "wort": "approved", "text": "approved"}})
        assert r["erg"] == "gesendet" and r["exec"] == [] and briefing.exists()
        return
    pfad = {"fremder-name": str(fremd), "relativ": f"entscheidungen/{ID}.json",
            "punktpunkt": f"{tmp_path}/unter/../entscheidungen/{ID}.json"}[fall]
    r = zustellen(tmp_path, abgelegt(pfad), offen(pfad))
    assert r["erg"] == "gesendet"
    assert r["exec"] == [] and datei.exists() and fremd.exists()


@braucht_node
@pytest.mark.parametrize("art", ["exit", "ausnahme"])
def test_gescheitertes_loeschen_aendert_ergebnis_nicht(tmp_path, art):  # Spec: „Was ändert sich“
    datei, _ = ablage(tmp_path)
    extra = {"execCode": 1} if art == "exit" else {"execWirft": True}
    r = zustellen(tmp_path, abgelegt(datei), offen(datei), **extra)
    assert r["exec"], "Löschen wurde versucht"
    assert r["erg"] == "gesendet"


# --- AC-5: Bildcache räumt nach Alter (bestehender Befehl aus #1343) -----------------------------------------

def bild_laden_befehl():
    m = re.search(r"const BILD_LADEN = '([^']*)'\s*\+\s*'([^']*)'", (COCKPIT / "main.js").read_text(encoding="utf-8"))
    assert m, "BILD_LADEN in main.js"
    return m.group(1) + m.group(2)


def test_bildcache_raeumt_nach_alter(tmp_path):  # AC-5
    werkzeug, cache = tmp_path / "bin", tmp_path / "openspec-bilder"
    werkzeug.mkdir()
    cache.mkdir()
    (werkzeug / "gh").write_text("#!/bin/sh\nprintf 'bild'\n", encoding="utf-8")
    (werkzeug / "sips").write_text("#!/bin/sh\necho 'pixelWidth: 10'\necho 'pixelHeight: 20'\n", encoding="utf-8")
    for f in werkzeug.iterdir():
        f.chmod(0o755)
    alt, neu = cache / "alt.png", cache / "neu.png"
    alt.write_bytes(b"alt")
    neu.write_bytes(b"neu")
    vor = time.time() - 15 * 86400 - 3600
    os.utime(alt, (vor, vor))
    r = subprocess.run(["sh", "-c", bild_laden_befehl(), "sh", "repos/shop/contents/bild.png", "bild.png", str(cache)],
                       capture_output=True, text=True, timeout=30, env=dict(os.environ, PATH=f"{werkzeug}:/usr/bin:/bin"))
    assert r.returncode == 0, r.stderr
    assert not alt.exists() and neu.exists() and (cache / "bild.png").exists()


# --- AC-6: main.js entfernt den Eintrag aus this.grundlagen ---------------------------------------------------

HARNESS = r'''
import fs from "node:fs";
const ein = JSON.parse(fs.readFileSync(0, "utf8"));
const NAMEN = [...new Set([...%(herdr)s, "notify"])]; // notify: link.js (#1652)
const baum = () => new Proxy({}, { get: (t, k) => (typeof k === "symbol" || k === "then" ? undefined : () => baum()) });
globalThis.__baum = baum;
globalThis.__hc = async a => { if (a[0] === "get") return { code: 0, stdout: JSON.stringify(ein.stand) };
  if (a[0] === "send") return { code: ein.sendCode ?? 0, stdout: "" }; return { code: 0, stdout: "" }; };
fs.writeFileSync("gpui-kit.mjs", `export class View {}
export const div = () => globalThis.__baum(), svg = () => globalThis.__baum(), image = () => globalThis.__baum();`);
fs.writeFileSync("gpui-base.mjs", `export const h_flex = () => globalThis.__baum(), v_flex = () => globalThis.__baum(), InputState = class {};
export const Input = { new: () => globalThis.__baum() }, TextView = { markdown: () => globalThis.__baum() };`);
fs.writeFileSync("herdr.mjs", NAMEN.map(n => `export const ${n} = (...a) => undefined;`).join("\n")
  + "\nexport const hc = (...a) => globalThis.__hc(...a), openOverlay = () => {}, appHome = () => '/app', readTextFile = async () => '';"
  + "\nexport const window = () => ({ visible: true }), shared = () => ({ ansicht: 'entscheidungen' });");
for (const f of ["main.js", "link.js"]) fs.writeFileSync(f.replace(".js", "2.mjs"), fs.readFileSync(f, "utf8").replace('"gpui-kit"', '"./gpui-kit.mjs"').replace('"gpui-base"', '"./gpui-base.mjs"').replace('"herdr"', '"./herdr.mjs"').replace('"./link.js"', '"./link2.mjs"'));
const { default: Karte } = await import("./main2.mjs");
const { stapel } = await import("./entscheidungen.js");
const [x] = stapel(ein.s, {}, { jetzt: %(jetzt)s, lebend: new Set(ein.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) });
const k = Object.create(Karte.prototype);
Object.assign(k, { gesendet: [], weg: new Set(), spaeter: {}, feld: { set_value() {} }, h: { focus() {} },
  grundlagen: { [x.id]: { daten: { id: "erfunden" }, roh: "{}", erreichbar: true, um: 1 }, andere: { daten: null, um: 1 } } });
const offen = [], cx = { timer: { after: (ms, f) => f(cx) }, spawn: f => offen.push(f(cx)), notify() {} };
k.antworten(x, { text: "Nein, nur volle Preise" }, cx);
await Promise.all(offen);
console.log(JSON.stringify({ hat: x.id in (k.grundlagen ?? {}), andere: "andere" in (k.grundlagen ?? {}), meldung: k.meldung ?? "" }));
'''


def antworten_in_main(tmp_path, s, stand, **extra):
    herdr = re.search(r"import \{([^}]*)\} from \"herdr\"", (COCKPIT / "main.js").read_text(encoding="utf-8"), re.S)
    namen = sorted({n.split(" as ")[0].strip() for n in herdr.group(1).split(",") if n.strip()}
                   - {"hc", "openOverlay", "appHome", "readTextFile", "window", "shared"})
    for f in COCKPIT.glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    for name, quelle in {"projekte.js": "openspec-projekte/modell.js",
                         "leitstand.js": "openspec-leitstand/leitstand.js"}.items():
        shutil.copy(COCKPIT.parent / quelle, tmp_path / name)
    (tmp_path / "h.mjs").write_text(HARNESS % {"herdr": json.dumps(namen), "jetzt": JETZT}, encoding="utf-8")
    r = subprocess.run([NODE, "h.mjs"], cwd=tmp_path, input=json.dumps({"s": [s], "stand": stand, **extra}),
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@braucht_node
@pytest.mark.parametrize("fall", ["gesendet", "erledigt", "fehler"])
def test_eintrag_wird_entfernt(tmp_path, fall):  # AC-6
    pfad = f"/Users/beispiel/.openspec/entscheidungen/{ID}.json"
    stand = {"gesendet": offen(pfad), "erledigt": stand_mit({}), "fehler": offen(pfad)}[fall]
    r = antworten_in_main(tmp_path, abgelegt(pfad), stand, sendCode=1 if fall == "fehler" else 0)
    assert r["andere"], "andere Einträge bleiben"
    if fall == "fehler":
        assert r["hat"] and r["meldung"].startswith("Nicht angekommen"), r
    else:
        assert not r["hat"], r
