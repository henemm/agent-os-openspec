"""Ticket-Spalte der Herdr-App, Randfaelle (#1127): Entfernen, Formfehler in den Einstellungen, Labels."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

# Helfer und Fixture aus dem Test zu #1117, ueber den Pfad geladen (unabhaengig von sys.path)
_spec = importlib.util.spec_from_file_location(
    "_ticketspalte_1117", Path(__file__).resolve().parent / "test_herdr_app_ticketspalte_1117.py")
_basis = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_basis)
SKRIPT, MAIN, braucht_node = _basis.SKRIPT, _basis.MAIN, _basis.braucht_node
skript, stand, karte = _basis.skript, _basis.stand, _basis.karte
app = _basis.app  # Fixture: Wegwerf-HERDR_APP_HOME mit Attrappe fuer herdr-app

MOD_DATEIEN = ("main.js", "modell.js", "lagebild.js", "mod.json")

# Startet das Skript mit Fehlerinjektion: der Merker kommt beim Auflisten zuerst, und jedes Loeschen
# einer Mod-Datei (ausser installation.json) schlaegt fehl. So bricht das Loeschen mittendrin ab.
STOERUNG = """
import os, runpy, sys
GESPERRT = set(sys.argv[2].split(","))
_scandir, _unlink = os.scandir, os.unlink

class _Liste:
    def __init__(self, it):
        with it:
            self._e = sorted(it, key=lambda e: e.name != "installation.json")
    def __iter__(self): return iter(self._e)
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def close(self): pass

def scandir(*a, **k): return _Liste(_scandir(*a, **k))

def unlink(pfad, *a, **k):
    if os.path.basename(os.fsdecode(pfad)) in GESPERRT:
        raise PermissionError(13, "gesperrt (Test)", os.fsdecode(pfad))
    return _unlink(pfad, *a, **k)

os.scandir, os.unlink, os.remove = scandir, unlink, unlink
sys.argv = [sys.argv[1], "entfernen"]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


# --- AC-1/AC-2: Entfernen -----------------------------------------------------

def test_ac1_abgebrochenes_entfernen_laesst_merker_und_zweiter_lauf_raeumt_auf(app):
    vorher = stand(app)
    assert skript("einrichten").returncode == 0
    merker = app / "mods/openspec-tickets/installation.json"
    assert merker.exists()
    gestoert = subprocess.run([sys.executable, "-c", STOERUNG, str(SKRIPT), ",".join(MOD_DATEIEN)],
                              capture_output=True, text=True, timeout=60)
    assert gestoert.returncode != 0, "die Stoerung muss das Loeschen abbrechen"
    assert merker.exists(), "installation.json muss zuletzt geloescht werden"
    lauf = skript("entfernen")
    assert lauf.returncode == 0, lauf.stderr
    assert "nicht eingerichtet" not in lauf.stdout, "zweiter Lauf darf nicht verweigern"
    assert not (app / "mods/openspec-tickets").exists()
    assert stand(app) == vorher


def test_ac2_symlink_als_mod_ordner_entfernt_nur_den_link(app, tmp_path):
    assert skript("einrichten").returncode == 0
    ordner = app / "mods/openspec-tickets"
    ziel = tmp_path / "ziel"
    ordner.rename(ziel)
    (ziel / "eigenes.txt").write_text("bleibt")
    ordner.symlink_to(ziel, target_is_directory=True)
    ziel_vorher = stand(ziel)
    lauf = skript("entfernen")
    assert lauf.returncode == 0, lauf.stderr
    assert "Traceback" not in lauf.stderr
    assert not ordner.is_symlink() and not ordner.exists(), "der Link muss weg sein"
    assert ziel.is_dir()
    assert stand(ziel) == ziel_vorher, "Ziel und Inhalt bleiben unveraendert"


# --- AC-3/AC-4: Formfehler ----------------------------------------------------

@pytest.mark.parametrize("settings", [
    {"layouts": ["main"]},
    {"layouts": {"main": "pane_gaps=4"}},
], ids=["layouts_liste", "main_text"])
def test_ac3_formfehler_in_settings_gilt_als_nicht_gesetzt(app, settings):
    (app / "settings.json").write_text(json.dumps(settings))
    lauf = skript("einrichten")
    assert "Traceback" not in lauf.stderr, lauf.stderr
    assert lauf.returncode == 0, lauf.stderr
    layout = json.loads((app / "layouts/openspec.json").read_text())
    assert layout["options"]["pane_gaps"]["default"] == "off"
    assert layout["options"]["helpers"]["default"] == "show"


@pytest.mark.parametrize("options", [
    [{"kind": "choice", "default": "off", "choices": [{"value": "off"}]}],
    {"pane_gaps": "off"},
    {"pane_gaps": ["off", "4"]},
    {"pane_gaps": 4},
], ids=["options_liste", "eintrag_text", "eintrag_liste", "eintrag_zahl"])
def test_ac4_options_formfehler_bricht_mit_meldung_ab(app, options):
    (app / "layouts/main.json").write_text(json.dumps(dict(MAIN, options=options)))
    vorher = stand(app)
    lauf = skript("einrichten")
    assert "Traceback" not in lauf.stderr, lauf.stderr
    assert lauf.returncode == 1
    assert "Fehler:" in lauf.stderr
    assert stand(app) == vorher


# --- AC-5/AC-6: Labels im Modell ----------------------------------------------

@braucht_node
@pytest.mark.parametrize("step", ["toString", "constructor", "__proto__", "hasOwnProperty", "valueOf"])
def test_ac5_step_aus_object_prototype_zeigt_rohtext(step):
    k = karte("t1", turn="claude", step=step)
    assert k["schritt"] == step


@braucht_node
@pytest.mark.parametrize("name", ["step", "turn", "ticket", "phase", "next"])
@pytest.mark.parametrize("wert", [5, {"a": 1}, [1, 2]], ids=["zahl", "objekt", "liste"])
def test_ac6_label_ohne_text_bricht_karte_nicht_ab(name, wert):
    labels = {"turn": "du", "step": "SPEC", "phase": "3/8", "ticket": "7", "next": "approved"}
    labels[name] = wert
    k = karte("t1", **labels)
    for feld in ("nr", "titel", "schritt", "zusatz", "projekt", "dauer"):
        assert isinstance(k[feld], str), f"{feld} muss Text sein: {k[feld]!r}"
    assert isinstance(k["phase"], int)
