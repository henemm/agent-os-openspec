"""Cockpit, Entscheidungskarte zeigt echte Vorschaubilder (#1343): Bild-Adresse -> ladbares Bild, Verdrahtung in main.js."""
import json
import shutil
import subprocess

import pytest

from test_herdr_app_cockpit_1229 import braucht_node
from test_entscheidungskarte_1297 import COCKPIT
from test_herdr_app_cockpit_1282 import jsb  # noqa: F401


def bild_von(tmp_path, url):
    shutil.copy(COCKPIT / "issue.js", tmp_path / "issue.js")  # Abhängigkeiten stellt die Fixture jsb bereit
    (tmp_path / "t.mjs").write_text(
        f"import {{ bildVon }} from './issue.js'; console.log(JSON.stringify(bildVon({json.dumps(url)})));", encoding="utf-8")
    r = subprocess.run(["node", "t.mjs"], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@braucht_node
def test_blob_adresse_wird_ladbares_bild(tmp_path, jsb):  # AC-1
    r = bild_von(tmp_path, "https://github.com/henemm/shop/blob/abc123/docs/heute.png?raw=true")
    assert r["pfad"] == "repos/henemm/shop/contents/docs/heute.png?ref=abc123" and r["datei"] and "/" not in r["datei"]


@braucht_node
@pytest.mark.parametrize("url", ["https://example.org/heute.png", "javascript:alert(1)", "https://github.com/a/b/blob/x/../y.png"])
def test_fremde_adresse_bleibt_titelkachel(tmp_path, jsb, url):  # AC-2
    assert bild_von(tmp_path, url) is None


def test_karte_laedt_vorschau_und_oeffnet_dialog():  # AC-1, AC-3
    main = (COCKPIT / "main.js").read_text(encoding="utf-8")
    assert "daten?.bilder" in main and "this.bildLaden(r, cx)" in main  # Vorschau wird geladen (F7)
    assert 'mod: "openspec-bild"' in main and "kartenBild(" in main  # Klick: Dialog aus #1311
    assert "image(`${BILDER}/${r.datei}`)" in main


# --- Zeichenweg wirklich ausführen: main.js mit nachgebautem gpui/herdr in node (erfundene Daten) ---
HARNESS = r'''
import fs from "node:fs";
const log = globalThis.__log = { overlay: [], opened: [] };
const NAMEN = [...new Set([...%(herdr)s, "notify"])]; // notify: link.js (#1652)
const baum = name => { const n = { name, kids: [] };
  const p = new Proxy(n, { get(t, k) { if (k === "__n") return t; if (typeof k === "symbol" || k === "then") return undefined;
    return (...a) => { if (k === "child") t.kids.push(a[0]); else if (k === "children") t.kids.push(...a[0]); else if (k === "on_click") t.click = a[0];
      else if (k === "id") t.id = a[0]; else if (k === "w" && name === "image") t.breite = a[0]; return p; }; } });
  return p; };
fs.writeFileSync("gpui-kit.mjs", `export class View {}
export const div = () => globalThis.__baum("div"), svg = () => globalThis.__baum("svg"), image = p => { const n = globalThis.__baum("image"); n.__n.pfad = p; return n; };`);
fs.writeFileSync("gpui-base.mjs", `export const h_flex = () => globalThis.__baum("div"), v_flex = () => globalThis.__baum("div"), InputState = class {}, Input = class {}, TextView = class {};`);
fs.writeFileSync("herdr.mjs", NAMEN.map(n => `export const ${n} = (...a) => (globalThis.__log.${n} ??= []).push(a) && undefined;`).join("\n")
  + "\nexport const openOverlay = o => globalThis.__log.overlay.push(o), appHome = () => '/app';");
globalThis.__baum = baum;
for (const f of ["main.js", "link.js"]) fs.writeFileSync(f.replace(".js", "2.mjs"), fs.readFileSync(f, "utf8").replace('"gpui-kit"', '"./gpui-kit.mjs"').replace('"gpui-base"', '"./gpui-base.mjs"').replace('"herdr"', '"./herdr.mjs"').replace('"./link.js"', '"./link2.mjs"'));
const { default: Karte } = await import("./main2.mjs");
const k = Object.create(Karte.prototype), t = new Proxy({}, { get: () => "#000" });
Object.assign(k, JSON.parse(fs.readFileSync(0, "utf8")));
const knoten = k.kartenBild(t, %(bild)s, 0, 2).__n;
const alle = (n, a = []) => { a.push(n); (n.kids ?? []).forEach(c => c && c.__n ? alle(c.__n, a) : a.push({ text: c })); return a; };
const teile = alle(knoten);
knoten.click({}, { open_url: u => log.opened.push(u) });
console.log(JSON.stringify({ bilder: teile.filter(x => x.name === "image").map(x => x.pfad), texte: teile.filter(x => "text" in x).map(x => x.text),
  overlay: log.overlay, opened: log.opened }));
'''
BILD_ENTWURF = {"titel": "Heute: Warenkorb", "url": "https://github.com/henemm/shop/blob/abc123/docs/heute.png"}


def karte_zeichnen(tmp_path, jsb, zustand, bild=BILD_ENTWURF):
    import re
    herdr = re.search(r"import \{([^}]*)\} from \"herdr\"", (COCKPIT / "main.js").read_text(encoding="utf-8"), re.S)
    namen = sorted({n.split(" as ")[0].strip() for n in herdr.group(1).split(",") if n.strip()} - {"openOverlay", "appHome"})
    for f in COCKPIT.glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    for name, quelle in {"projekte.js": "openspec-projekte/modell.js",
                         "leitstand.js": "openspec-leitstand/leitstand.js"}.items():
        shutil.copy(COCKPIT.parent / quelle, tmp_path / name)
    (tmp_path / "h.mjs").write_text(HARNESS % {"herdr": json.dumps(namen), "bild": json.dumps(bild)}, encoding="utf-8")
    r = subprocess.run(["node", "h.mjs"], cwd=tmp_path, input=json.dumps(zustand), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def datei_von(tmp_path, jsb):
    return bild_von(tmp_path, BILD_ENTWURF["url"])["datei"]


@braucht_node
def test_karte_mit_geladenem_bild_zeigt_vorschau_und_klick_oeffnet_dialog(tmp_path, jsb):  # AC-1, AC-3
    d = datei_von(tmp_path, jsb)
    erg = karte_zeichnen(tmp_path, jsb, {"bilder": {d: 0.5}, "masse": {d: {"breite": 800, "hoehe": 400}}})
    assert erg["bilder"] == [f"openspec-bilder/{d}"]  # image() mit dem geladenen Pfad
    assert erg["texte"] == ["Heute: Warenkorb"]
    assert erg["overlay"] == [{"mod": "openspec-bild", "kind": "dialog", "width": 0.9, "height": 0.9,
                               "props": {"pfad": f"openspec-bilder/{d}", "breite": 800, "hoehe": 400}}]
    assert erg["opened"] == []


@braucht_node
@pytest.mark.parametrize("stand", ["fehlt", "laedt", None])
def test_karte_ohne_geladenes_bild_zeigt_titel_mit_link(tmp_path, jsb, stand):  # AC-2
    d = datei_von(tmp_path, jsb)
    erg = karte_zeichnen(tmp_path, jsb, {"bilder": {d: stand} if stand else {}, "masse": {}})
    assert erg["bilder"] == [] and erg["texte"] == ["Heute: Warenkorb"]
    assert erg["overlay"] == [] and erg["opened"] == [BILD_ENTWURF["url"]]
