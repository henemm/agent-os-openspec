"""#860: Subprozess-Timeouts der Tests mit einem Lastfaktor skalieren.

Die autouse-Fixture in tests/conftest.py multipliziert ein `timeout`, das ein
Aufrufer in tests/ an `subprocess.run`, `Popen.communicate` oder `Popen.wait`
uebergibt, mit `OPENSPEC_TEST_TIMEOUT_FACTOR` (Standard 4, `1` schaltet ab).
Aufrufer ausserhalb tests/ (geprueft er App-/Hook-Code) behalten ihre Grenze.

Alle Pruefungen laufen mit echten Kurzprozessen (`sleep 2` gegen Grenze 1 s),
ohne Wanduhr-Assertion: entscheidend ist allein, ob `TimeoutExpired` faellt.
"""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent


def _conftest():
    """Das von pytest geladene tests/conftest.py (liegt auf sys.path als `conftest`)."""
    mod = sys.modules.get("conftest")
    if mod is None or Path(getattr(mod, "__file__", "")).resolve().parent != TESTS_DIR:
        spec = importlib.util.spec_from_file_location("_conftest_860", TESTS_DIR / "conftest.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    return mod


# --- AC-1: Grenze waechst um den Faktor (Standard 4) -------------------------


def test_ac1_run_timeout_wird_skaliert(monkeypatch):
    monkeypatch.delenv("OPENSPEC_TEST_TIMEOUT_FACTOR", raising=False)
    # 1 s x 4 = 4 s > 2 s Laufzeit -> kein TimeoutExpired
    result = subprocess.run(["sleep", "2"], timeout=1)
    assert result.returncode == 0


def test_ac1_communicate_timeout_wird_skaliert(monkeypatch):
    monkeypatch.delenv("OPENSPEC_TEST_TIMEOUT_FACTOR", raising=False)
    proc = subprocess.Popen(["sleep", "2"], stdout=subprocess.PIPE)
    try:
        proc.communicate(timeout=1)
    finally:
        proc.kill()
        proc.wait()
    assert proc.returncode is not None


def test_ac1_wait_timeout_wird_skaliert(monkeypatch):
    monkeypatch.delenv("OPENSPEC_TEST_TIMEOUT_FACTOR", raising=False)
    proc = subprocess.Popen(["sleep", "2"])
    try:
        rc = proc.wait(timeout=1)
    finally:
        proc.kill()
        proc.wait()
    assert rc == 0


def test_ac1_timeout_none_und_fehlend_bleiben_unveraendert(monkeypatch):
    monkeypatch.delenv("OPENSPEC_TEST_TIMEOUT_FACTOR", raising=False)
    assert subprocess.run(["true"], timeout=None).returncode == 0
    assert subprocess.run(["true"]).returncode == 0
    proc = subprocess.Popen(["true"])
    assert proc.wait(timeout=None) == 0
    proc = subprocess.Popen(["true"], stdout=subprocess.PIPE)
    proc.communicate()
    assert proc.returncode == 0


# --- AC-2: Schalter OPENSPEC_TEST_TIMEOUT_FACTOR ------------------------------


def test_ac2_faktor_1_schaltet_skalierung_ab(monkeypatch):
    # Beweist zugleich, dass die Fixture aktiv ist: ohne `_timeout_faktor`
    # (Fixture fehlt) schlaegt der Test schon am Attribut fehl.
    assert hasattr(_conftest(), "_timeout_faktor")
    monkeypatch.setenv("OPENSPEC_TEST_TIMEOUT_FACTOR", "1")
    with pytest.raises(subprocess.TimeoutExpired):
        subprocess.run(["sleep", "2"], timeout=1)


@pytest.mark.parametrize(
    "wert, erwartet",
    [
        (None, 4),
        ("1", 1),
        ("2", 2),
        ("abc", 4),
        ("", 4),
        ("0", 4),
        ("-3", 4),
    ],
)
def test_ac2_faktor_aus_umgebung(monkeypatch, wert, erwartet):
    if wert is None:
        monkeypatch.delenv("OPENSPEC_TEST_TIMEOUT_FACTOR", raising=False)
    else:
        monkeypatch.setenv("OPENSPEC_TEST_TIMEOUT_FACTOR", wert)
    assert _conftest()._timeout_faktor() == erwartet


# --- AC-3: Aufrufer ausserhalb tests/ behaelt seine Grenze -------------------


def test_ac3_app_code_ausserhalb_tests_behaelt_grenze(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENSPEC_TEST_TIMEOUT_FACTOR", raising=False)
    modul = tmp_path / "app_code_860.py"
    modul.write_text(
        "import subprocess\n"
        "def starte():\n"
        "    return subprocess.run(['sleep', '2'], timeout=1)\n"
        "def starte_popen():\n"
        "    p = subprocess.Popen(['sleep', '2'])\n"
        "    try:\n"
        "        return p.wait(timeout=1)\n"
        "    finally:\n"
        "        p.kill()\n"
        "        p.wait()\n",
        encoding="utf-8",
    )
    spec = importlib.util.spec_from_file_location("app_code_860", modul)
    app = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app)
    with pytest.raises(subprocess.TimeoutExpired):
        app.starte()
    with pytest.raises(subprocess.TimeoutExpired):
        app.starte_popen()
