"""#1771: Ein vertagter Beleg in `Benutzt:` zaehlt als fehlend; Oberflaeche braucht ein Bild."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))
import abschluss_zeilen  # noqa: E402
import config_loader  # noqa: E402

ROT = "Closes #5\n\nRot vorher: test_x -> assert 1 == 2\n"
BILD = "![Ansicht](https://github.com/o/r/blob/abc123/docs/artifacts/x/bild.png?raw=true)"
CODE = ("core/hooks/x.py",)
OBERFLAECHE = ("core/herdr-app/openspec-bild/bild.js",)
# Dateien aus PR #1706 (#1693), Wortlaut aus dem Abschlussstand am Issue.
PR_1706 = ("changes/1693-bilder-gross.md", "core/herdr-app/openspec-bild/bild.js",
           "core/herdr-app/openspec-bild/main.js", "core/herdr-app/openspec-bild/mod.json",
           "docs/bedienung.md", "scripts/herdr_app_bild.py",
           "tests/test_herdr_app_bilder_sitzung_1693.py")


@pytest.fixture
def frage(monkeypatch, tmp_path):
    def go(benutzt, files=CODE, config=""):
        (tmp_path / "openspec.yaml").write_text(config)
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
        config_loader.find_project_root.cache_clear()
        config_loader.load_config.cache_clear()
        view = {"body": ROT + benutzt, "changedFiles": len(files),
                "files": [{"path": p} for p in files]}
        return abschluss_zeilen.hindernis(
            "7", lambda *a: subprocess.CompletedProcess([], 0, json.dumps(view), ""))
    yield go
    config_loader.find_project_root.cache_clear()
    config_loader.load_config.cache_clear()


def test_fall_1693_wird_angehalten(frage):
    text = ('Benutzt: `herdr-app check` -> "check passed" auf beiden Macs.\n'
            "AC-9 (Sichtbeleg am Fenster) bleibt ausstehend.")
    meldung = frage(text, files=PR_1706)
    assert meldung and "vertagt" in meldung and "ausstehend" in meldung


@pytest.mark.parametrize("text", [
    "Benutzt: Fensterbeleg ausstehend",
    "Benutzt: Beleg noch offen",
    "Benutzt: offen",
    "**Benutzt:** folgt",
    "Benutzt: echter Lauf in der Herdr-App folgt nach der Veröffentlichung als Kommentar",
    "Benutzt: Bild wird später nachgereicht",
    "Benutzt: Aufnahme nach der Auslieferung",
    "Benutzt: beim ersten Einsatz im Betrieb",
    "Benutzt: entfällt, weil iMac gesperrt",
    "Benutzt: entfällt, weil der Bildschirm gesperrt ist",
    "Benutzt: am Fenster nicht geprüft",
    "Benutzt: noch nicht belegt",
    "Benutzt: Bild steht noch aus",
    "Benutzt: TBD",
    "Benutzt: Probelauf mit `--trocken`. Die echte Zustellung zeigt erst der 31.12.",
    f"Benutzt: {BILD}\nTastenkürzel ausstehend.",
])
def test_vertagter_beleg_zaehlt_als_fehlend(frage, text):
    meldung = frage(text)
    assert meldung and "vertagt" in meldung and "Benutzt" in meldung


@pytest.mark.parametrize("text", [
    "Benutzt: Dialog ist offen, Liste zeigt 3 Einträge, Lauf 10:00 MEZ",
    "Benutzt: offene Issues gelistet, 12 Zeilen",
    "Benutzt: echter Lauf 10:27 MEZ, bash_gate: Befehl gesperrt, exit 2",
    "Benutzt: Lauf 10:00 MEZ, 5 Sekunden später kam die Meldung",
    "Benutzt: Lauf 10:00 MEZ, Antwort war `Fensterbeleg ausstehend`",
    "Benutzt: Lauf 10:00 MEZ mit dem Text „folgt später“ wird angehalten",
    "Benutzt: entfällt, weil reiner Umbau",
    "Benutzt: Lauf 10:00 MEZ\n\nHinweis: Teil 2 folgt in #9.",
    "Benutzt: `ship.py --merge squash` -> MERGED=no, Lauf 10:00 MEZ",
])
def test_kein_fehlalarm(frage, text):
    assert frage(text) is None


@pytest.mark.parametrize("text", [
    "Benutzt: entfällt, weil reiner Umbau",
    "Benutzt: herdr-app check grün, Lauf 10:00 MEZ",
])
def test_oberflaeche_ohne_bild_wird_angehalten(frage, text):
    meldung = frage(text, files=OBERFLAECHE)
    assert meldung and "Bild" in meldung and "bild.js" in meldung


@pytest.mark.parametrize("beleg", [
    BILD,
    "Aufzeichnung https://github.com/o/r/blob/abc/x/lauf.mp4?raw=true",
    "Klick im Fenster:\n\n![a](https://github.com/user-attachments/assets/1234)",
    '<img src="https://github.com/user-attachments/assets/1234" width="400">',
])
def test_oberflaeche_mit_bild_laeuft(frage, beleg):
    assert frage(f"Benutzt: {beleg}", files=OBERFLAECHE) is None


@pytest.mark.parametrize("datei, braucht_bild", [
    ("src/pages/index.html", True), ("web/App.tsx", True), ("App/Views/Liste.swift", True),
    ("App/SettingsView.swift", True), ("static/site.css", True),
    ("web/App.test.tsx", False), ("AppTests/ListeViewTests.swift", False),
    ("tests/fixtures/a.html", False), ("src/model.py", False),
])
def test_vorgabe_fuer_oberflaechen_dateien(frage, datei, braucht_bild):
    assert bool(frage("Benutzt: Lauf 10:00 MEZ", files=(datei,))) is braucht_bild


@pytest.mark.parametrize("config, files, haelt", [
    ("abschluss_zeilen: {oberflaeche: ['ui/*']}\n", ("ui/a.py",), True),
    ("abschluss_zeilen: {oberflaeche: ['ui/*']}\n", OBERFLAECHE, False),
    ("abschluss_zeilen: {oberflaeche: []}\n", OBERFLAECHE, False),
])
def test_oberflaeche_je_projekt_einstellbar(frage, config, files, haelt):
    assert bool(frage("Benutzt: Lauf 10:00 MEZ", files=files, config=config)) is haelt


def test_abschalter_gilt_auch_hier(frage):
    assert frage("Benutzt: ausstehend", files=OBERFLAECHE,
                 config="abschluss_zeilen: false\n") is None
