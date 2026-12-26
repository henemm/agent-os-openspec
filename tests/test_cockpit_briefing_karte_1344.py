"""Freigabe-Karte im Cockpit zeigt das Briefing (#1344).

Spec: docs/specs/fast/briefing-auf-freigabekarte.md (AC-1 bis AC-6, „Was darf sich nicht ändern“).
AC-1/2 an der echten Label-Meldung von herdr_bridge (ersetztes `hc` aus #1114), AC-3 am echten Stapel
(entscheidungen.js), AC-4 bis AC-6 am Kartenmodell (karte.js) und am Zeichenweg von main.js in node
(nachgebautes gpui/herdr wie in #1343). Nur erfundene Daten.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from test_herdr_app_cockpit_1229 import JETZT, braucht_node, sitzung
from test_herdr_app_cockpit_1229 import js  # noqa: F401
from test_entscheidungskarte_1297 import COCKPIT, GRUNDLAGE, node  # noqa: F401
from test_herdr_app_labels_1114 import NAME, Welt, _calls, _freigabe_dateien, _modul

PFAD = "/Users/beispiel/shop/docs/briefings/gutschein.md"

# Erfundenes Briefing mit Datei-Kopfdaten, Aufbau wie vom po-briefer.
KOPF = "---\nspec_file: docs/specs/fast/gutschein.md\nspec_sha256: abc123\n---\n\n"
KOERPER = """# PO-Briefing: gutschein

- **Spec:** docs/specs/fast/gutschein.md

## Was gebaut wird

Gutscheine gelten künftig auch im Sale.

## Sichtbare Änderung

- **Heute:** Die Kasse lehnt Gutscheine im Sale ab.
- **Danach:** Die Kasse zieht den Gutschein auch im Sale ab.

## Definition of Done

Eine Kundin löst im Sale einen Gutschein ein und zahlt weniger.

## Wie geprüft wird

Ein automatischer Test rechnet einen Warenkorb im Sale durch.

## Kritische Anmerkungen

- Der Gewinn im Sale sinkt.
- Nicht geregelt: Gilt das auch für Mitarbeiterrabatte?

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
"""
BRIEFING = KOPF + KOERPER
OHNE_SICHTBAR = re.sub(r"## Sichtbare Änderung\n\n.*?\n\n(?=## )", "", BRIEFING, flags=re.S)
WAS = "Gutscheine gelten künftig auch im Sale."
SICHTBAR = "- **Heute:** Die Kasse lehnt Gutscheine im Sale ab.\n- **Danach:** Die Kasse zieht den Gutschein auch im Sale ab."
FERTIG = "Eine Kundin löst im Sale einen Gutschein ein und zahlt weniger."
BEDENKEN = "- Der Gewinn im Sale sinkt.\n- Nicht geregelt: Gilt das auch für Mitarbeiterrabatte?"
GANZ, ZURUECK = "Ganzes Briefing zeigen", "Nur Zusammenfassung"
FEHLT, LEER = "Das Briefing fehlt, die Datei ist nicht da.", "Das Briefing fehlt, die Datei ist leer."
UNERREICHBAR = "Das Briefing lässt sich gerade nicht laden. MacBook antwortet nicht."


# --- AC-1/2: Label `openspec.briefing` in der Meldung an die App -------------------------------------------

def gemeldet(monkeypatch, tmp_path, phase, mit_briefing=True, **felder):
    """Meldet einen Workflow-Stand über die echte Brücke an ein ersetztes `hc`; Labels des letzten Aufrufs."""
    welt = Welt(tmp_path)
    welt.apply(monkeypatch, OPENSPEC_AUTONOMY="manual")
    monkeypatch.chdir(welt.proj)
    dateien = _freigabe_dateien(welt.proj)
    if not mit_briefing:
        dateien.pop("po_briefing")
    data = {"name": NAME, "workflow_type": "feature", "current_phase": phase, "phase_transitions": [],
            "phase_log": [], **dateien, **felder}
    _modul("herdr_bridge").report_workflow(data)
    aufrufe = [a for a in _calls(welt.log) if a[:1] == ["label"]]
    assert aufrufe, "keine Label-Meldung"
    return welt, dict(a.split("=", 1) for a in aufrufe[-1][2:])


def test_offene_freigabe_meldet_den_absoluten_briefing_pfad(monkeypatch, tmp_path):  # AC-1
    welt, labels = gemeldet(monkeypatch, tmp_path, "phase3_spec", spec_approved=False)
    assert "openspec.briefing" in labels, labels
    wert = labels["openspec.briefing"]
    assert Path(wert).is_absolute(), wert
    assert Path(wert).resolve() == (welt.proj / "docs" / "briefings" / "b.md").resolve()
    assert labels["openspec.next"] == "approved"  # dieselbe Meldung: die Freigabe steht aus


@pytest.mark.parametrize("phase, mit_briefing, felder", [
    ("phase4_approved", True, {"spec_approved": True}),  # Freigabe erteilt
    ("phase5_tdd_red", True, {"spec_approved": True, "red_test_done": False}),
    ("phase3_spec", False, {"spec_approved": False}),  # kein Briefing registriert
])
def test_ohne_offene_freigabe_ist_das_label_leer(monkeypatch, tmp_path, phase, mit_briefing, felder):  # AC-2
    _welt, labels = gemeldet(monkeypatch, tmp_path, phase, mit_briefing, **felder)
    assert labels.get("openspec.briefing", None) == "", labels


def test_raeumen_leert_auch_das_briefing_label(monkeypatch, tmp_path):  # AC-2
    welt = Welt(tmp_path)
    welt.apply(monkeypatch)
    monkeypatch.chdir(welt.proj)
    _modul("herdr_bridge").clear()
    [aufruf] = _calls(welt.log)
    assert "openspec.briefing=" in aufruf, aufruf


# --- AC-3: Stapel trägt den Pfad nur bei der Freigabe „approved“ --------------------------------------------

def mit_briefing(s, pfad=PFAD):
    s["terminal"]["labels"]["openspec.briefing"] = pfad
    return s


def freigabe_labels(naechstes="approved", **extra):
    s = sitzung(status="idle", report=None)
    s["terminal"]["labels"] = {"openspec.turn": "du", "openspec.next": naechstes, **extra}
    return s


FUSS = {"t1": {"turn": 4, "status": "idle", "msg": "", "text": "❯ los\n❗ Du: approved — Anforderungen für gutschein prüfen"}}
STAPEL = "return e.stapel(d.s, d.lesen ?? {}, { jetzt, lebend: new Set(d.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) });"


@braucht_node
class TestStapel:
    @pytest.mark.parametrize("weg", ["meldung", "fusszeile", "turn-label"])
    def test_freigabe_approved_traegt_den_briefing_pfad(self, js, weg):  # AC-3
        s, lesen = {
            "meldung": (sitzung(report={"app": "openspec", "msg": "approved — Anforderungen prüfen"}), {}),
            "fusszeile": (sitzung(status="idle", report=None), FUSS),
            "turn-label": (freigabe_labels(), {}),
        }[weg]
        [x] = js(STAPEL, s=[mit_briefing(s)], lesen=lesen)
        assert x["art"] == "Freigabe" and x["antworten"][0]["wort"] == "approved", x
        assert x["grundlagePfad"] == PFAD

    @pytest.mark.parametrize("naechstes", ["override", "jetzt ist ein Test möglich"])  # go entfällt (#1491)
    def test_andere_freigaben_tragen_keinen_pfad(self, js, naechstes):  # AC-3
        [x] = js(STAPEL, s=[mit_briefing(freigabe_labels(naechstes))])
        assert x["art"] in ("Freigabe", "Ausnahme", "Gerätetest") and x["antworten"], x
        assert not x.get("grundlagePfad"), x

    def test_ohne_briefing_label_kein_pfad(self, js):  # AC-3, Freigaben ohne Briefing wie bisher
        [x] = js(STAPEL, s=[freigabe_labels()])
        assert not x.get("grundlagePfad") and not x.get("label"), x

    def test_knopf_sendet_weiter_approved_und_eingabetaste_nicht(self, js):  # Was darf sich nicht ändern
        stand = {"state": "live", "turn": 4, "status": {"state": "idle", "msg": ""}}
        erg = js("""const [x] = e.stapel(d.s, {}, { jetzt, lebend: new Set(d.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) }), rufe = [];
const hc = async a => { rufe.push(a.join(" ")); return { code: 0, stdout: a[0] === "get" ? JSON.stringify(d.stand) : "" }; };
return [e.taste("enter", x), x.label ?? null, await e.zustellen(x, { antwort: x.antworten[0] }, { hc, schlafen: async () => {} }),
  rufe.filter(r => !r.startsWith("get"))];""", s=[mit_briefing(freigabe_labels())], stand=stand)
        assert erg == [None, None, "gesendet", ["send --json t1 approved"]]


# --- AC-4/5/6: Kartenmodell aus dem Briefing (karte.js) -----------------------------------------------------

def briefingkarte(node, **a):
    a = {"briefing": BRIEFING, "rechner": "MacBook", "erreichbar": True, "ganz": False, **a}
    return node(["karte.js"], "return k.briefingkarte(d.a);", a=a)


@braucht_node
class TestBriefingkarte:
    def test_zusammenfassung_in_vier_abschnitten(self, node):  # AC-4
        m = briefingkarte(node)
        assert m["art"] == "briefing" and not m.get("hinweis"), m
        assert [(x["titel"], x["text"]) for x in m["abschnitte"]] == [
            ("Was gebaut wird", WAS), ("Sichtbare Änderung", SICHTBAR), ("Fertig, wenn", FERTIG), ("Bedenken", BEDENKEN)]
        assert m["umschalten"] == GANZ and not m.get("voll")

    def test_ohne_sichtbare_aenderung_entfaellt_der_abschnitt(self, node):  # AC-4
        m = briefingkarte(node, briefing=OHNE_SICHTBAR)
        assert [x["titel"] for x in m["abschnitte"]] == ["Was gebaut wird", "Fertig, wenn", "Bedenken"]

    def test_ganzes_briefing_ohne_kopfdaten(self, node):  # AC-5
        m = briefingkarte(node, ganz=True)
        assert m["art"] == "briefing" and m["abschnitte"] == [] and m["umschalten"] == ZURUECK
        assert m["voll"] == KOERPER.strip()
        assert "spec_sha256" not in m["voll"] and "---" not in m["voll"]

    @pytest.mark.parametrize("a, satz", [
        ({"briefing": None}, FEHLT),
        ({"briefing": ""}, LEER),
        ({"briefing": "  \n"}, LEER),
        ({"briefing": KOPF}, LEER),  # nur Kopfdaten
        ({"briefing": None, "erreichbar": False}, UNERREICHBAR),
    ])
    def test_fehlendes_briefing_nennt_den_grund(self, node, a, satz):  # AC-6
        m = briefingkarte(node, **a)
        assert m["art"] == "briefing" and m["hinweis"] == satz, m
        assert m["abschnitte"] == [] and not m.get("voll") and not m.get("umschalten")

    def test_json_kartenmodell_unveraendert(self, node):  # Was darf sich nicht ändern (#1297)
        m = node(["karte.js"], "return k.kartenmodell(d.a);", a={"grundlage": GRUNDLAGE, "rechner": "iMac", "gesucht": True})
        assert m["art"] == "karte"
        assert [x["titel"] for x in m["abschnitte"]] == ["Heute", "Danach", "Was wegfällt", "Möglichkeiten", "Empfehlung"]


# --- AC-4/5/6 im Zeichenweg: main.js lädt das Briefing und zeichnet die Karte (nachgebautes gpui/herdr) ------

HARNESS = r'''
import fs from "node:fs";
const ein = JSON.parse(fs.readFileSync(0, "utf8"));
const log = globalThis.__log = { gelesen: [] };
const NAMEN = [...new Set([...%(herdr)s, "notify"])]; // notify: link.js (#1652)
globalThis.__baum = name => { const n = { name, kids: [] };
  const p = new Proxy(n, { get(t, k) { if (k === "__n") return t; if (typeof k === "symbol" || k === "then") return undefined;
    return (...a) => { if (k === "child") t.kids.push(a[0]); else if (k === "children") t.kids.push(...a[0]); else if (k === "on_click") t.click = a[0];
      else if (k === "when") { if (a[0]) a[1](p); } else if (k === "id") t.id = a[0]; return p; }; } });
  return p; };
globalThis.__lesen = async (pfad, opt) => { log.gelesen.push([pfad, opt?.on ?? null]);
  if (!(pfad in ein.dateien)) throw new Error("nicht lesbar"); return ein.dateien[pfad]; };
fs.writeFileSync("gpui-kit.mjs", `export class View {}
export const div = () => globalThis.__baum("div"), svg = () => globalThis.__baum("svg"), image = () => globalThis.__baum("image");`);
fs.writeFileSync("gpui-base.mjs", `export const h_flex = () => globalThis.__baum("div"), v_flex = () => globalThis.__baum("div"), InputState = class {};
export const Input = { new: () => globalThis.__baum("input") };
export const TextView = { markdown: (id, s) => { const n = globalThis.__baum("md"); n.__n.text = s; return n; } };`);
fs.writeFileSync("herdr.mjs", NAMEN.map(n => `export const ${n} = (...a) => undefined;`).join("\n")
  + "\nexport const openOverlay = () => {}, appHome = () => '/app', readTextFile = (...a) => globalThis.__lesen(...a);"
  + "\nexport const window = () => ({ visible: true }), shared = () => ({ ansicht: 'entscheidungen' });");
for (const f of ["main.js", "link.js"]) fs.writeFileSync(f.replace(".js", "2.mjs"), fs.readFileSync(f, "utf8").replace('"gpui-kit"', '"./gpui-kit.mjs"').replace('"gpui-base"', '"./gpui-base.mjs"').replace('"herdr"', '"./herdr.mjs"').replace('"./link.js"', '"./link2.mjs"'));
const { default: Karte } = await import("./main2.mjs");
const { stapel } = await import("./entscheidungen.js");
const k = Object.create(Karte.prototype), t = new Proxy({}, { get: () => "#000" });
Object.assign(k, { issues: {}, bilder: {}, masse: {}, trotzdem: {}, weg: new Set(), spaeter: {}, lesen: {}, github: {} });
const [x] = stapel(ein.s, {}, { jetzt: %(jetzt)s, lebend: new Set(ein.s.flatMap(s => Object.keys(s.terminal?.labels ?? {}).map(k => k.split('.').pop()))) });
// Echter Ladeweg über grundlageLaden; die Ansicht „Entscheidungen“, die ihn über issueLaden anstieß, entfällt seit #1380.
Object.assign(k, { stapel: () => [x], issueHolen() {}, issueVon: () => null });
const offen = [], cx = { spawn: f => offen.push(f(cx)), notify() {}, stop_propagation() {}, open_url() {} };
k.grundlageLaden(x, cx); await Promise.all(offen);
const alle = (n, a = []) => { a.push(n); (n.kids ?? []).forEach(c => c && c.__n ? alle(c.__n, a) : a.push({ text: c })); return a; };
const zeichnen = () => { const teile = alle(k.karte(t, x).__n);
  return { teile, texte: teile.flatMap(n => (n.name === "md" ? [n.text.replace(/  \n/g, "\n")] : "text" in n && n.name === undefined ? [n.text] : []))
    .filter(s => typeof s === "string") }; };
const enthaelt = (n, text) => (n.kids ?? []).some(c => (c && c.__n ? enthaelt(c.__n, text) : c === text));
const knopf = (teile, text) => teile.find(n => n.click && enthaelt(n, text)); // anklickbarer Knoten mit diesem Text
const bilder = [];
let z = zeichnen(); bilder.push(z.texte);
for (const text of ein.klicks) { const n = knopf(z.teile, text); if (!n) { bilder.push(null); break; } n.click({}, cx); z = zeichnen(); bilder.push(z.texte); }
console.log(JSON.stringify({ gelesen: log.gelesen, grundlagePfad: x.grundlagePfad ?? null, bilder,
  freigeben: Boolean(knopf(z.teile, "Freigeben")) }));
'''


def karte_zeichnen(tmp_path, s, dateien, klicks=()):
    herdr = re.search(r"import \{([^}]*)\} from \"herdr\"", (COCKPIT / "main.js").read_text(encoding="utf-8"), re.S)
    namen = sorted({n.split(" as ")[0].strip() for n in herdr.group(1).split(",") if n.strip()}
                   - {"openOverlay", "appHome", "readTextFile", "window", "shared"})
    for f in COCKPIT.glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    for name, quelle in {"projekte.js": "openspec-projekte/modell.js",
                         "leitstand.js": "openspec-leitstand/leitstand.js"}.items():
        shutil.copy(COCKPIT.parent / quelle, tmp_path / name)
    (tmp_path / "h.mjs").write_text(HARNESS % {"herdr": json.dumps(namen), "jetzt": JETZT}, encoding="utf-8")
    r = subprocess.run(["node", "h.mjs"], cwd=tmp_path, input=json.dumps({"s": [s], "dateien": dateien, "klicks": list(klicks)}),
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def auf_rechner(adresse="mbp/t1"):
    s = mit_briefing(freigabe_labels())
    s["address"] = s["terminal"]["address"] = adresse
    s["rechner"] = "MacBook"
    return s


@braucht_node
class TestZeichenweg:
    def test_briefing_vom_anderen_rechner_ueber_dem_knopf(self, tmp_path):  # AC-4
        erg = karte_zeichnen(tmp_path, auf_rechner(), {PFAD: BRIEFING})
        assert erg["gelesen"] == [[PFAD, "mbp"]]  # vom Rechner der Sitzung gelesen
        [texte] = erg["bilder"]
        titel = ["WAS GEBAUT WIRD", "SICHTBARE ÄNDERUNG", "FERTIG, WENN", "BEDENKEN"]
        stellen = [texte.index(x) for x in titel + ["Freigeben"]]
        assert stellen == sorted(stellen), texte  # Abschnitte in dieser Reihenfolge, alle über dem Knopf
        for teil in (WAS, SICHTBAR, FERTIG, BEDENKEN):
            assert teil in texte, texte
        assert GANZ in texte and erg["freigeben"]

    def test_umschalten_zwischen_ganzem_briefing_und_zusammenfassung(self, tmp_path):  # AC-5
        erg = karte_zeichnen(tmp_path, auf_rechner(), {PFAD: BRIEFING}, klicks=[GANZ, ZURUECK])
        assert len(erg["bilder"]) == 3 and None not in erg["bilder"], f"Knopf „{GANZ}“ bzw. „{ZURUECK}“ fehlt: {erg['bilder']}"
        zusammen, ganz, zurueck = erg["bilder"]
        assert ganz is not None and KOERPER.strip() in ganz and ZURUECK in ganz, ganz
        assert not any("spec_sha256" in s for s in ganz) and "WAS GEBAUT WIRD" not in ganz
        assert zurueck == zusammen
        assert erg["freigeben"]

    @pytest.mark.parametrize("adresse, dateien, satz", [
        ("t1", {}, FEHLT),  # Datei fehlt auf diesem Rechner
        ("t1", {PFAD: ""}, LEER),
        ("mbp/t1", {}, UNERREICHBAR),  # anderer Rechner antwortet nicht
    ])
    def test_ohne_briefing_ein_satz_und_der_knopf_bleibt(self, tmp_path, adresse, dateien, satz):  # AC-6
        erg = karte_zeichnen(tmp_path, auf_rechner(adresse), dateien)
        [texte] = erg["bilder"]
        assert satz in texte, texte
        assert "Freigeben" in texte and erg["freigeben"]
        assert GANZ not in texte and "Grundlage anfordern" not in texte

    def test_freigabe_ohne_briefing_wie_bisher(self, tmp_path):  # Was darf sich nicht ändern
        erg = karte_zeichnen(tmp_path, freigabe_labels(), {PFAD: BRIEFING})
        [texte] = erg["bilder"]
        assert erg["gelesen"] == [] and erg["grundlagePfad"] is None
        assert "Freigeben" in texte and GANZ not in texte and "WAS GEBAUT WIRD" not in texte

    def test_abgelegte_entscheidung_mit_json_grundlage_wie_bisher(self, tmp_path):  # Was darf sich nicht ändern (#1297)
        s = sitzung("t6", status="working", report=None)
        s["terminal"]["labels"] = {f"openspec.frage.{JETZT // 1000 - 60}": GRUNDLAGE["frage"],
                                   f"openspec.grundlage.{JETZT // 1000 - 60}": "/x/123.json"}
        erg = karte_zeichnen(tmp_path, s, {"/x/123.json": json.dumps(GRUNDLAGE)})
        [texte] = erg["bilder"]
        stellen = [texte.index(x) for x in ["HEUTE", "DANACH", "WAS WEGFÄLLT", "MÖGLICHKEITEN", "EMPFEHLUNG"]]
        assert stellen == sorted(stellen) and GANZ not in texte
