"""#1000: Testlaeufe lassen keine `handoff-cleanup`-Prozesse zurueck; Hoechstlaufzeit 12 h."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))

# Laeuft in einem eigenen pytest-Lauf mit der echten conftest.py: der Test startet einen
# abgekoppelten Aufraeumer aus seinem tmp_path und endet, ohne ihn zu beenden.
INNER = '''
import subprocess, sys
def test_laesst_aufraeumer_zurueck(tmp_path):
    script = tmp_path / "herdr_bridge.py"
    script.write_text("import time; time.sleep(120)")
    p = subprocess.Popen([sys.executable, str(script), "handoff-cleanup", "pane-prev"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    assert p.poll() is None
'''


def _laufend(ordner):
    out = subprocess.run(["ps", "-axww", "-o", "pid=,command="],
                         capture_output=True, text=True).stdout
    return [z for z in out.splitlines() if str(ordner) in z and "handoff-cleanup" in z]


def test_testlauf_beendet_nur_eigene_aufraeumer(tmp_path):
    suite = tmp_path / "suite"
    suite.mkdir()
    (suite / "conftest.py").write_text((ROOT / "tests" / "conftest.py").read_text())
    (suite / "test_inner.py").write_text(INNER)
    fremd_script = tmp_path / "fremd" / "herdr_bridge.py"
    fremd_script.parent.mkdir()
    fremd_script.write_text("import time; time.sleep(120)")
    fremd = subprocess.Popen([sys.executable, str(fremd_script), "handoff-cleanup", "x"])
    try:
        res = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
             f"--basetemp={tmp_path / 'innen'}", str(suite)],
            capture_output=True, text=True, timeout=60, cwd=suite)
        assert res.returncode == 0, res.stdout + res.stderr
        assert "1 passed" in res.stdout, res.stdout
        assert _laufend(tmp_path / "innen") == []
        assert fremd.poll() is None, "Aufraeumer eines anderen Ordners wurde beendet"
    finally:
        fremd.kill()
        fremd.wait()


def test_hoechstlaufzeit_ohne_angabe_zwoelf_stunden():
    """Dass der Runner am Fristende aufhoert, belegen test_handoff_tab_694/_self_766."""
    import herdr_bridge as hb
    zwoelf = 12 * 60 * 60 * 1000
    assert hb._hc_parse(["p1"])[1] == zwoelf
    assert hb._hcs_parse(["--machine", "iMac", "--successor", "p7"])[2] == zwoelf
