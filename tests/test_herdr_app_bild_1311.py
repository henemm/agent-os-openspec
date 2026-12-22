"""Bild-Links in der Herdr-App (#1311): Link-Regeln, Ladekommando mit Attrappen, passt(), handleLink, Einrichten."""
import base64
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "core" / "herdr-app" / "openspec-bild"
SKRIPT = ROOT / "scripts" / "herdr_app_bild.py"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
TOKEN = "gho_GEHEIM1311token"

TREFFER = [
    "https://github.com/user-attachments/assets/0f3c2a1e-7b6d-4c11-9a2e-5d8f0b1c2d3e",
    "https://github.com/user-attachments/assets/0f3c2a1e-7b6d-4c11-9a2e-5d8f0b1c2d3e?raw=1",
    "https://private-user-images.githubusercontent.com/36158142/412345678-0f3c2a1e.png?jwt=eyJhbGciOi.x.y",
    "https://github.com/henemm/agent-os-openspec/assets/36158142/0f3c2a1e-7b6d-4c11-9a2e-5d8f0b1c2d3e",
]
KEINE = [
    "https://github.com/henemm/agent-os-openspec/issues/1311",
    "https://github.com/user-attachments/files/123/bericht.pdf",
    "https://example.com/user-attachments/assets/0f3c2a1e",
    "https://avatars.githubusercontent.com/u/36158142",
    "https://raw.githubusercontent.com/henemm/x/main/bild.png",
    "https://github.com.evil.com/user-attachments/assets/0f3c2a1e",
    "https://private-user-images.githubusercontent.com.evil.com/1/2.png",
    "http://github.com/user-attachments/assets/0f3c2a1e",
    "https://evil.com/?u=https://github.com/user-attachments/assets/0f3c2a1e",
]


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


def regeln_mod():
    handler = json.loads((MOD / "mod.json").read_text(encoding="utf-8"))["link_handlers"]
    return [h["pattern"] for h in handler if h["kind"] == "url"]  # Datei-Regel: #1448


# --- AC-1: Link-Regeln --------------------------------------------------------------

@braucht_node
def test_ac1_regeln_in_mod_json_und_bild_js_gleich():
    m = json.loads((MOD / "mod.json").read_text(encoding="utf-8"))
    assert m["place"] == "none"
    assert all(h["kind"] in ("url", "file") for h in m["link_handlers"])  # Datei-Regel: #1448
    assert js("return b.REGELN;") == regeln_mod()
    assert len(regeln_mod()) == 3


@pytest.mark.parametrize("url", TREFFER)
def test_ac1_python_re_trifft_bildlinks(url):
    assert any(re.search(r, url) for r in regeln_mod()), url


@pytest.mark.parametrize("url", KEINE)
def test_ac1_python_re_trifft_andere_nicht(url):
    assert not any(re.search(r, url) for r in regeln_mod()), url


@braucht_node
def test_ac1_istbild_wie_regeln():
    assert js("return e.t.map(b.istBild);", t=TREFFER) == [True] * len(TREFFER)
    assert js("return e.k.map(b.istBild);", k=KEINE) == [False] * len(KEINE)
    assert js("return [b.istBild(null), b.istBild(''), b.istBild(42)];") == [False, False, False]


# --- AC-2/AC-3: Ladekommando mit Attrappen --------------------------------------------

def aufrufe(protokoll, name):
    """Zählt Aufrufe am Zeilenanfang; Zufallsnamen im Pfad (z. B. ...Mgh -- URL) zählen nicht (#1427)."""
    return sum(1 for z in protokoll.splitlines() if z.startswith(name + " "))


@pytest.fixture
def attrappen(tmp_path):
    """gh, curl, sips als Shell-Attrappen; jede protokolliert ihre Argumente in protokoll.txt."""
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    prot = tmp_path / "protokoll.txt"
    (bin_ / "gh").write_text(f"""#!/bin/sh
printf 'gh %s\\n' "$*" >> "{prot}"
[ -n "${{GH_FEHLER:-}}" ] && {{ echo "gh: nicht angemeldet" >&2; exit 4; }}
[ "$1 $2" = "auth token" ] && echo "{TOKEN}"
""")
    (bin_ / "curl").write_text(f"""#!/bin/sh
printf 'curl %s\\n' "$*" >> "{prot}"
kopf=$(cat)
case $kopf in "Authorization: Bearer {TOKEN}") echo "kopf-ok" >> "{prot}" ;; *) echo "kopf-fehlt" >> "{prot}" ;; esac
ziel=
while [ $# -gt 0 ]; do [ "$1" = "-o" ] && ziel=$2; shift; done
printf 'PNGHALB' > "$ziel"
[ -n "${{CURL_FEHLER:-}}" ] && exit 22
printf 'PNGBILDDATEN' > "$ziel"
""")
    (bin_ / "sips").write_text(f"""#!/bin/sh
printf 'sips %s\\n' "$*" >> "{prot}"
[ -n "${{SIPS_FEHLER:-}}" ] && {{ echo "$5"; echo "  format: Unbekannt"; exit 0; }}
echo "$5"
echo "  pixelWidth: 1600"
echo "  pixelHeight: 900"
""")
    for datei in bin_.iterdir():
        datei.chmod(0o755)
    return {"bin": bin_, "prot": prot, "ordner": tmp_path / "cache" / "openspec-bilder", "tmp": tmp_path}


def laden(attr, url, **env):
    befehl = js("return b.ladeBefehl(e.url, e.ordner);", url=url, ordner=str(attr["ordner"]))
    umgebung = dict(os.environ, PATH=f"{attr['bin']}:/usr/bin:/bin", **env)
    lauf = subprocess.run([befehl["command"], *befehl["args"]], capture_output=True, text=True,
                          timeout=30, env=umgebung)
    return befehl, lauf


def alle_dateien_inhalt(wurzel):
    return b"".join(p.read_bytes() for p in Path(wurzel).rglob("*") if p.is_file())


@braucht_node
@pytest.mark.parametrize("url", [TREFFER[0], TREFFER[3]])
def test_ac2_laden_fester_name_masse_kein_token(attrappen, url):
    befehl, lauf = laden(attrappen, url)
    assert lauf.returncode == 0, lauf.stderr
    assert lauf.stdout.split() == ["1600", "900"]
    assert befehl["command"] == "sh" and befehl["args"][0] == "-c"
    name = befehl["name"]
    assert name == js("return b.dateiname(e.u);", u=url), "fester Name aus der Adresse"
    assert re.fullmatch(r"[0-9A-Za-z._-]+", name) and len(name) <= 100
    assert (attrappen["ordner"] / name).read_bytes() == b"PNGBILDDATEN"
    assert sorted(p.name for p in attrappen["ordner"].iterdir()) == [name], "keine Zwischendateien"
    prot = attrappen["prot"].read_text()
    assert "kopf-ok" in prot, "Token kommt als Kopfzeile über die Pipe"
    assert TOKEN not in prot, "Token in keinem Argument"
    assert TOKEN not in lauf.stdout + lauf.stderr
    assert TOKEN.encode() not in alle_dateien_inhalt(attrappen["ordner"]), "Token in keiner Datei"
    assert TOKEN not in json.dumps(befehl)
    # zweiter Aufruf lädt nicht neu
    _, zweiter = laden(attrappen, url)
    assert zweiter.returncode == 0 and zweiter.stdout.split() == ["1600", "900"]
    assert aufrufe(attrappen["prot"].read_text(), "curl") == 1
    assert aufrufe(attrappen["prot"].read_text(), "sips") == 2


@braucht_node
def test_ac2_dateiname_stabil_ohne_abfrageteil_und_eindeutig():
    a = js("return [b.dateiname(e.u), b.dateiname(e.u + '?jwt=neu'), b.dateiname(e.v)];",
           u="https://private-user-images.githubusercontent.com/1/2-abc.png",
           v="https://private-user-images.githubusercontent.com/9/2-abc.png")
    assert a[0] == a[1], "wechselnder Abfrageteil (jwt) ändert den Namen nicht"
    assert a[0] != a[2], "gleiche letzte ID, andere Adresse: anderer Name"
    boese = js("return b.dateiname(e.u);", u="https://github.com/user-attachments/assets/..%2F..%2Fetc")
    assert "/" not in boese and not boese.startswith(".")


@braucht_node
def test_ac2_private_user_images_ohne_token(attrappen):
    befehl, lauf = laden(attrappen, TREFFER[2])
    assert lauf.returncode == 0, lauf.stderr
    prot = attrappen["prot"].read_text()
    assert aufrufe(prot, "gh") == 0, "Token nur für github.com, die Adresse trägt ihren eigenen Schlüssel"
    assert "kopf-fehlt" in prot


@braucht_node
@pytest.mark.parametrize("env", [{"CURL_FEHLER": "1"}, {"GH_FEHLER": "1"}, {"SIPS_FEHLER": "1"}],
                         ids=["curl", "gh", "sips"])
def test_ac3_fehler_endet_mit_code_ohne_halbe_datei(attrappen, env):
    _, lauf = laden(attrappen, TREFFER[0], **env)
    assert lauf.returncode != 0
    assert lauf.stdout.strip() == ""
    reste = list(attrappen["ordner"].iterdir()) if attrappen["ordner"].exists() else []
    assert reste == [], f"Reste im Zwischenspeicher: {reste}"
    assert TOKEN not in lauf.stdout + lauf.stderr
    if "GH_FEHLER" in env:
        assert aufrufe(attrappen["prot"].read_text(), "curl") == 0, "ohne Token kein Laden"


@braucht_node
def test_ac3_nach_fehler_laedt_der_naechste_aufruf(attrappen):
    laden(attrappen, TREFFER[0], CURL_FEHLER="1")
    _, lauf = laden(attrappen, TREFFER[0])
    assert lauf.returncode == 0 and lauf.stdout.split() == ["1600", "900"]


@braucht_node
def test_parse_masse():
    assert js("return b.parseMasse('1600 900\\n');") == {"breite": 1600, "hoehe": 900}
    for falsch in ["", "abc", "0 900", "1600", "-1 5", None]:
        assert js("return b.parseMasse(e.s);", s=falsch) is None, falsch


# --- AC-4: passt ----------------------------------------------------------------------

@braucht_node
@pytest.mark.parametrize("b,h,fb,fh", [(1600, 900, 800, 800), (400, 300, 1000, 1000), (300, 1200, 900, 600),
                                       (5000, 5000, 1280, 720), (1, 1, 10, 10), (1920, 1080, 1920, 1080)])
def test_ac4_passt_nie_groesser_seitenverhaeltnis_bleibt(b, h, fb, fh):
    r = js("return b.passt(e.b, e.h, e.fb, e.fh);", b=b, h=h, fb=fb, fh=fh)
    assert 0 < r["breite"] <= min(b, fb) and 0 < r["hoehe"] <= min(h, fh)
    assert abs(r["breite"] / r["hoehe"] - b / h) <= (b / h) * 0.02 + 1 / r["hoehe"]
    assert r["breite"] == min(b, fb) or r["hoehe"] == min(h, fh), "so groß wie möglich"


@braucht_node
@pytest.mark.parametrize("werte", [[0, 900, 800, 800], [1600, 900, 0, 0], [None, None, 800, 800],
                                   ["x", 2, 3, 4], [1600, 900, -5, 800], [float("nan"), 1, 1, 1]])
def test_ac4_passt_sicherer_wert(werte):
    werte = [w if w == w else "NaN" for w in werte]
    r = js("const w = e.w.map(x => x === 'NaN' ? NaN : x); return b.passt(...w);", w=werte)
    assert r == {"breite": 0, "hoehe": 0}


# --- AC-5: handleLink / behandle, main.js ---------------------------------------------

def behandle(url, exec_ergebnis=None, wirft=False):
    return js("""
const log = {exec: [], overlay: [], notify: []};
const deps = {
  ordner: '/app/cache/openspec-bilder', anzeige: 'cache/openspec-bilder',
  exec: async (c, a, o) => { log.exec.push([c, a, o]); if (e.wirft) throw new Error('weg'); return e.erg; },
  openOverlay: s => { log.overlay.push(s); return 'o1'; },
  notify: n => { log.notify.push(n); return 'n1'; },
};
const r = await b.behandle({link: {kind: 'url', raw: e.url, url: e.url}, source: {}}, deps);
return {r, log};""", url=url, erg=exec_ergebnis, wirft=wirft)


@braucht_node
def test_ac5_treffer_oeffnet_dialog_handled():
    a = behandle(TREFFER[0], {"code": 0, "stdout": "1600 900\n", "stderr": ""})
    assert a["r"] == "handled"
    assert len(a["log"]["exec"]) == 1 and a["log"]["notify"] == []
    (spec,) = a["log"]["overlay"]
    assert spec["mod"] == "openspec-bild" and spec["kind"] == "dialog"
    assert 0 < spec["width"] <= 1 and 0 < spec["height"] <= 1
    name = js("return b.dateiname(e.u);", u=TREFFER[0])
    pfad = f"cache/openspec-bilder/{name}"
    assert spec["props"] == {"pfad": pfad, "breite": 1600, "hoehe": 900, "liste": [pfad], "index": 0}  # #1448
    assert a["log"]["exec"][0][2]["timeout"] < 30000, "unter dem 30-s-Limit von handleLink"


@braucht_node
def test_ac5_nicht_treffer_pass_ohne_laden():
    a = behandle(KEINE[0])
    assert a["r"] == "pass" and a["log"]["exec"] == [] and a["log"]["overlay"] == [] and a["log"]["notify"] == []


@braucht_node
@pytest.mark.parametrize("erg,wirft", [({"code": 1, "stdout": "", "stderr": "x"}, False),
                                       ({"code": 0, "stdout": "kaputt", "stderr": ""}, False),
                                       (None, True)], ids=["ladefehler", "massfehler", "exec-wirft"])
def test_ac5_fehler_pass_mit_meldung(erg, wirft):
    a = behandle(TREFFER[0], erg, wirft)
    assert a["r"] == "pass" and a["log"]["overlay"] == []
    (meldung,) = a["log"]["notify"]
    assert meldung["level"] == "error" and "Browser" in (meldung["title"] + meldung.get("body", ""))
    assert not re.search(r"undefined|null|Error", json.dumps(meldung))


def test_ac5_link_js_exportiert_handlelink_ueber_behandle():
    quelle = (MOD / "link.js").read_text(encoding="utf-8")
    assert re.search(r"export\s+(async\s+)?function\s+handleLink\s*\(", quelle)
    assert "behandle(" in quelle and 'from "./bild.js"' in quelle


def test_ac5_main_js_schliesst_mit_esc_und_klick():
    quelle = (MOD / "main.js").read_text(encoding="utf-8")
    assert re.search(r'e(vent)?\.key\s*===\s*"escape"', quelle)
    assert "on_key_down" in quelle and "on_click" in quelle and "track_focus" in quelle
    assert quelle.count("closeOverlay(props()?.overlay)") >= 1
    assert "on_size_change" in quelle and "passt(" in quelle and "image(" in quelle
    bild = (MOD / "bild.js").read_text(encoding="utf-8")
    assert 'from "herdr"' not in bild, "bild.js bleibt rein (läuft unter node)"
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle + bild), "Farben nur aus theme()"


def test_ac5_mod_check_gruen(tmp_path):
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    kopie = shutil.copytree(MOD, tmp_path / "openspec-bild")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


# --- AC-6: Einrichten / Entfernen ------------------------------------------------------

@pytest.fixture
def app(tmp_path):
    app = tmp_path / "app"
    (app / "layouts").mkdir(parents=True)
    (app / "layouts/openspec.json").write_text(json.dumps({"title": "Mein", "link_handlers": ["mein-browser"],
                                                           "root": {"type": "block"}}))
    (app / "layouts/zweit.json").write_text(json.dumps({"root": {"type": "block"}}))
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    prot = tmp_path / "herdr-app.txt"
    (bin_ / "herdr-app").write_text(f"""#!/bin/sh
printf '%s\\n' "$*" >> "{prot}"
[ -n "${{CHECK_FEHLER:-}}" ] && {{ echo "Fehler im Mod"; exit 1; }}
[ "$1" = check ] && [ -f "$2/link.js" ] && [ -f "$2/mod.json" ] && exit 0
exit 3
""")
    (bin_ / "herdr-app").chmod(0o755)
    return {"app": app, "bin": bin_, "prot": prot}


def skript(app, befehl, **env):
    umgebung = dict(os.environ, HERDR_APP_HOME=str(app["app"]), PATH=f"{app['bin']}:{os.environ['PATH']}", **env)
    return subprocess.run(["python3", str(SKRIPT), befehl], capture_output=True, text=True, timeout=60, env=umgebung)


def layout(app, name):
    return json.loads((app["app"] / f"layouts/{name}.json").read_text(encoding="utf-8"))


def test_ac6_einrichten_kopiert_und_traegt_einmalig_ein(app):
    lauf = skript(app, "einrichten")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    ziel = app["app"] / "mods/openspec-bild"
    for name in ("mod.json", "bild.js", "link.js", "main.js"):
        assert (ziel / name).read_bytes() == (MOD / name).read_bytes()
    assert "check" in app["prot"].read_text(), "erst herdr-app check"
    assert layout(app, "openspec")["link_handlers"] == ["mein-browser", "openspec-bild"]
    assert layout(app, "openspec")["title"] == "Mein" and layout(app, "openspec")["root"] == {"type": "block"}
    assert layout(app, "zweit")["link_handlers"] == ["openspec-bild"]
    assert skript(app, "einrichten").returncode == 0
    assert layout(app, "openspec")["link_handlers"] == ["mein-browser", "openspec-bild"], "kein Duplikat"


def test_ac6_entfernen_nimmt_beides_zurueck(app):
    vorher = (app["app"] / "layouts/openspec.json").read_text()
    assert skript(app, "einrichten").returncode == 0
    lauf = skript(app, "entfernen")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    assert not (app["app"] / "mods/openspec-bild").exists()
    assert layout(app, "openspec") == json.loads(vorher)
    assert "openspec-bild" not in layout(app, "zweit").get("link_handlers", [])


def test_ac6_fremder_ordner_bleibt(app):
    fremd = app["app"] / "mods/openspec-bild"
    fremd.mkdir(parents=True)
    (fremd / "main.js").write_text("// fremd")
    lauf = skript(app, "einrichten")
    assert lauf.returncode != 0
    assert (fremd / "main.js").read_text() == "// fremd" and not (fremd / "link.js").exists()
    assert "openspec-bild" not in layout(app, "openspec")["link_handlers"]
    assert skript(app, "entfernen").returncode == 0
    assert (fremd / "main.js").read_text() == "// fremd", "entfernen ohne Marker lässt den Ordner stehen"


def test_ac6_check_fehler_aendert_nichts(app):
    lauf = skript(app, "einrichten", CHECK_FEHLER="1")
    assert lauf.returncode != 0 and "check" in (lauf.stdout + lauf.stderr)
    assert not (app["app"] / "mods/openspec-bild").exists()
    assert layout(app, "openspec")["link_handlers"] == ["mein-browser"]
