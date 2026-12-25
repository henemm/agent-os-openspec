"""#1599: Installer der Herdr-App schreiben keine Temp-Pfade in die echte Konfiguration.

AC-1: Ohne `HERDR_APP_HOME` und mit Skriptordner unter dem Temp-Verzeichnis bricht `einrichten` (Cockpit, Ticket-Spalte,
      Projekte) mit Meldung „Temp“ ab und ändert nichts.
AC-2: Mit `HERDR_APP_HOME` richtet `einrichten` auch aus einem Temp-Ordner ein; aus dem Repo ohne `HERDR_APP_HOME` wie bisher.
AC-3: Server-Symbol aus der Messung: `dirigent_messung.auswerten` liefert `system`, `dirigent_auslastung` reicht es je Rechner
      durch, `main.js` zeigt bei `linux` das Server-Symbol, sonst (auch ohne Messung) das Monitor-Symbol.
AC-6: `plugin_refresh.sync_cockpit()` richtet das Cockpit nach einem Plugin-Update aus der neuesten Version neu ein, nur wenn es
      schon eingerichtet ist; ohne Skript False, wirft nie.
Nur erfundene Daten; jeder Lauf mit isoliertem HOME und Attrappe für herdr-app.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "core/hooks"
sys.path.insert(0, str(HOOKS))

from test_herdr_app_cockpit_1229 import JETZT, braucht_node  # noqa: E402
from test_herdr_app_cockpit_1262 import r  # noqa: E402
from test_herdr_app_cockpit_1371 import alle, finde  # noqa: E402

SKRIPTE = {"cockpit": "herdr_app_cockpit.py", "ticket-spalte": "herdr_app_leiste.py", "projekte": "herdr_app_projekte.py"}
MERKER = {"cockpit": "mods/openspec-cockpit/installation.json", "ticket-spalte": "mods/openspec-tickets/installation.json",
          "projekte": "mods/openspec-projekte/installation.json"}


def teil(part, ident):
    return {"id": ident, "type": "block", "content": {"mod": "sheet-side", "props": {"part": part}}}


# Ausgangslayout, aus dem alle drei Installer ableiten können (sidebar/work für das Cockpit, spaces/agents für Projekte).
MAIN = {"id": "root", "type": "row", "titlebar": "none", "title": "Main",
        "children": [{"id": "sidebar", "type": "column", "size": {"px": 240}, "children": [
            teil("header", "sidebar-head"),
            {"id": "sidebar-lists", "type": "column", "children": [
                dict(teil("spaces", "spaces"), size={"weight": 1}), dict(teil("agents", "agents"), size={"weight": 2})]},
            teil("footer", "sidebar-foot")]},
            {"id": "work", "type": "column", "children": [{"id": "tabs", "type": "block"}]}]}

STUB = """#!{python}
import os, sys
open(os.environ["PROTOKOLL"], "a").write(" ".join(sys.argv[1:]) + "\\n")
print('{{"layout": "main"}}' if sys.argv[1:2] == ["status"] else "ok")
"""


@pytest.fixture(scope="module")
def temp_kopie(tmp_path_factory):
    """Kopie von scripts/ und core/ wie bei einem Prüf- oder Release-Lauf (unter dem Temp-Verzeichnis)."""
    ziel = tmp_path_factory.mktemp("release") / "plugin"
    weg = shutil.ignore_patterns("__pycache__", "node_modules")
    shutil.copytree(ROOT / "scripts", ziel / "scripts", ignore=weg)
    shutil.copytree(ROOT / "core", ziel / "core", ignore=weg)
    (ziel / ".claude-plugin").mkdir()
    shutil.copy(ROOT / ".claude-plugin/plugin.json", ziel / ".claude-plugin/plugin.json")
    return ziel


def unter_temp(pfad):
    p = os.path.realpath(pfad)
    wurzeln = {os.path.realpath(tempfile.gettempdir()), os.path.realpath("/tmp"), os.path.realpath("/var/folders")}
    return any(p == w or p.startswith(w + os.sep) for w in wurzeln)


@pytest.fixture
def umgebung(tmp_path):
    """Isoliertes HOME mit Ausgangslayout unter ~/.config/herdr-app, Attrappe herdr-app vorn im PATH, ohne HERDR_APP_HOME."""
    home, binaer = tmp_path / "home", tmp_path / "bin"
    app_home = home / ".config/herdr-app"
    (app_home / "layouts").mkdir(parents=True)
    (app_home / "layouts/main.json").write_text(json.dumps(MAIN), encoding="utf-8")
    binaer.mkdir()
    (binaer / "herdr-app").write_text(STUB.format(python=sys.executable), encoding="utf-8")
    (binaer / "herdr-app").chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k not in ("HERDR_APP_HOME", "PYTHONPATH")}
    env.update(HOME=str(home), PROTOKOLL=str(tmp_path / "protokoll"), PATH=f"{binaer}{os.pathsep}{os.environ['PATH']}")
    return {"home": home, "app_home": app_home, "env": env}


def lauf(skriptordner, art, env):
    return subprocess.run([sys.executable, str(Path(skriptordner) / "scripts" / SKRIPTE[art]), "einrichten"],
                          capture_output=True, text=True, env=env, timeout=120)


def stand(ordner):
    return {str(p.relative_to(ordner)): p.read_bytes() for p in sorted(ordner.rglob("*")) if p.is_file()}


# --- AC-1: aus einem Temp-Ordner ohne HERDR_APP_HOME verweigert ----------------------------------------------------------

@pytest.mark.parametrize("art", list(SKRIPTE))
def test_ac1_temp_kopie_ohne_herdr_app_home_verweigert(art, temp_kopie, umgebung):
    assert unter_temp(temp_kopie), f"Testannahme: Kopie liegt unter dem Temp-Verzeichnis ({temp_kopie})"
    vorher = stand(umgebung["home"])
    erg = lauf(temp_kopie, art, umgebung["env"])
    ausgabe = erg.stdout + erg.stderr
    assert erg.returncode != 0, f"{art}: einrichten aus Temp-Kopie ohne HERDR_APP_HOME lief durch: {ausgabe}"
    assert "Temp" in ausgabe, ausgabe
    assert stand(umgebung["home"]) == vorher, "Konfiguration im Home wurde verändert"
    assert not (umgebung["app_home"] / MERKER[art]).exists()


def test_ac1_cockpit_auch_mit_umgebogenem_tmpdir(temp_kopie, umgebung, tmp_path):
    """Temp-Ordner werden auch erkannt, wenn TMPDIR woanders hin zeigt (/tmp, /var/folders)."""
    real = os.path.realpath(temp_kopie)
    if not any(real.startswith(os.path.realpath(w) + os.sep) for w in ("/tmp", "/var/folders")):
        pytest.skip("pytest-Temp liegt weder unter /tmp noch unter /var/folders")
    anders = tmp_path / "anderes-tmp"
    anders.mkdir()
    env = dict(umgebung["env"], TMPDIR=str(anders))
    vorher = stand(umgebung["home"])
    erg = lauf(temp_kopie, "cockpit", env)
    assert erg.returncode != 0 and "Temp" in erg.stdout + erg.stderr, erg.stdout + erg.stderr
    assert stand(umgebung["home"]) == vorher


# --- AC-2: mit HERDR_APP_HOME weiter, aus dem Repo wie bisher ------------------------------------------------------------

@pytest.mark.parametrize("art", list(SKRIPTE))
def test_ac2_temp_kopie_mit_herdr_app_home_richtet_ein(art, temp_kopie, umgebung, tmp_path):
    isoliert = tmp_path / "isoliert"
    shutil.copytree(umgebung["app_home"], isoliert)
    env = dict(umgebung["env"], HERDR_APP_HOME=str(isoliert))
    erg = lauf(temp_kopie, art, env)
    assert erg.returncode == 0, erg.stdout + erg.stderr
    assert (isoliert / MERKER[art]).is_file()


def test_ac2_cockpit_merker_zeigt_in_die_kopie_wenn_isoliert(temp_kopie, umgebung, tmp_path):
    isoliert = tmp_path / "isoliert"
    shutil.copytree(umgebung["app_home"], isoliert)
    erg = lauf(temp_kopie, "cockpit", dict(umgebung["env"], HERDR_APP_HOME=str(isoliert)))
    assert erg.returncode == 0, erg.stdout + erg.stderr
    merker = json.loads((isoliert / MERKER["cockpit"]).read_text(encoding="utf-8"))
    assert merker["auslastung"] == str(temp_kopie / "core/hooks/dirigent_auslastung.py")


@pytest.mark.parametrize("art", list(SKRIPTE))
def test_ac2_aus_dem_repo_ohne_herdr_app_home_wie_bisher(art, umgebung):
    if unter_temp(ROOT):
        pytest.skip("Repo liegt selbst unter dem Temp-Verzeichnis")
    erg = lauf(ROOT, art, umgebung["env"])
    assert erg.returncode == 0, erg.stdout + erg.stderr
    assert (umgebung["app_home"] / MERKER[art]).is_file()
    if art == "cockpit":
        merker = json.loads((umgebung["app_home"] / MERKER[art]).read_text(encoding="utf-8"))
        assert merker["auslastung"] == str(ROOT / "core/hooks/dirigent_auslastung.py")


# --- AC-3: Rechnerart aus der Messung ------------------------------------------------------------------------------------

LINUX = ("system=linux\nMemTotal:       8000000 kB\nMemFree:         900000 kB\nMemAvailable:   4000000 kB\n"
         "loadavg=0.50 0.40 0.30 1/200 1234\nkerne=4\n")
MAC = "system=macos\nstufe=1\nkerne=12\nloadavg={ 1.50 1.20 1.00 }\n"


class TestAc3Messung:
    def test_auswerten_liefert_system_linux(self):
        import dirigent_messung as m
        erg = m.auswerten(LINUX)
        assert erg is not None and erg.get("system") == "linux", erg

    def test_auswerten_liefert_system_macos(self):
        import dirigent_messung as m
        erg = m.auswerten(MAC)
        assert erg is not None and erg.get("system") == "macos", erg

    def test_messen_reicht_system_je_rechner_weiter(self, monkeypatch):
        import dirigent_messung as m
        import dirigent_rechner
        monkeypatch.delenv("OPENSPEC_KAPAZITAET", raising=False)
        monkeypatch.setattr(dirigent_rechner, "eigener", lambda cfg: "Werkbank")
        cfg = {"Werkbank": {"plaetze": 2}, "neuer-knecht": {"plaetze": 3, "ssh": "knecht"}}
        erg = m.messen(cfg, lauf=lambda argv: MAC if argv[0] == "sh" else LINUX)
        assert erg["Werkbank"].get("system") == "macos" and erg["neuer-knecht"].get("system") == "linux", erg

    def test_auslastung_reicht_system_je_rechner_durch(self):
        import dirigent_auslastung as a
        cfg = {"neuer-knecht": {"plaetze": 3}, "Werkbank": {"plaetze": 2}}
        mess = {"neuer-knecht": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": 4, "system": "linux"},
                "Werkbank": {"erreichbar": True, "druck": "normal", "load": 1.0, "kerne": 8, "system": "macos"}}
        out = a.auslastung(cfg, mess)
        assert out["neuer-knecht"].get("system") == "linux", out
        assert out["Werkbank"].get("system") == "macos", out


# main.js `rechner()` über den Zeichenweg (Harness aus #1334/#1370); die Attrappe für svg() merkt sich den Bildpfad.
@pytest.fixture
def als_modul(tmp_path):
    """node vor 22 liest die kopierten .js nur mit "type": "module" als ES-Module."""
    (tmp_path / "package.json").write_text('{"type": "module"}', encoding="utf-8")


def zeichnen_mit_bildpfad(tmp_path, monkeypatch, messung):
    import test_herdr_app_cockpit_1334 as t1334
    import test_herdr_app_cockpit_1370 as t1370
    alt = 'svg = () => globalThis.__baum("svg")'
    neu = 'svg = p => { const b = globalThis.__baum("svg"); (b.__n.s ??= {}).pfad = String(p); return b; }'
    assert t1370.HARNESS.count(alt) == 1
    monkeypatch.setattr(t1334, "HARNESS", t1370.HARNESS.replace(alt, neu))
    k = {"auslastung": messung, "auslastungLetzter": {}, "auslastungZeit": JETZT - 5000}
    return t1334.zeichnen(tmp_path, s=[], t=[t1334.leitstand("45", projekt="garten")], gh=t1370.GH, k=k,
                          geteilt={"rechnerOffen": True})[0]


def symbol(bild, name):
    zeile = finde(bild["baum"], f"lw-ra-{name}")
    assert zeile, f"Tabellenzeile lw-ra-{name} fehlt"
    pfade = [n["s"].get("pfad", "") for n in alle(zeile, lambda n: n["name"] == "svg")]
    assert len(pfade) == 1, pfade
    return pfade[0].rsplit("/", 1)[-1]


@braucht_node
@pytest.mark.usefixtures("als_modul")
class TestAc3Symbol:
    MESSUNG = {"eigener": "Werkbank", "rechner": {
        "Werkbank": {**r(4), "system": "macos"},
        "neuer-knecht": {**r(2), "system": "linux"},  # neuer Server, Name ohne Codeänderung
        "rennwienix": r(4),                              # bekannter Name, aber ohne Rechnerart in der Messung
        "weg": r(3, erreichbar=False)}}                  # ohne Messung

    def test_linux_zeigt_server_symbol(self, tmp_path, monkeypatch):
        assert symbol(zeichnen_mit_bildpfad(tmp_path, monkeypatch, self.MESSUNG), "neuer-knecht") == "server.svg"

    def test_macos_zeigt_monitor_symbol(self, tmp_path, monkeypatch):
        assert symbol(zeichnen_mit_bildpfad(tmp_path, monkeypatch, self.MESSUNG), "Werkbank") == "monitor.svg"

    def test_nicht_nach_festem_namen(self, tmp_path, monkeypatch):
        assert symbol(zeichnen_mit_bildpfad(tmp_path, monkeypatch, self.MESSUNG), "rennwienix") == "monitor.svg"

    def test_ohne_messung_monitor_symbol(self, tmp_path, monkeypatch):
        assert symbol(zeichnen_mit_bildpfad(tmp_path, monkeypatch, self.MESSUNG), "weg") == "monitor.svg"


# --- AC-6: plugin_refresh.sync_cockpit -----------------------------------------------------------------------------------

HOOK = HOOKS / "plugin_refresh.py"


def laden(monkeypatch, home):
    monkeypatch.setenv("HOME", str(home))
    spec = importlib.util.spec_from_file_location("plugin_refresh_1599", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def installation(home, *eintraege):
    pfad = home / ".claude/plugins/installed_plugins.json"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(json.dumps({"plugins": {"agent-os-openspec@x": [
        {"scope": "user", "version": v, "installPath": str(root)} for root, v in eintraege]}}))


def stub_skript(root, marke, exitcode=0):
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "scripts/herdr_app_cockpit.py").write_text(
        "import sys, pathlib\n"
        f"pathlib.Path({str(marke)!r}).write_text(' '.join(sys.argv[1:]))\n"
        f"sys.exit({exitcode})\n")


def eingerichtet(app_home):
    merker = app_home / "mods/openspec-cockpit/installation.json"
    merker.parent.mkdir(parents=True, exist_ok=True)
    merker.write_text("{}")


class TestAc6SyncCockpit:
    def test_eingerichtet_ueber_herdr_app_home_laeuft_einrichten(self, tmp_path, monkeypatch):
        root, marke = tmp_path / "plugin", tmp_path / "marke"
        stub_skript(root, marke)
        installation(tmp_path, (root, "9.9.9"))
        monkeypatch.setenv("HERDR_APP_HOME", str(tmp_path / "app"))
        eingerichtet(tmp_path / "app")
        mod = laden(monkeypatch, tmp_path)
        assert mod.sync_cockpit() is True
        assert marke.read_text() == "einrichten"

    def test_eingerichtet_im_standardordner_laeuft_einrichten(self, tmp_path, monkeypatch):
        root, marke = tmp_path / "plugin", tmp_path / "marke"
        stub_skript(root, marke)
        installation(tmp_path, (root, "9.9.9"))
        monkeypatch.delenv("HERDR_APP_HOME", raising=False)
        eingerichtet(tmp_path / ".config/herdr-app")
        mod = laden(monkeypatch, tmp_path)
        assert mod.sync_cockpit() is True
        assert marke.read_text() == "einrichten"

    def test_neueste_version_wird_genommen(self, tmp_path, monkeypatch):
        alt, neu = tmp_path / "alt", tmp_path / "neu"
        stub_skript(alt, tmp_path / "marke-alt")
        stub_skript(neu, tmp_path / "marke-neu")
        installation(tmp_path, (neu, "9.10.0"), (alt, "9.9.0"))
        monkeypatch.setenv("HERDR_APP_HOME", str(tmp_path / "app"))
        eingerichtet(tmp_path / "app")
        mod = laden(monkeypatch, tmp_path)
        assert mod.sync_cockpit() is True
        assert (tmp_path / "marke-neu").read_text() == "einrichten" and not (tmp_path / "marke-alt").exists()

    def test_nicht_eingerichtet_laeuft_nicht(self, tmp_path, monkeypatch):
        root, marke = tmp_path / "plugin", tmp_path / "marke"
        stub_skript(root, marke)
        installation(tmp_path, (root, "9.9.9"))
        monkeypatch.setenv("HERDR_APP_HOME", str(tmp_path / "app"))
        (tmp_path / "app").mkdir()
        mod = laden(monkeypatch, tmp_path)
        assert mod.sync_cockpit() is not True
        assert not marke.exists()

    def test_ohne_skript_false(self, tmp_path, monkeypatch):
        installation(tmp_path, (tmp_path / "leer", "9.9.9"))
        monkeypatch.setenv("HERDR_APP_HOME", str(tmp_path / "app"))
        eingerichtet(tmp_path / "app")
        mod = laden(monkeypatch, tmp_path)
        assert mod.sync_cockpit() is False

    def test_wirft_nie(self, tmp_path, monkeypatch):
        monkeypatch.setenv("HERDR_APP_HOME", str(tmp_path / "app"))
        eingerichtet(tmp_path / "app")
        pfad = tmp_path / ".claude/plugins/installed_plugins.json"
        pfad.parent.mkdir(parents=True)
        pfad.write_text("{kaputt")
        mod = laden(monkeypatch, tmp_path)
        assert mod.sync_cockpit() is False
        root = tmp_path / "plugin"
        stub_skript(root, tmp_path / "marke", exitcode=1)  # Skript scheitert
        installation(tmp_path, (root, "9.9.9"))
        assert mod.sync_cockpit() is False

    def test_do_update_ruft_sync_cockpit_neben_sync_leitstand(self, tmp_path, monkeypatch):
        installation(tmp_path, (tmp_path / "plugin", "9.9.9"))
        mod = laden(monkeypatch, tmp_path)
        aufrufe = []
        monkeypatch.setattr(mod, "find_binary", lambda *a, **k: "/bin/true")
        monkeypatch.setattr(mod, "_call", lambda *a, **k: None)
        monkeypatch.setattr(mod, "sync_leitstand", lambda: aufrufe.append("leitstand") or True)
        monkeypatch.setattr(mod, "sync_cockpit", lambda: aufrufe.append("cockpit") or True, raising=False)
        mod.do_update({"prune_stale": False}, None)
        assert "leitstand" in aufrufe and "cockpit" in aufrufe, aufrufe
