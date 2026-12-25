"""Ticket-Spalte rechts in der Herdr-App (#1117): Modell ueber node, Skript gegen Wegwerf-Ordner."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "core" / "herdr-app" / "openspec-tickets"
SKRIPT = ROOT / "scripts" / "herdr_app_leiste.py"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
MIN = 60_000
JETZT = 100 * 24 * 60 * MIN
HOME = "/Users/erika"


# --- Modell -------------------------------------------------------------------

def sitzung(adresse, status="idle", seit=0, parent=None, app="claude-code", cwd=HOME + "/kassenbuch",
            name=None, **labels):
    """Ein Eintrag fuer agents() und derselbe fuer terminals(); labels ohne `openspec.`."""
    agent = {"address": adresse, "pane": "p-" + adresse, "app": app, "status": status, "title": "Titel",
             "since": None if seit is None else JETZT - seit * MIN, "focused": False, "pane_name": None,
             "tab": "tab-" + adresse, "tab_name": "1", "space": "s", "space_name": name or "Raum " + adresse}
    terminal = {"address": adresse, "parent": parent, "cwd": cwd, "state": "live",
                "labels": {"openspec." + k: v for k, v in labels.items()}}
    return agent, terminal


def gruppen(*sitzungen, spaces=()):
    code = ((MOD / "modell.js").read_text(encoding="utf-8")
            + "\nimport fs from 'node:fs'; const e = JSON.parse(fs.readFileSync(0, 'utf8'));"
              "console.log(JSON.stringify(gruppen(e.agents, e.terminals, e.spaces, e.home, e.jetzt)));")
    eingabe = {"agents": [a for a, _ in sitzungen], "terminals": [t for _, t in sitzungen],
               "spaces": list(spaces), "home": HOME, "jetzt": JETZT}
    lauf = subprocess.run([NODE, "--input-type=module", "-e", code], input=json.dumps(eingabe),
                          capture_output=True, text=True, timeout=30)
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def karte(*args, **kw):
    erg = gruppen(sitzung(*args, **kw))
    assert len(erg) == 1 and len(erg[0]["karten"]) == 1
    return erg[0]["karten"][0]


@braucht_node
@pytest.mark.parametrize("status, turn, label, symbol", [
    ("blocked", "claude", "Du bist dran", "du"),
    ("blocked", None, "Du bist dran", "du"),
    ("working", "du", "Claude arbeitet", "arbeitet"),
    ("working", None, "Claude arbeitet", "arbeitet"),
    ("done", "du", "Du bist dran", "du"),
    ("idle", "du", "Du bist dran", "du"),
    ("idle", "claude", "Claude arbeitet", "wartet"),
    ("done", "wartet", "Wartet, nicht auf dich", "wartet"),
    ("idle", None, "Ohne Ticket", "ohne"),
    ("idle", "quatsch", "Ohne Ticket", "ohne"),
])
def test_zuordnung_und_rangfolge(status, turn, label, symbol):
    labels = {"turn": turn} if turn else {}
    erg = gruppen(sitzung("t1", status, **labels))
    assert [g["label"] for g in erg] == [label]
    assert erg[0]["karten"][0]["symbol"] == symbol


@braucht_node
def test_nur_claude_sitzungen_oder_mit_label():
    erg = gruppen(sitzung("t1", app="codex"), sitzung("t2", app="codex", turn="du"), sitzung("t3"))
    assert [k["address"] for g in erg for k in g["karten"]] == ["t2", "t3"]


@braucht_node
def test_gruppen_reihenfolge_und_wartezeit():
    erg = gruppen(sitzung("t1", seit=5), sitzung("t2", turn="wartet"), sitzung("t3", "working"),
                  sitzung("t4", turn="du", seit=None), sitzung("t5", turn="du", seit=2),
                  sitzung("t6", "blocked", seit=9))
    assert [(g["label"], [k["address"] for k in g["karten"]]) for g in erg] == [
        ("Du bist dran", ["t6", "t5", "t4"]), ("Claude arbeitet", ["t3"]),
        ("Wartet, nicht auf dich", ["t2"]), ("Ohne Ticket", ["t1"])]
    assert gruppen() == []


@braucht_node
def test_texte_freigabe_rueckfrage_schritte_fertig():
    frei = karte("t1", turn="du", next="approved", step="SPEC", phase="3/8")
    assert (frei["zusatz"], frei["schritt"], frei["phase"]) == ("Freigabe", "Spezifikation 3/8", 3)
    frage = karte("t1", "blocked", turn="claude", next="approved", step="IMPLEMENT", phase="6/8")
    assert (frage["zusatz"], frage["schritt"]) == ("Rückfrage", "Umsetzung 6/8")
    assert karte("t1", turn="du", next="/50-implement #1", step="SPEC", phase="3/8")["zusatz"] == ""
    assert karte("t1", "working", turn="du", next="approved", step="SPEC", phase="3/8")["zusatz"] == ""
    namen = {"CONTEXT": "Kontext", "ANALYSE": "Analyse", "SPEC": "Spezifikation", "APPROVED": "Freigegeben",
             "TDD-RED": "Tests", "IMPLEMENT": "Umsetzung", "ADVERSARY": "Gegenprüfung", "VALIDATE": "Abnahme",
             "SHIP": "Auslieferung", "DEPLOY": "Deploy", "NEU": "NEU"}
    for step, text in namen.items():
        assert karte("t1", turn="claude", step=step, phase="2/8")["schritt"] == text + " 2/8"
    assert karte("t1")["schritt"] == "fertig"
    for kaputt in ("9/8", "0/8", "x", ""):
        assert karte("t1", turn="claude", step="SPEC", phase=kaputt)["phase"] == 0


@braucht_node
def test_helfer_zaehlt_zur_elternsitzung():
    eltern = sitzung("t1", turn="wartet", ticket="5")
    erg = gruppen(eltern, sitzung("t2", "working", parent="t1"), sitzung("t3", "blocked", parent="t2"))
    assert [(g["label"], [k["address"] for k in g["karten"]]) for g in erg] == [("Du bist dran", ["t1"])]
    assert erg[0]["karten"][0]["zusatz"] == "Rückfrage"
    erg = gruppen(eltern, sitzung("t2", "working", parent="t1"))
    assert erg[0]["label"] == "Claude arbeitet"
    # eigener Arbeitsstand oder nicht gelistete Eltern: eigene Karte
    erg = gruppen(eltern, sitzung("t2", "working", parent="t1", turn="claude"), sitzung("t3", parent="t99"))
    assert sorted(k["address"] for g in erg for k in g["karten"]) == ["t1", "t2", "t3"]
    # Ring aus Eltern darf nicht haengen
    assert gruppen(sitzung("t1", parent="t2"), sitzung("t2", parent="t1")) is not None


@braucht_node
def test_titel_projekt_dauer():
    k = karte("t1", turn="du", ticket="214", name="#214 Bon teilen")
    assert (k["nr"], k["titel"], k["projekt"]) == ("214", "Bon teilen", "kassenbuch")
    assert karte("t1", turn="du", ticket="21", name="#214 Bon teilen")["titel"] == "#214 Bon teilen"
    assert karte("t1", name="#214 Bon teilen")["titel"] == "#214 Bon teilen"

    raum = {"id": "s", "name": "kassenbuch", "named": False, "tabs": [{"id": "tab-t1", "name": "Suche", "named": True}]}
    agent, terminal = sitzung("t1")
    assert gruppen((agent, terminal), spaces=[raum])[0]["karten"][0]["titel"] == "Suche"
    assert gruppen((dict(agent, pane_name="Fenster"), terminal), spaces=[raum])[0]["karten"][0]["titel"] == "Fenster"
    assert gruppen((dict(agent, space_name=""), terminal))[0]["karten"][0]["titel"] == "Titel"

    for pfad, name in ((HOME + "/Dev/wetter/.claude/worktrees/issue-5", "wetter"), (HOME, "~"), (HOME + "/a/", "a"),
                       ("C:\\Dev\\wetter", "wetter"), (None, "")):
        assert karte("t1", cwd=pfad)["projekt"] == name
    for minuten, text in ((0, "<1m"), (12, "12m"), (185, "3h"), (2 * 1440 + 5, "2d"), (None, "")):
        assert karte("t1", seit=minuten)["dauer"] == text


# --- Mod ----------------------------------------------------------------------

def test_mod_ohne_verbotene_aufrufe_und_check_gruen(tmp_path):
    quelle = "".join((MOD / n).read_text(encoding="utf-8") for n in ("main.js", "modell.js"))
    assert not re.search(r"\b(setAgentOrder|hc|exec|writeTextFile|fetch|setShared)\b", quelle)
    assert re.findall(r'\brun\("([^"]+)"', quelle) == ["pane.focus"]
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle), "Farben nur aus theme()"
    assert json.loads((MOD / "mod.json").read_text(encoding="utf-8")) == {"place": "none"}
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    # auf einer Kopie: `check` legt Typdateien in den geprueften Ordner
    kopie = shutil.copytree(MOD, tmp_path / "openspec-tickets")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


# --- Skript -------------------------------------------------------------------

STUB = """#!{python}
import json, os, pathlib, sys
home = pathlib.Path(os.environ["HERDR_APP_HOME"]); args = sys.argv[1:]
with open(home / "aufrufe.log", "a") as f: f.write(" ".join(args) + "\\n")
gezeigt = home / "gezeigt.txt"
if args[0] == "check": sys.exit(1 if os.environ.get("STUB_CHECK") == "fehler" else 0)
if os.environ.get("STUB_APP") == "aus": sys.exit("no window")
if args[0] == "status": print(json.dumps({{"layout": gezeigt.read_text()}}))
if args[:2] == ["do", "layout.switch"]: gezeigt.write_text(json.loads(args[2])["name"]); print("{{}}")
"""

MAIN = {"id": "root", "type": "row", "titlebar": "none",
        "options": {"pane_gaps": {"kind": "choice", "default": "off",
                                  "choices": [{"value": "off"}, {"value": "4"}]},
                    "helpers": {"kind": "choice", "default": "show", "choices": [{"value": "show"}]}},
        "children": [{"id": "sidebar", "type": "column", "children": []},
                     {"id": "work", "type": "column", "children": []}]}


@pytest.fixture
def app(tmp_path, monkeypatch):
    home = tmp_path / "app"
    for ordner in ("layouts", "mods/sheet-side"):
        (home / ordner).mkdir(parents=True)
    (home / "layouts/main.json").write_text(json.dumps(MAIN))
    (home / "settings.json").write_text(json.dumps(
        {"layouts": {"main": {"pane_gaps": "4", "helpers": "gibtsnicht", "weg": "x"}}, "zoom": 1.1}))
    (home / "gezeigt.txt").write_text("terminals")
    binordner = tmp_path / "bin"
    binordner.mkdir()
    stub = binordner / "herdr-app"
    stub.write_text(STUB.format(python=sys.executable))
    stub.chmod(0o755)
    monkeypatch.setenv("HERDR_APP_HOME", str(home))
    monkeypatch.setenv("PATH", f"{binordner}{os.pathsep}{os.environ['PATH']}")
    return home


def skript(befehl):
    return subprocess.run([sys.executable, str(SKRIPT), befehl], capture_output=True, text=True, timeout=60)


def stand(home):
    """Alle Dateien samt Inhalt, ohne das Protokoll des Stubs."""
    return {str(p.relative_to(home)): p.read_bytes() for p in sorted(home.rglob("*"))
            if p.is_file() and p.name != "aufrufe.log"}


def test_einrichten_leitet_ab_und_laesst_original_unberuehrt(app):
    vorher = stand(app)
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stderr
    nachher = stand(app)
    for name in ("layouts/main.json", "settings.json"):
        assert nachher[name] == vorher[name]
    layout = json.loads(nachher["layouts/openspec.json"])
    assert layout["title"] == "OpenSpec"
    spalte = layout["children"].pop()
    assert spalte == {"id": "openspec-tickets", "type": "block", "size": {"px": 268}, "min": 200, "max": 420,
                      "content": {"mod": "openspec-tickets"}}
    assert layout["children"] == MAIN["children"]
    assert layout["options"]["pane_gaps"]["default"] == "4"
    assert layout["options"]["helpers"]["default"] == "show", "ungueltige Wahl darf das Layout nicht brechen"
    for datei in ("main.js", "modell.js", "mod.json"):
        assert nachher[f"mods/openspec-tickets/{datei}"] == (MOD / datei).read_bytes()
    assert (app / "gezeigt.txt").read_text() == "openspec"
    assert "eingerichtet: ja" in skript("status").stdout


def test_skript_dirigent_schreibt_behaelt_und_standard(app):
    """Dirigent-Ort im Merker (#1118): seit #1618 der Pfad der Rechnerliste; kein lagebild.js im Mod-Ordner."""
    def einrichten(*args):
        lauf = subprocess.run([sys.executable, str(SKRIPT), "einrichten", *args],
                              capture_output=True, text=True, timeout=60)
        assert lauf.returncode == 0, lauf.stderr
        return json.loads((app / "mods/openspec-tickets/installation.json").read_text())["dirigent"]

    eigen = einrichten()
    assert eigen == {"rechner": None, "pfad": ".openspec/dirigent/rechner.json"}
    fern = einrichten("--dirigent", "testrechner")
    assert fern == {"rechner": "testrechner", "pfad": ".openspec/dirigent/rechner.json"}
    assert einrichten() == fern, "frueherer Wert bleibt"
    assert "mods/openspec-tickets/lagebild.js" not in stand(app)


def test_einrichten_ohne_laufende_app(app, monkeypatch):
    monkeypatch.setenv("STUB_APP", "aus")
    lauf = skript("einrichten")
    assert lauf.returncode == 0, lauf.stderr
    assert (app / "layouts/openspec.json").exists()
    assert "läuft nicht" in lauf.stdout
    assert (app / "gezeigt.txt").read_text() == "terminals"


@pytest.mark.parametrize("fall", ["fremdes_layout", "fremder_mod", "main_fehlt", "main_kaputt", "main_spalte",
                                  "block_schon_da"])
def test_fremdes_und_ungueltiges_main_json(app, fall):
    main = app / "layouts/main.json"
    if fall == "fremdes_layout":
        (app / "layouts/openspec.json").write_text("{}")
    elif fall == "fremder_mod":
        (app / "mods/openspec-tickets").mkdir()
        (app / "mods/openspec-tickets/main.js").write_text("// eigenes")
    elif fall == "main_fehlt":
        main.unlink()
    elif fall == "main_kaputt":
        main.write_text("{")
    elif fall == "main_spalte":
        main.write_text(json.dumps(dict(MAIN, type="column")))
    else:
        main.write_text(json.dumps(dict(MAIN, children=[{"id": "openspec-tickets", "type": "block"}])))
    vorher = stand(app)
    lauf = skript("einrichten")
    assert lauf.returncode == 1
    assert lauf.stderr.strip() and "Traceback" not in lauf.stderr
    assert stand(app) == vorher
    if fall.startswith("fremde"):
        assert skript("entfernen").returncode == 0
        assert stand(app) == vorher


def test_fehlgeschlagener_check_stellt_wieder_her(app, monkeypatch):
    monkeypatch.setenv("STUB_CHECK", "fehler")
    vorher = stand(app)
    assert skript("einrichten").returncode == 1
    assert stand(app) == vorher
    assert not (app / "mods/openspec-tickets").exists()
    monkeypatch.delenv("STUB_CHECK")
    assert skript("einrichten").returncode == 0
    (app / "mods/openspec-tickets/main.js").write_text("// alter Stand")
    vorher = stand(app)
    monkeypatch.setenv("STUB_CHECK", "fehler")
    assert skript("einrichten").returncode == 1
    assert stand(app) == vorher


def test_erneutes_einrichten_schont_geaendertes_layout(app):
    assert skript("einrichten").returncode == 0
    # unveraendert: folgt dem neuen main.json
    (app / "layouts/main.json").write_text(json.dumps(dict(MAIN, background="chrome")))
    assert skript("einrichten").returncode == 0
    layout = app / "layouts/openspec.json"
    assert json.loads(layout.read_text())["background"] == "chrome"
    # von Hand geaendert: bleibt, der Mod wird trotzdem erneuert
    eigenes = json.dumps(dict(json.loads(layout.read_text()), background="canvas"))
    layout.write_text(eigenes)
    (app / "mods/openspec-tickets/main.js").write_text("// alter Stand")
    for _ in range(2):
        lauf = skript("einrichten")
        assert lauf.returncode == 0
        assert "von Hand geändert" in lauf.stdout
        assert layout.read_text() == eigenes
    assert (app / "mods/openspec-tickets/main.js").read_bytes() == (MOD / "main.js").read_bytes()
    # das vor dem ersten Einrichten gezeigte Layout bleibt gemerkt
    assert skript("entfernen").returncode == 0
    assert (app / "gezeigt.txt").read_text() == "terminals"


def test_entfernen_stellt_ausgangszustand_her(app):
    vorher = stand(app)
    assert skript("einrichten").returncode == 0
    for _ in range(2):
        lauf = skript("entfernen")
        assert lauf.returncode == 0, lauf.stderr
        assert stand(app) == vorher
    assert not (app / "mods/openspec-tickets").exists()
    assert "eingerichtet: nein" in skript("status").stdout
