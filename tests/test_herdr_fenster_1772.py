"""Prüffenster für die Herdr-App (#1772) und der erste damit gefundene Fehler: der Bild-Mod nutzte
`TextEncoder`, den es in der JS-Umgebung der App nicht gibt; unter node fiel das nie auf."""
import base64
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKRIPT = ROOT / "scripts" / "herdr_fenster.py"
MOD = ROOT / "core" / "herdr-app" / "openspec-bild" / "bild.js"
NODE = shutil.which("node")


@pytest.fixture
def hf():
    spec = importlib.util.spec_from_file_location("herdr_fenster", SKRIPT)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def fnv1a(text):
    h = 0x811C9DC5
    for byte in text.encode("utf-8"):
        h = ((h ^ byte) * 0x01000193) & 0xFFFFFFFF
    return f"{h:08x}"


@pytest.mark.skipif(NODE is None, reason="node fehlt")
@pytest.mark.parametrize("pfad", ["/tmp/bild1.png", "/tmp/Büro 100% 📷.png"])
def test_bild_kopieren_ohne_textencoder(pfad):
    quelle = "data:text/javascript;base64," + base64.b64encode(MOD.read_bytes()).decode()
    code = (f"import {{ kopiere }} from {json.dumps(quelle)}; delete globalThis.TextEncoder;"
            "const exec = async () => ({ code: 0, stdout: '4 3\\n' });"
            f"console.log((await kopiere({json.dumps(pfad)}, {{ exec, ordner: '/o' }})).pfad);")
    lauf = subprocess.run([NODE, "--input-type=module", "-e", code], capture_output=True, text=True, timeout=30)
    assert lauf.returncode == 0, lauf.stderr
    assert lauf.stdout.startswith(f"/o/{fnv1a(pfad)}-")


def test_spielen_nie_auf_dem_mac(hf, monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setenv("DISPLAY", ":99")
    monkeypatch.setattr(hf.subprocess, "Popen", lambda *a, **k: pytest.fail("App gestartet"))
    with pytest.raises(SystemExit, match="nie auf einem Mac"):
        hf.spielen(tmp_path / "s.txt", tmp_path / "z")


def test_rote_pruefung_bricht_ab(hf, monkeypatch):
    monkeypatch.setattr(hf, "PRUEFFRIST", 0)
    hf.pruefe("true")
    with pytest.raises(RuntimeError, match="PRÜFUNG ROT: false"):
        hf.pruefe("false")
    with pytest.raises(RuntimeError, match="PRÜFUNG ROT"):
        hf.pruefe("false | true")  # ein Fehler vorn in der Kette zählt


def test_klick_laesst_gehaltene_taste_auch_bei_fehler_los(hf, monkeypatch):
    befehle = []

    def lauf(befehl, pruefen=True):
        befehle.append(befehl[1:])
        if befehl[1] == "click":
            raise RuntimeError("kaputt")

    monkeypatch.setattr(hf, "lauf", lauf)
    monkeypatch.setattr(hf.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        hf.klick("super 10 20")
    assert befehle == [["mousemove", "10", "20"], ["keydown", "super"], ["click", "1"], ["keyup", "super"]]


def test_unbekannter_schritt_ist_ein_fehler(hf, tmp_path):
    with pytest.raises(RuntimeError, match="Unbekannter Schritt: klik"):
        hf.schritt("klik 1 2", tmp_path)


@pytest.fixture
def repo(hf, monkeypatch):
    antworten = {("git", "rev-parse", "--show-toplevel"): str(ROOT), ("git", "branch", "--show-current"): "z",
                 ("git", "status", "--porcelain"): "", ("git", "rev-parse", "HEAD"): "abc",
                 ("git", "ls-remote", "origin", "refs/heads/z"): "abc\trefs/heads/z"}

    def hole(*befehl):
        if befehl[:2] == ("gh", "api"):
            pytest.fail("Lauf gestartet")
        return antworten[befehl]

    monkeypatch.setattr(hf, "hole", hole)
    return antworten


@pytest.mark.parametrize("befehl, antwort, meldung", [
    (("git", "status", "--porcelain"), " M x", "nicht gesicherte"),
    (("git", "ls-remote", "origin", "refs/heads/z"), "", "nicht gepusht"),
    (("git", "ls-remote", "origin", "refs/heads/z"), "alt\trefs/heads/z", "nicht gepusht"),
])
def test_starten_prueft_nie_einen_anderen_stand(hf, repo, befehl, antwort, meldung):
    repo[befehl] = antwort
    with pytest.raises(SystemExit, match=meldung):
        hf.starten(ROOT / "tests/herdr_fenster/probe.txt", Path("herdr-fenster"))


@pytest.mark.parametrize("rc", [0, 1])
def test_starten_meldet_rot_und_gruen(hf, repo, monkeypatch, tmp_path, capsys, rc):
    echt = hf.hole

    def hole(*befehl):
        if befehl[:2] == ("gh", "api"):
            assert "inputs[schritte]=tests/herdr_fenster/probe.txt" in befehl
            return '{"workflow_run_id": 7}'
        if befehl[:3] == ("gh", "run", "download"):
            (tmp_path / "7").mkdir()
            (tmp_path / "7" / "ablauf.log").write_text("PRÜFUNG OK: a\n+ egal\nFehler: b\n", encoding="utf-8")
            return ""
        return echt(*befehl)

    monkeypatch.setattr(hf, "hole", hole)
    monkeypatch.setattr(hf.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, rc))
    schritte = ROOT / "tests/herdr_fenster/probe.txt"
    if rc:
        with pytest.raises(SystemExit, match="ROT"):
            hf.starten(schritte, tmp_path)
    else:
        hf.starten(schritte, tmp_path)
    aus = capsys.readouterr().out
    assert "PRÜFUNG OK: a\nFehler: b" in aus and "egal" not in aus
    assert ("GRÜN" in aus) == (rc == 0)
