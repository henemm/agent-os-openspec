"""Leitstand-Rolle (#1208): reine Funktionen ueber node, Rolle, Installation in Wegwerf-HOME."""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "core" / "herdr-app" / "openspec-leitstand"
ROLLE = ROOT / "core" / "agents" / "leitstand.md"
SKRIPT = ROOT / "scripts" / "herdr_app_leitstand.py"
NODE = shutil.which("node")
braucht_node = pytest.mark.skipif(NODE is None, reason="node fehlt")
REPO = "agent-os-openspec"

# erfundene Rechner und Ordner (AC-1): iMac fest, MacBook Air mobil, Knecht fest
RECHNER = {
    "iMac": {"plaetze": 3, "zugang": "lokal",
             "ordner": {REPO: "~/Developer/agent-os-openspec", "kassenbuch": "~/Developer/kassenbuch"}},
    "MacBook Air": {"plaetze": 2, "ssh": "air", "mobil": True,
                    "ordner": {"nur-unterwegs": "~/code/nur-unterwegs", REPO: "~/code/agent-os-openspec"}},
    "Knecht": {"plaetze": 2, "ssh": "knecht", "ordner": {"kassenbuch": "~/srv/kassenbuch", "wetter": "~/srv/wetter"}},
    "Altgeraet": {"plaetze": 0, "ssh": "alt"},
}
ROLLEN_JSON = json.dumps({"leitstand": {"description": "Leitstand", "prompt": "Steuere.", "tools": ["Read"]}})


def js(ausdruck, **e):
    """Wertet `ausdruck` hinter dem Quelltext von leitstand.js aus; Eingaben liegen in `e`."""
    code = ((MOD / "leitstand.js").read_text(encoding="utf-8")
            + "\nimport fs from 'node:fs'; const e = JSON.parse(fs.readFileSync(0, 'utf8'));"
              f"console.log(JSON.stringify((() => {{ {ausdruck} }})() ?? null));")
    lauf = subprocess.run([NODE, "--input-type=module", "-e", code], input=json.dumps(e),
                          capture_output=True, text=True, timeout=30)
    assert lauf.returncode == 0, lauf.stderr
    return json.loads(lauf.stdout)


def auswahl(inhalt, maschinen=None, rolle=ROLLEN_JSON):
    return js("return auswahl(liesRechner(e.inhalt), e.maschinen, e.rolle);",
              inhalt=inhalt, maschinen=maschinen, rolle=rolle)


# --- AC-1: Projektliste und Ort ---------------------------------------------------

@braucht_node
def test_ac1_projektliste_einmal_alphabetisch_mit_festem_ort():
    a = auswahl(json.dumps(RECHNER))
    assert a["hinweis"] == ""
    repos = [p["repo"] for p in a["projekte"]]
    assert repos == sorted(set(repos)) == [REPO, "kassenbuch", "wetter"]
    ort = a["projekte"][0]
    assert ort["rechner"] == "iMac" and ort["ordner"] == "~/Developer/agent-os-openspec"
    assert "nur-unterwegs" not in repos, "nur auf mobilem Rechner: kein Ort"
    kassenbuch = a["projekte"][1]
    assert kassenbuch["rechner"] == "iMac", "erster fester Rechner in Dateireihenfolge"
    wetter = a["projekte"][2]
    assert wetter["rechner"] == "Knecht" and wetter["maschine"] == "knecht", "Maschine aus ssh"


@braucht_node
def test_ac1_maschine_aus_installation_vor_ssh_und_name():
    a = auswahl(json.dumps(RECHNER), maschinen={"iMac": "", "Knecht": "rechenknecht"})
    nach_repo = {p["repo"]: p["maschine"] for p in a["projekte"]}
    assert nach_repo == {REPO: "", "kassenbuch": "", "wetter": "rechenknecht"}
    ohne = {p["repo"]: p["maschine"] for p in auswahl(json.dumps(RECHNER))["projekte"]}
    assert ohne[REPO] == "iMac", "ohne Eintrag und ohne ssh: der Rechnername"


# --- AC-2: Startbefehl ----------------------------------------------------------

@braucht_node
def test_ac2_startbefehl_neuer_bereich_auf_dem_imac():
    befehl = js("const p = projekte(e.rechner, {}).find(p => p.repo === e.repo);"
                "return starten(e.spaces, p, e.rolle);",
                rechner=RECHNER, repo=REPO, spaces=[{"id": "s1", "name": "kassenbuch"}], rolle=ROLLEN_JSON)
    assert befehl["command"] == "space.new"
    args = befehl["args"]
    assert args["name"] == f"Leitstand {REPO}"
    assert args["machine"] == "iMac" and args["folder"] == "~/Developer/agent-os-openspec"
    assert args["argv"] == ["claude", "--agents", ROLLEN_JSON, "--agent", "leitstand"]
    assert REPO in args["task"]
    assert set(args) <= {"name", "folder", "tab", "argv", "task", "machine", "focus"}, "nur space.new-Argumente"


# --- AC-3: Doppelstart ----------------------------------------------------------

@braucht_node
def test_ac3_vorhandener_leitstand_wird_gezeigt_statt_neu_gestartet():
    spaces = [{"id": "s1", "name": "kassenbuch"}, {"id": "s7", "name": f"Leitstand {REPO}"}]
    befehl = js("const p = projekte(e.rechner, {}).find(p => p.repo === e.repo);"
                "return starten(e.spaces, p, e.rolle);", rechner=RECHNER, repo=REPO, spaces=spaces, rolle=ROLLEN_JSON)
    assert befehl == {"command": "space.select", "args": {"id": "s7"}}
    anderer = js("const p = projekte(e.rechner, {}).find(p => p.repo === 'kassenbuch');"
                 "return starten(e.spaces, p, e.rolle).command;", rechner=RECHNER, spaces=spaces, rolle=ROLLEN_JSON)
    assert anderer == "space.new", "Leitstand eines anderen Projekts zählt nicht"


# --- AC-8: fehlende oder unlesbare Rechnerliste -----------------------------------

@braucht_node
@pytest.mark.parametrize("inhalt", [None, "{kaputt", "[1, 2]", "{}"], ids=["fehlt", "kaputt", "liste", "leer"])
def test_ac8_hinweis_statt_leerer_liste(inhalt):
    a = auswahl(inhalt)
    assert a["projekte"] == []
    assert len(a["hinweis"]) > 20 and "rechner" in a["hinweis"].lower()
    assert not re.search(r"JSON|null|undefined|Error", a["hinweis"]), "Alltagssprache"


@braucht_node
def test_ac8_ohne_rolle_startet_nichts():
    a = auswahl(json.dumps(RECHNER), rolle=None)
    assert a["hinweis"] and a["projekte"]
    assert js("return starten([], projekte(e.rechner, {})[0], null);", rechner=RECHNER) is None
    assert js("return rolleAus(e.t);", t="{kaputt") is None
    assert js("return rolleAus(e.t);", t=json.dumps({"anders": {}})) is None
    assert json.loads(js("return rolleAus(e.t);", t=ROLLEN_JSON)) == json.loads(ROLLEN_JSON)


# --- AC-6: Rolle ------------------------------------------------------------------

def _rolle():
    _, kopf, koerper = ROLLE.read_text(encoding="utf-8").split("---", 2)
    return yaml.safe_load(kopf), koerper


def test_ac6_rolle_ohne_schreibwerkzeuge_mit_pflichtinhalt():
    kopf, koerper = _rolle()
    assert kopf["name"] == "leitstand"
    assert kopf["tools"] and not {"Edit", "Write", "NotebookEdit", "MultiEdit"} & set(kopf["tools"])
    assert "Bash" in kopf["tools"], "Shell bleibt (#1156)"
    assert "sitzung-starten.sh --ort" in koerper
    assert "openspec.rolle=leitstand" in koerper and "openspec.projekt=<repo>" in koerper
    for wort in ("approved", "override"):  # go entfällt als Freigabe (#1491)
        assert f"`{wort}`" in koerper
    assert re.search(r"Keine Datei-Änderungen", koerper)


# --- Mod --------------------------------------------------------------------------

def test_mod_json_befehlssuche_oeffnet_projektauswahl():
    m = json.loads((MOD / "mod.json").read_text(encoding="utf-8"))
    assert m["place"] == "none" and m["overlay"]["kind"] == "dialog"
    assert {"title": "Neuer Leitstand", "command": "mod.open",
            "args": {"name": "openspec-leitstand"}}.items() <= m["palette"][0].items()
    quelle = (MOD / "main.js").read_text(encoding="utf-8") + (MOD / "leitstand.js").read_text(encoding="utf-8")
    assert not re.search(r"\b(exec|writeTextFile|fetch|setShared)\b", quelle)
    assert not re.search(r"#[0-9a-fA-F]{6}\b", quelle), "Farben nur aus theme()"


def test_mod_check_gruen(tmp_path):
    if shutil.which("herdr-app") is None:
        pytest.skip("herdr-app fehlt")
    kopie = shutil.copytree(MOD, tmp_path / "openspec-leitstand")
    lauf = subprocess.run(["herdr-app", "check", str(kopie)], capture_output=True, text=True, timeout=60)
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr


# --- AC-5: Installation -------------------------------------------------------------

@pytest.fixture
def heim(tmp_path):
    heim = tmp_path / "h"
    (heim / ".config/herdr-core/templates").mkdir(parents=True)
    (heim / ".config/herdr-core/templates/reviewer.md").write_text("---\nname: reviewer\n---\neigene\n")
    (heim / "app").mkdir()
    return heim


def _umgebung(heim):
    # kurzer Sitzungsname: der Socket-Pfad unter einem Wegwerf-HOME ist sonst zu lang fuer hc
    # Linux (#1245): hc legt Socket und Vorlagen nach XDG_* ab, nicht nach HOME; ohne eigene XDG-Ordner
    # fragt der Test den echten Kern des Rechners und sieht dessen (leere) Vorlagenliste.
    laufzeit = heim / "run"
    laufzeit.mkdir(mode=0o700, exist_ok=True)
    xdg = {"XDG_RUNTIME_DIR": str(laufzeit), "XDG_CONFIG_HOME": str(heim / ".config"),
           "XDG_DATA_HOME": str(heim / ".local/share"), "XDG_STATE_HOME": str(heim / ".local/state"),
           "XDG_CACHE_HOME": str(heim / ".cache")}
    return dict(os.environ, HOME=str(heim), HERDR_APP_HOME=str(heim / "app"), HC_SESSION="t", **xdg)


def einrichten(heim, *zusatz):
    return subprocess.run([sys.executable, str(SKRIPT), "einrichten", *zusatz], capture_output=True,
                          text=True, timeout=120, env=_umgebung(heim))


def test_ac5_installation_vorlage_rolle_und_mod(heim):
    lauf = einrichten(heim, "--dirigent", "werkbank", "--maschine", "iMac=")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    core = heim / ".config/herdr-core"
    agent = json.loads((core / "leitstand-agent.json").read_text(encoding="utf-8"))
    kopf, koerper = _rolle()
    assert set(agent) == {"leitstand"}
    r = agent["leitstand"]
    assert r["tools"] == kopf["tools"] and r["description"] == kopf["description"]
    assert r["prompt"] == koerper.strip()
    assert (core / "templates/reviewer.md").read_text() == "---\nname: reviewer\n---\neigene\n", "fremde Vorlage bleibt"
    mod = heim / "app/mods/openspec-leitstand"
    for name in ("leitstand.js", "main.js", "mod.json"):
        assert (mod / name).read_bytes() == (MOD / name).read_bytes()
    info = json.loads((mod / "installation.json").read_text(encoding="utf-8"))
    assert info["rechnerliste"]["rechner"] == "werkbank" and info["maschinen"] == {"iMac": ""}


@pytest.fixture
def kurzes_heim(heim):
    """hc prueft die Laenge seines Socket-Pfads unter HOME (macOS: hoechstens 103 Bytes); der
    pytest-Ordner ist zu lang, daher ein kurzer Wegwerf-Ordner mit demselben Inhalt."""
    kurz = Path(tempfile.mkdtemp(prefix="ls", dir="/tmp"))
    try:
        yield Path(shutil.copytree(heim, kurz / "h"))
    finally:
        if shutil.which("hc"):  # den für den Test gestarteten Wegwerf-Kern beenden (eigene Sitzung t, eigene XDG-Ordner)
            subprocess.run(["hc", "server", "stop"], capture_output=True, timeout=30, env=_umgebung(kurz / "h"))
        shutil.rmtree(kurz, ignore_errors=True)


def test_ac5_hc_templates_listet_leitstand_mit_gleicher_rolle(kurzes_heim):
    if shutil.which("hc") is None:
        pytest.skip("hc fehlt")
    heim = kurzes_heim
    assert einrichten(heim).returncode == 0
    lauf = subprocess.run(["hc", "templates", "--json"], capture_output=True, text=True, timeout=30, env=_umgebung(heim))
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    vorlagen = {v["name"]: v for v in json.loads(lauf.stdout)["templates"]}
    assert {"leitstand", "reviewer"} <= set(vorlagen)
    argv = shlex.split(vorlagen["leitstand"]["command"])
    assert argv[:2] == ["claude", "--agents"] and argv[3:] == ["--agent", "leitstand"]
    datei = (heim / ".config/herdr-core/leitstand-agent.json").read_text(encoding="utf-8")
    assert json.loads(argv[2]) == json.loads(datei), "Vorlage startet dieselbe Rolle wie der Knopf"


def test_ac5_erneut_einrichten_ueberschreibt_nur_leitstand(heim):
    vorlage = heim / ".config/herdr-core/templates/leitstand.md"
    assert einrichten(heim, "--dirigent", "werkbank").returncode == 0
    vorlage.write_text("veraltet")
    assert einrichten(heim).returncode == 0
    assert vorlage.read_text() != "veraltet"
    info = json.loads((heim / "app/mods/openspec-leitstand/installation.json").read_text(encoding="utf-8"))
    assert info["rechnerliste"]["rechner"] == "werkbank", "früherer Wert bleibt ohne Option"
    assert (heim / ".config/herdr-core/templates/reviewer.md").read_text().endswith("eigene\n")


def test_ac7_plus_knopf_in_projekte_oeffnet_dieselbe_projektauswahl():
    """Given die Leiste „Projekte“, When der +-Knopf geklickt wird, Then öffnet er mod.open openspec-leitstand
    (dieselbe Auswahl wie die Befehlssuche), ohne selbst zu starten oder Dateien zu schreiben."""
    quelle = (MOD.parent / "openspec-projekte" / "main.js").read_text(encoding="utf-8")
    assert re.search(r'run\(\s*"mod\.open"\s*,\s*\{\s*name:\s*"openspec-leitstand"\s*\}\s*\)', quelle)
    assert "on_click" in quelle.split("PLUS_PLATZ")[-1]
    assert not re.search(r"\b(exec|writeTextFile|fetch)\b", quelle)  # setShared erlaubt: Auswahl (#1210)


@braucht_node
def test_rechner_heisst_rennwienix_1545():
    """#1545: „Server“ ist nur der Schlüssel der Rechnerliste, die Auswahl zeigt „rennwienix“."""
    assert js("return [rechnerAnzeige('Server'), rechnerAnzeige('iMac')];") == ["rennwienix", "iMac"]
    quelle = (MOD / "main.js").read_text(encoding="utf-8")
    assert "rechnerAnzeige(p.rechner)" in quelle and "child(laeuft ? \"läuft schon\" : p.rechner)" not in quelle
    projekte = (ROOT / "core" / "herdr-app" / "openspec-projekte" / "modell.js").read_text(encoding="utf-8")
    assert 'rechner: rechnerAnzeige(vorsatz) || "hier"' in projekte
