"""Issue #1170: kein Test erreicht echte Rechner per ssh.

Testdateien entfernen fuer ihre Abschottung alle `OPENSPEC_`-Variablen (z. B.
`test_anzeige_auto_modus_1072.py::_isoliert`) und damit auch den Schalter
`OPENSPEC_LAGEBILD_VERTEILEN=0`; der Dirigent kopierte dann das Test-Lagebild per
ssh auf iMac, MacBook Pro und Air. Die zentrale Sperre in `conftest.py` legt fuer
den ganzen Lauf ein verweigerndes `ssh` vorn in den Suchpfad; den behalten auch
Tests, die ihre Umgebung neu bauen. Jeder abgefangene Aufruf steht in `ssh.log`
neben der Sperre.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"


def _sperre() -> Path:
    pfad = shutil.which("ssh")
    assert pfad, "kein ssh im Suchpfad"
    pfad = Path(pfad)
    assert (pfad.parent / "ssh.log").exists(), f"ssh im Suchpfad ist nicht die Testsperre: {pfad}"
    return pfad


def _zeilen(sperre: Path) -> list:
    return (sperre.parent / "ssh.log").read_text().splitlines()


def test_ssh_im_suchpfad_ist_die_sperre_und_verweigert():
    sperre = _sperre()
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "--", "imac", "true"],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 255
    assert "gesperrt" in r.stderr
    assert any("imac" in z for z in _zeilen(sperre))


def test_kindprozess_ohne_openspec_schalter_erreicht_nur_die_sperre(tmp_path):
    """Wie test_anzeige_auto_modus_1072: Umgebung ohne OPENSPEC_*, eigenes HOME."""
    sperre = _sperre()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_"))}
    env["HOME"] = str(tmp_path)
    code = "import subprocess,sys; sys.exit(subprocess.run(['ssh','--','mbp','true']).returncode)"
    r = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                       timeout=30)
    assert r.returncode == 255, r.stderr
    assert any("mbp" in z for z in _zeilen(sperre))


def test_lagebild_verteilen_ohne_schalter_landet_in_der_sperre(tmp_path, monkeypatch):
    """Der echte Fehlerweg: Schalter entfernt, `verteilen` ohne `lauf` -> nur die Sperre."""
    sperre = _sperre()
    for key in list(os.environ):
        if key.startswith("OPENSPEC_"):
            monkeypatch.delenv(key)
    ordner = tmp_path / "dirigent"
    from conftest import bisherige_rechner
    bisherige_rechner(ordner)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ordner))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.syspath_prepend(str(HOOKS))
    import dirigent_lagebild
    vorher = len(_zeilen(sperre))
    daten = {"zeitpunkt": 1.0, "vorhaben": [],
             "rechner": [{"name": n, "erreichbar": True}
                         for n in ("iMac", "MacBook Pro", "MacBook Air")]}
    dirigent_lagebild.verteilen(daten, 1.0)
    neu = _zeilen(sperre)[vorher:]
    assert any("lagebild" in z for z in neu), neu
    assert json.dumps(daten)  # Daten unveraendert serialisierbar
