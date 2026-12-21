"""#1052: abgekoppelte Uebergabe-Aufraeumer duerfen einen abgebrochenen Testlauf nicht
stundenlang ueberleben (SIGTERM ohne Teardown; Reste frueherer Laeufe)."""
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
FAKE = ("import time\ntime.sleep(600)\n")
INNER = '''
import os, subprocess, sys, time
from pathlib import Path


def test_startet_aufraeumer(tmp_path):
    skript = tmp_path / "herdr_bridge.py"
    skript.write_text("import time\\ntime.sleep(600)\\n")
    p = subprocess.Popen([sys.executable, str(skript), "handoff-cleanup", "x"],
                         start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    Path(os.environ["PIDDATEI"]).write_text(str(p.pid))
    time.sleep(120)
'''


def _lebt(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def _warte_tot(pid, limit=8.0):
    ende = time.monotonic() + limit
    while time.monotonic() < ende:
        if not _lebt(pid):
            return True
        time.sleep(0.1)
    return not _lebt(pid)


@pytest.mark.parametrize("sig", [signal.SIGTERM, signal.SIGHUP])
def test_signal_beendet_aufraeumer(tmp_path, sig):
    """Lauf wird mitten im Test per Signal beendet: der Aufraeumer darf nicht ueberleben."""
    ordner = tmp_path / "lauf"
    ordner.mkdir()
    shutil.copy(TESTS / "conftest.py", ordner / "conftest.py")
    (ordner / "test_innen.py").write_text(INNER)
    piddatei = tmp_path / "pid"
    env = dict(os.environ, PIDDATEI=str(piddatei))
    lauf = subprocess.Popen(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:xdist",
         "--basetemp", str(tmp_path / "bt"), str(ordner / "test_innen.py")],
        cwd=str(ordner), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    kind = None
    try:
        ende = time.monotonic() + 30
        while time.monotonic() < ende and not piddatei.exists():
            time.sleep(0.1)
        assert piddatei.exists(), "Innen-Test startete keinen Aufraeumer"
        kind = int(piddatei.read_text())
        assert _lebt(kind)
        lauf.send_signal(sig)
        lauf.wait(timeout=20)
        assert _warte_tot(kind), "Aufraeumer lebt nach abgebrochenem Lauf weiter"
    finally:
        if lauf.poll() is None:
            lauf.kill()
        if kind and _lebt(kind):
            os.kill(kind, signal.SIGKILL)


def _starte(skript):
    return subprocess.Popen([sys.executable, str(skript), "handoff-cleanup", "x"],
                            start_new_session=True, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def test_alte_aufraeumer_nur_unter_wurzel_und_ab_alter(tmp_path):
    sys.path.insert(0, str(TESTS))
    import conftest
    wurzel, fremd = tmp_path / "wurzel", tmp_path / "fremd"
    for d in (wurzel, fremd):
        d.mkdir()
        (d / "herdr_bridge.py").write_text(FAKE)
    drin, draussen = _starte(wurzel / "herdr_bridge.py"), _starte(fremd / "herdr_bridge.py")
    try:
        time.sleep(1.5)
        conftest._beende_alte_aufraeumer([str(wurzel)], ab_s=3600)
        assert _lebt(drin.pid), "zu jung: darf bleiben (laufender Lauf einer anderen Sitzung)"
        conftest._beende_alte_aufraeumer([str(wurzel)], ab_s=0)
        drin.wait(timeout=8)
        assert drin.returncode == -signal.SIGKILL
        assert _lebt(draussen.pid), "ausserhalb der Wurzel: darf nie beendet werden"
    finally:
        for p in (drin, draussen):
            if p.poll() is None:
                p.kill()
                p.wait()


def test_alter_s():
    sys.path.insert(0, str(TESTS))
    import conftest
    assert conftest._alter_s("05:30") == 330
    assert conftest._alter_s("1:02:03") == 3723
    assert conftest._alter_s("2-01:00:00") == 2 * 86400 + 3600
    assert conftest._alter_s("kaputt") == 0
