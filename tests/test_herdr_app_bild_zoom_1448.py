"""Herdr-App: Bilder groß öffnen, zoomen, verschieben, blättern (#1448).

Reine Logik aus bild.js unter node (istBildPfad, zoomen, verschieben, blaettern, bildpfade, behandleDatei),
Regelgleichheit JS gegen mod.json, Textprüfung von main.js/link.js, herdr-app check.
"""
import base64
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "core" / "herdr-app" / "openspec-bild"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")

BILDER = ["docs/a/entwurf.png", "/x/y.JPG", "bild.webp", "a/b.jpeg", "C.Gif", "/tmp/z.jpg", "x.PNG"]
KEINE = ["a.md", "b.pngx", "bild.png.txt", "png", "ordner/", "", "bild_png", "foto.svg"]


def js(ausdruck, **e):
    """Wertet `ausdruck` (async) mit `b` = Modul bild.js aus; Eingaben liegen in `e`."""
    modul = "data:text/javascript;base64," + base64.b64encode((MOD / "bild.js").read_bytes()).decode()
    code = (f"import * as b from {json.dumps(modul)};"
            "import fs from 'node:fs'; const e = JSON.parse(fs.readFileSync(0, 'utf8'));"
            f"const r = await (async () => {{ {ausdruck} }})(); console.log(JSON.stringify(r ?? null));")
    lauf = subprocess.run([NODE, "--input-type=module", "-e", code], input=json.dumps(e),
                          capture_output=True, text=True, timeout=30)
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def handler_mod():
    return json.loads((MOD / "mod.json").read_text(encoding="utf-8"))["link_handlers"]


def datei_regeln():
    return [h["pattern"] for h in handler_mod() if h["kind"] == "file"]


# --- AC-1: Dateipfad-Regel --------------------------------------------------------------

def test_ac1_mod_json_hat_genau_eine_datei_regel_url_regeln_bleiben():
    assert len(datei_regeln()) == 1
    url = [h["pattern"] for h in handler_mod() if h["kind"] == "url"]
    assert len(url) == 3, "GitHub-Regeln aus #1311 bleiben"


@braucht_node
def test_ac1_datei_regel_js_gleich_mod_json():
    assert js("return b.DATEI_REGEL;") == datei_regeln()[0]
    assert js("return b.REGELN;") == [h["pattern"] for h in handler_mod() if h["kind"] == "url"]


@pytest.mark.parametrize("pfad", BILDER)
def test_ac1_python_re_trifft_bildpfade(pfad):
    assert re.search(datei_regeln()[0], pfad), pfad


@pytest.mark.parametrize("pfad", KEINE)
def test_ac1_python_re_trifft_andere_nicht(pfad):
    assert not re.search(datei_regeln()[0], pfad), pfad


@braucht_node
def test_ac1_istbildpfad_wie_regel():
    assert js("return e.t.map(p => b.istBildPfad(p));", t=BILDER) == [True] * len(BILDER)
    assert js("return e.k.map(p => b.istBildPfad(p));", k=KEINE) == [False] * len(KEINE)
    assert js("return [b.istBildPfad(null), b.istBildPfad(undefined), b.istBildPfad(42)];") == [False] * 3


# --- AC-2: zoomen -----------------------------------------------------------------------

@braucht_node
@pytest.mark.parametrize("stand,schritt,erwartet", [
    (3, 0, 1), (1, 0.5, 1), (7, 2, 8), (2, 1.25, 2.5), (1, 2, 2), (8, 1.25, 8), (1, 0, 1), (4, 0.5, 2),
])
def test_ac2_zoomen_schritt_grenzen_reset(stand, schritt, erwartet):
    assert js("return b.zoomen(e.s, e.t);", s=stand, t=schritt) == pytest.approx(erwartet)


@braucht_node
@pytest.mark.parametrize("stand,schritt", [("NaN", 2), (None, 2), ("x", 2), (2, "NaN"), (2, None),
                                           ("Inf", 2), (2, "x")])
def test_ac2_zoomen_ungueltig_sicher(stand, schritt):
    r = js("const w = v => v === 'NaN' ? NaN : v === 'Inf' ? Infinity : v; return b.zoomen(w(e.s), w(e.t));",
           s=stand, t=schritt)
    assert r == 1


@braucht_node
def test_ac2_zoomen_bleibt_immer_im_bereich():
    werte = js("""const r = [];
for (const s of [0.1, 1, 1.5, 3, 8, 20, -4]) for (const t of [0.1, 0.8, 1, 1.25, 2, 10, -2]) r.push(b.zoomen(s, t));
return r;""")
    assert all(isinstance(w, (int, float)) and 1 <= w <= 8 for w in werte), werte


# --- AC-3: verschieben ------------------------------------------------------------------

BILD = {"breite": 400, "hoehe": 300}
FLAECHE = {"breite": 600, "hoehe": 400}


def verschieben(zoom, versatz, bild=BILD, flaeche=FLAECHE):
    return js("return b.verschieben(e.z, e.v, e.b, e.f);", z=zoom, v=versatz, b=bild, f=flaeche)


@braucht_node
def test_ac3_bei_passend_zentriert():
    assert verschieben(1, {"x": 120, "y": -80}) == {"x": 0, "y": 0}
    assert verschieben(0.5, {"x": 5, "y": 5}) == {"x": 0, "y": 0}


@braucht_node
def test_ac3_klemmt_auf_ueberstand():
    # 400x300 * 2 = 800x600 auf 600x400: Überstand je Seite 100 / 100
    assert verschieben(2, {"x": 500, "y": -500}) == {"x": 100, "y": -100}
    assert verschieben(2, {"x": -101, "y": 101}) == {"x": -100, "y": 100}
    assert verschieben(2, {"x": 30, "y": -20}) == {"x": 30, "y": -20}


@braucht_node
def test_ac3_achse_ohne_ueberstand_bleibt_mittig():
    # 400x100 * 2 = 800x200 auf 600x400: nur waagerecht verschiebbar
    assert verschieben(2, {"x": 70, "y": 50}, {"breite": 400, "hoehe": 100}) == {"x": 70, "y": 0}
    assert verschieben(2, {"x": 70, "y": 50}, {"breite": 100, "hoehe": 100}) == {"x": 0, "y": 0}


@braucht_node
def test_ac3_ungueltig_sicher():
    assert verschieben(2, None) == {"x": 0, "y": 0}
    assert verschieben(2, {"x": "a", "y": None}) == {"x": 0, "y": 0}


# --- AC-4: blaettern --------------------------------------------------------------------

@braucht_node
@pytest.mark.parametrize("liste,index,richtung,erwartet", [
    (["a", "b", "c"], 1, 1, 2), (["a", "b", "c"], 1, -1, 0), (["a", "b", "c"], 2, 1, 2),
    (["a", "b", "c"], 0, -1, 0), ([], 0, 1, 0), ([], 0, -1, 0), (["a"], 0, 1, 0), (["a"], 0, -1, 0),
])
def test_ac4_blaettern_ohne_umlauf(liste, index, richtung, erwartet):
    assert js("return b.blaettern(e.l, e.i, e.r);", l=liste, i=index, r=richtung) == erwartet


# --- AC-5: bildpfade --------------------------------------------------------------------

ZEILEN = [
    "⏺ Read(docs/a/entwurf.png)",
    "  siehe /abs/x/y.JPG und docs/a/entwurf.png",
    "notiz a.md b.pngx",
    "Bild: bild.webp",
    "fehlt.png gibt es nicht",
]
LESBAR = ["/w/docs/a/entwurf.png", "/abs/x/y.JPG", "/w/bild.webp", "/w/neu.gif"]


def bildpfade(geklickt, zeilen=ZEILEN, cwd="/w", lesbar=LESBAR):
    return js("return b.bildpfade(e.z, e.c, e.g, p => e.l.includes(p));", z=zeilen, c=cwd, g=geklickt, l=lesbar)


@braucht_node
def test_ac5_reihenfolge_ohne_duplikate_nur_lesbar():
    assert bildpfade("/w/bild.webp") == ["/w/docs/a/entwurf.png", "/abs/x/y.JPG", "/w/bild.webp"]


@braucht_node
def test_ac5_geklickter_pfad_an_seiner_stelle():
    assert bildpfade("/abs/x/y.JPG") == ["/w/docs/a/entwurf.png", "/abs/x/y.JPG", "/w/bild.webp"]


@braucht_node
@pytest.mark.parametrize("geklickt", ["/w/neu.gif", "neu.gif"])
def test_ac5_geklickter_pfad_sonst_hinten(geklickt):
    assert bildpfade(geklickt) == ["/w/docs/a/entwurf.png", "/abs/x/y.JPG", "/w/bild.webp", "/w/neu.gif"]


@braucht_node
def test_ac5_leere_zeilen_nur_geklickter():
    assert bildpfade("/w/bild.webp", zeilen=[]) == ["/w/bild.webp"]


# --- AC-6: behandleDatei / link.js ------------------------------------------------------

def behandle_datei(link, erg=None, wirft=False, zeilen=ZEILEN):
    return js("""
const log = {exec: [], overlay: [], notify: []};
const deps = {
  ordner: '/app/cache/openspec-bilder', anzeige: 'cache/openspec-bilder',
  zeilen: e.zeilen, cwd: '/w', lesbar: p => e.lesbar.includes(p),
  exec: async (c, a, o) => { log.exec.push([c, a, o]); if (e.wirft) throw new Error('weg'); return e.erg; },
  openOverlay: s => { log.overlay.push(s); return 'o1'; },
  notify: n => { log.notify.push(n); return 'n1'; },
};
const r = await b.behandleDatei({link: e.link, source: {terminal: 't1', cwd: '/w'}}, deps);
return {r, log};""", link=link, erg=erg, wirft=wirft, zeilen=zeilen, lesbar=LESBAR)


OK = {"code": 0, "stdout": "1600 900\n", "stderr": ""}


@braucht_node
def test_ac6_bildpfad_kopiert_und_oeffnet_handled():
    a = behandle_datei({"kind": "file", "raw": "bild.webp", "path": "/w/bild.webp"}, OK)
    assert a["r"] == "handled"
    assert len(a["log"]["exec"]) == 1 and a["log"]["notify"] == []
    befehl, args, opt = a["log"]["exec"][0]
    assert "/w/bild.webp" in args and "/app/cache/openspec-bilder" in json.dumps(args)
    assert opt["timeout"] < 30000
    (spec,) = a["log"]["overlay"]
    assert spec["mod"] == "openspec-bild" and spec["kind"] == "dialog"
    p = spec["props"]
    assert p["pfad"].startswith("cache/openspec-bilder/")
    assert (p["breite"], p["hoehe"]) == (1600, 900)
    assert p["liste"] == ["/w/docs/a/entwurf.png", "/abs/x/y.JPG", "/w/bild.webp"]
    assert p["index"] == 2


@braucht_node
def test_ac6_relativer_pfad_gegen_cwd():
    a = behandle_datei({"kind": "file", "raw": "docs/a/entwurf.png", "path": "docs/a/entwurf.png"}, OK)
    assert a["r"] == "handled"
    assert "/w/docs/a/entwurf.png" in a["log"]["exec"][0][1]
    assert a["log"]["overlay"][0]["props"]["index"] == 0


@braucht_node
@pytest.mark.parametrize("link", [
    {"kind": "file", "raw": "bild.webp", "path": None},
    {"kind": "file", "raw": "a.md", "path": "/w/a.md"},
    {"kind": "file", "raw": "b.pngx", "path": "/w/b.pngx"},
    {"kind": "url", "raw": "https://x/y.png", "url": "https://x/y.png"},
], ids=["fern", "markdown", "pngx", "url"])
def test_ac6_pass_ohne_laden(link):
    a = behandle_datei(link, OK)
    assert a["r"] == "pass"
    assert a["log"]["exec"] == [] and a["log"]["overlay"] == [] and a["log"]["notify"] == []


@braucht_node
@pytest.mark.parametrize("erg,wirft", [({"code": 1, "stdout": "", "stderr": "x"}, False),
                                       ({"code": 0, "stdout": "kaputt", "stderr": ""}, False),
                                       (None, True)], ids=["kopierfehler", "massfehler", "exec-wirft"])
def test_ac6_fehler_pass_mit_meldung(erg, wirft):
    a = behandle_datei({"kind": "file", "raw": "bild.webp", "path": "/w/bild.webp"}, erg, wirft)
    assert a["r"] == "pass" and a["log"]["overlay"] == []
    (meldung,) = a["log"]["notify"]
    assert meldung["level"] == "error"
    assert not re.search(r"undefined|null|Error", json.dumps(meldung))


def test_ac6_link_js_leitet_dateien_an_behandledatei():
    quelle = (MOD / "link.js").read_text(encoding="utf-8")
    assert re.search(r"export\s+(async\s+)?function\s+handleLink\s*\(", quelle)
    assert "behandle(" in quelle and "behandleDatei(" in quelle and 'from "./bild.js"' in quelle
    assert "terminalRows" in quelle and "cwd" in quelle


# --- AC-8: GitHub-Links bekommen Liste mit nur diesem Bild ------------------------------

@braucht_node
def test_ac8_github_link_props_mit_liste_und_index():
    url = "https://github.com/user-attachments/assets/0f3c2a1e-7b6d-4c11-9a2e-5d8f0b1c2d3e"
    a = js("""
const log = [];
const deps = { ordner: '/app/cache/openspec-bilder', anzeige: 'cache/openspec-bilder',
  exec: async () => e.erg, openOverlay: s => { log.push(s); }, notify: () => {} };
const r = await b.behandle({link: {kind: 'url', raw: e.url, url: e.url}, source: {}}, deps);
return {r, log, name: b.dateiname(e.url)};""", url=url, erg=OK)
    assert a["r"] == "handled"
    pfad = f"cache/openspec-bilder/{a['name']}"
    assert a["log"][0]["props"] == {"pfad": pfad, "breite": 1600, "hoehe": 900, "liste": [pfad], "index": 0}


# --- AC-7: main.js ----------------------------------------------------------------------

def test_ac7_main_js_bindet_bedienung():
    quelle = (MOD / "main.js").read_text(encoding="utf-8")
    for name in ("on_pinch", "on_scroll_wheel", "on_key_down", "on_mouse_down", "on_window_mouse_move",
                 "on_click", "track_focus", "on_size_change", "image(", "passt("):
        assert name in quelle, name
    for taste in ('"+"', '"0"', '"arrowleft"', '"arrowright"', '"escape"'):
        assert taste in quelle, taste
    assert '"-"' in quelle or '"−"' in quelle
    assert re.search(r"import\s*\{[^}]*\bzoomen\b[^}]*\}\s*from\s*\"\./bild\.js\"", quelle)
    assert re.search(r"import\s*\{[^}]*\bverschieben\b[^}]*\}\s*from\s*\"\./bild\.js\"", quelle)
    assert re.search(r"import\s*\{[^}]*\bblaettern\b[^}]*\}\s*from\s*\"\./bild\.js\"", quelle)
    assert "closeOverlay(props()?.overlay)" in quelle


def test_ac7_leiste_zeigt_zaehler_und_zoomstand():
    quelle = (MOD / "main.js").read_text(encoding="utf-8")
    assert re.search(r"`[^`]*\$\{[^}]*\}\s*/\s*\$\{[^}]*\}[^`]*`", quelle), "Zähler wie „2 / 7“"
    assert "%" in quelle or "×" in quelle, "Zoomstand in der Leiste"
    bild = (MOD / "bild.js").read_text(encoding="utf-8")
    assert 'from "herdr"' not in bild, "bild.js bleibt rein (läuft unter node)"
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle + bild), "Farben nur aus theme()"


def test_ac7_mod_check_gruen(tmp_path):
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    kopie = shutil.copytree(MOD, tmp_path / "openspec-bild")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
