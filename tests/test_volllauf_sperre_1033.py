"""TDD RED — Issue #1033: Volllaeufe auf demselben Server laufen nacheinander.

Spec: docs/specs/volllauf-sperre-1033.md (AC-1 bis AC-8).

Echte Prozesse, echte Kernel-Sperre, eigener OPENSPEC_VOLLLAUF_DIR je Test.
Der Abstand `MELDE_ABSTAND` (Wiederholung der Wartemeldung) wird im
Kindprozess verkuerzt, damit niemand fuenf Minuten wartet.
"""

import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

# Die Sperre gibt es nur unter Linux (docs/specs/volllauf-sperre-1033.md);
# auf anderen Systemen laeuft der Lauf ohne Sperre (AC-8).
NUR_LINUX = pytest.mark.skipif(not sys.platform.startswith("linux"),
                               reason="Volllauf-Sperre gibt es nur unter Linux (#1033)")

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
MODUL = HOOKS_DIR / "volllauf_sperre.py"

#: AC-3 "innerhalb weniger Sekunden" (neuer Versuch alle 2 Sekunden)
WENIGE_SEKUNDEN = 10.0
WF = "wf-1033"

TREIBER = f"""
import os, sys, time
sys.path.insert(0, {str(HOOKS_DIR)!r})
if os.environ.get("T_PLATTFORM"):
    sys.platform = os.environ["T_PLATTFORM"]
import volllauf_sperre as v
if os.environ.get("T_MELDEN"):
    v.MELDE_ABSTAND = float(os.environ["T_MELDEN"])
projekt, stop = sys.argv[1], sys.argv[2]
sperre = v.belegen(projekt, lambda text: print("MELDUNG " + text, flush=True))
print(f"START {{time.time()}}", flush=True)
kind = os.environ.get("T_KIND")
if kind == "fork":
    pid = os.fork()
    if pid == 0:
        time.sleep(120)
        os._exit(0)
    print(f"KIND {{pid}}", flush=True)
elif kind == "lauf":
    import subprocess
    env = dict(os.environ, T_KIND="")
    r = subprocess.run([sys.executable, __file__, "enkel", "-"], env=env,
                       capture_output=True, text=True, timeout=20)
    print("ENKEL " + r.stdout.replace(chr(10), " | "), flush=True)
while stop != "-" and not os.path.exists(stop):
    time.sleep(0.05)
print(f"ENDE {{time.time()}}", flush=True)
sperre.freigeben()
"""


def _env(ablage: Path, **extra) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_VOLLLAUF", "PYTEST_", "GIT_", "T_"))
           and k not in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK",
                         "CLAUDE_TOOL_INPUT", "PYTHONPATH")}
    env["OPENSPEC_VOLLLAUF_DIR"] = str(ablage)
    env.update({k: str(v) for k, v in extra.items()})
    return env


class Prozess:
    """Kindprozess mit Ausgabe in eine Datei (kein blockierendes Pipe-Lesen)."""

    def __init__(self, args, log: Path, env: dict, cwd: Path):
        self.log = log
        with open(log, "wb") as out:
            self.p = subprocess.Popen(args, stdout=out, stderr=subprocess.STDOUT,
                                      stdin=subprocess.DEVNULL, env=env,
                                      cwd=str(cwd), start_new_session=True)

    @property
    def pid(self):
        return self.p.pid

    def text(self) -> str:
        return self.log.read_text(errors="replace")

    def warte_auf(self, muster: str, sekunden: float = 20.0) -> str:
        ende = time.monotonic() + sekunden
        while time.monotonic() < ende:
            if muster in self.text():
                return self.text()
            if self.p.poll() is not None and muster not in self.text():
                break
            time.sleep(0.05)
        pytest.fail(f"{muster!r} fehlt (Exit {self.p.poll()}):\n{self.text()}")

    def wartet_noch(self, sekunden: float) -> bool:
        time.sleep(sekunden)
        return self.p.poll() is None and "START " not in self.text()

    def ende(self, sekunden: float = 30.0) -> int:
        try:
            return self.p.wait(timeout=sekunden)
        except subprocess.TimeoutExpired:
            pytest.fail(f"Prozess endet nicht:\n{self.text()}")

    def beenden(self):
        try:
            os.killpg(self.pid, signal.SIGKILL)  # eigene Prozessgruppe
        except (ProcessLookupError, PermissionError):
            pass
        self.p.wait()


class Buehne:
    def __init__(self, tmp: Path):
        self.tmp = tmp
        self.ablage = tmp / "volllauf"
        self.treiber = tmp / "treiber.py"
        self.treiber.write_text(TREIBER)
        self.prozesse = []
        self.n = 0

    def start(self, args, env=None, cwd=None) -> Prozess:
        self.n += 1
        p = Prozess(args, self.tmp / f"aus-{self.n}.log",
                    env or _env(self.ablage), cwd or self.tmp)
        self.prozesse.append(p)
        return p

    def lauf(self, projekt: str, **extra):
        """(Prozess, Stop-Datei): belegt die Sperre und haelt sie bis zum Stop."""
        stop = self.tmp / f"stop-{self.n + 1}"
        p = self.start([sys.executable, str(self.treiber), projekt, str(stop)],
                       env=_env(self.ablage, **extra))
        return p, stop

    def halter(self, projekt: str = "alpha", **extra):
        p, stop = self.lauf(projekt, **extra)
        p.warte_auf("START ")
        return p, stop

    def status(self) -> str:
        r = subprocess.run([sys.executable, str(MODUL), "status"], capture_output=True,
                           text=True, env=_env(self.ablage), timeout=15)
        assert r.returncode == 0, r.stdout + r.stderr
        return r.stdout


@pytest.fixture
def buehne(tmp_path):
    b = Buehne(tmp_path)
    yield b
    for p in b.prozesse:
        p.beenden()


def _zeit(text: str, marke: str) -> float:
    return float(next(z for z in text.splitlines() if z.startswith(marke)).split()[1])


# --- AC-1 -------------------------------------------------------------------

@NUR_LINUX
def test_ac1_zweiter_lauf_startet_erst_nach_freigabe(buehne):
    a, stop_a = buehne.halter("alpha")
    b, stop_b = buehne.lauf("beta")
    b.warte_auf("MELDUNG ")
    assert b.wartet_noch(3), "zweiter Lauf startet trotz belegter Sperre:\n" + b.text()
    stop_a.touch()
    b.warte_auf("START ")
    stop_b.touch()
    assert a.ende() == 0 and b.ende() == 0
    assert _zeit(a.text(), "ENDE ") <= _zeit(b.text(), "START ")


# --- AC-2 -------------------------------------------------------------------

@NUR_LINUX
def test_ac2_meldung_und_status_nennen_halter_und_wartenden(buehne):
    a, _ = buehne.halter("alpha")
    b, _ = buehne.lauf("beta")
    meldung = b.warte_auf("MELDUNG ", 5)
    assert "alpha" in meldung and str(a.pid) in meldung, meldung
    assert "seit" in meldung.lower(), "Laufzeit des Halters fehlt: " + meldung
    status = buehne.status()
    for erwartet in ("alpha", str(a.pid), "beta", str(b.pid)):
        assert erwartet in status, status


@NUR_LINUX
def test_ac2_wartemeldung_wiederholt_sich(buehne):
    a, _ = buehne.halter("alpha")
    b, _ = buehne.lauf("beta", T_MELDEN=1)
    time.sleep(8)
    assert b.text().count("MELDUNG ") >= 3, b.text()
    assert "START " not in b.text()


def test_ac2_ohne_verkuerzung_alle_fuenf_minuten(buehne):
    a, _ = buehne.halter("alpha")
    b, _ = buehne.lauf("beta")
    b.warte_auf("MELDUNG ")
    time.sleep(5)
    assert b.text().count("MELDUNG ") == 1, b.text()
    r = subprocess.run(
        [sys.executable, "-c",
         f"import sys; sys.path.insert(0, {str(HOOKS_DIR)!r}); "
         "import volllauf_sperre as v; print(v.MELDE_ABSTAND)"],
        capture_output=True, text=True, timeout=15)
    assert float(r.stdout) == 300


# --- AC-3 -------------------------------------------------------------------

@NUR_LINUX
def test_ac3_sigkill_gibt_frei_trotz_kind_und_anzeige(buehne):
    a, _ = buehne.halter("alpha", T_KIND="fork")
    a.warte_auf("KIND ")
    kind = int(_zeit(a.text(), "KIND "))
    b, _ = buehne.lauf("beta")
    b.warte_auf("MELDUNG ")
    os.kill(a.pid, signal.SIGKILL)
    a.p.wait()
    getoetet = time.monotonic()
    os.kill(kind, 0)  # das Kind des Halters lebt noch
    assert (buehne.ablage / "halter.json").exists()
    b.warte_auf("START ", WENIGE_SEKUNDEN)
    assert time.monotonic() - getoetet < WENIGE_SEKUNDEN


# --- AC-4 -------------------------------------------------------------------

@NUR_LINUX
def test_ac4_haengender_halter_wird_nach_hoechstdauer_uebergangen(buehne):
    a, _ = buehne.halter("alpha")
    b, _ = buehne.lauf("beta", OPENSPEC_VOLLLAUF_MAX=3)
    text = b.warte_auf("START ")
    assert a.p.poll() is None, "Halter muss noch laufen"
    deutlich = [z for z in text.splitlines() if "ohne Sperre" in z]
    assert deutlich and str(a.pid) in deutlich[-1], text


@NUR_LINUX
def test_ac4_frist_zaehlt_bei_neuem_halter_neu(buehne):
    a, stop_a = buehne.halter("alpha")
    c, stop_c = buehne.lauf("gamma")
    c.warte_auf("MELDUNG ")
    b, _ = buehne.lauf("beta", OPENSPEC_VOLLLAUF_MAX=10)
    b.warte_auf("MELDUNG ")
    time.sleep(6)
    stop_a.touch()
    a.ende()
    # Entweder gamma oder beta kommt jetzt dran (keine feste Reihenfolge).
    ende = time.monotonic() + WENIGE_SEKUNDEN
    while time.monotonic() < ende and "START " not in c.text() + b.text():
        time.sleep(0.1)
    if "START " in b.text():
        assert "ohne Sperre" not in b.text(), b.text()
        return
    c.warte_auf("START ")
    time.sleep(6)  # zusammen ueber 10 s gewartet, gamma haelt erst 6 s
    assert "START " not in b.text(), b.text()


@NUR_LINUX
def test_ac4_anzeige_eines_toten_halters_loest_nichts_aus(buehne):
    tot = subprocess.Popen([sys.executable, "-c", "pass"])
    tot.wait()
    buehne.ablage.mkdir(parents=True)
    alt = {"pid": tot.pid, "projekt": "alt", "seit": time.time() - 100000}
    (buehne.ablage / "halter.json").write_text(json.dumps(alt))
    with open(buehne.ablage / "sperre.lock", "a+") as sperre:
        fcntl.lockf(sperre, fcntl.LOCK_EX)  # neuer Halter, Anzeige noch alt
        b, _ = buehne.lauf("beta", OPENSPEC_VOLLLAUF_MAX=60)
        b.warte_auf("MELDUNG ")
        assert b.wartet_noch(5), b.text()
        assert "ohne Sperre" not in b.text(), b.text()
        fcntl.lockf(sperre, fcntl.LOCK_UN)
    b.warte_auf("START ", WENIGE_SEKUNDEN)


# --- AC-5 -------------------------------------------------------------------

def _projekt(tmp: Path, **qa) -> Path:
    root = tmp / "proj"
    (root / ".git").mkdir(parents=True)
    claude = root / ".claude"
    (claude / "workflows").mkdir(parents=True)
    (claude / "active_workflow").write_text(WF + "\n")
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF, "workflow_type": "feature", "current_phase": "phase6_implement",
        "adversary_verdict": None, "test_artifacts": [], "phase_log": [],
    }))
    zeilen = ["qa_gate:"] + [f"  {k}: {json.dumps(v)}" for k, v in qa.items()]
    (claude / "config.yaml").write_text("\n".join(zeilen) + "\n")
    return root


def _wartet_auf(root: Path) -> str:
    return json.loads((root / ".claude" / "workflows" / f"{WF}.json").read_text()) \
        .get("waiting_on") or ""


def _gate(buehne, root: Path) -> Prozess:
    env = _env(buehne.ablage, CLAUDE_PROJECT_DIR=root)
    return buehne.start([sys.executable, str(HOOKS_DIR / "qa_gate.py"), "--run"],
                        env=env, cwd=root)


@NUR_LINUX
def test_ac5_wartezeit_zaehlt_nicht_gegen_run_timeout(buehne):
    root = _projekt(buehne.tmp, test_command="echo '3 passed in 0.1s'",
                    run_timeout=3, serial_run=True)
    a, stop = buehne.halter("alpha")
    gate = _gate(buehne, root)
    ende = time.monotonic() + 20
    while time.monotonic() < ende and not _wartet_auf(root):
        assert gate.p.poll() is None, gate.text()
        time.sleep(0.1)
    grund = _wartet_auf(root)
    assert "alpha" in grund and str(a.pid) in grund, grund or gate.text()
    time.sleep(5)  # laenger als run_timeout
    assert gate.p.poll() is None, gate.text()
    stop.touch()
    assert gate.ende(60) == 0, gate.text()
    assert "VERIFIED" in gate.text(), gate.text()
    assert _wartet_auf(root) == ""


def test_ac5_ohne_serial_run_wartet_das_gate_nie(buehne):
    root = _projekt(buehne.tmp, test_command="echo '3 passed in 0.1s'")
    a, _ = buehne.halter("alpha")
    gate = _gate(buehne, root)
    assert gate.ende(60) == 0, gate.text()
    assert "VERIFIED" in gate.text() and a.p.poll() is None


def test_ac5_config_vorlage_hat_serial_run_aus():
    import yaml
    config = yaml.safe_load((REPO_ROOT / "config.yaml").read_text())
    assert config["qa_gate"]["serial_run"] is False


# --- AC-6 -------------------------------------------------------------------

@NUR_LINUX
def test_ac6_kindlauf_des_halters_wartet_nicht(buehne):
    a, _ = buehne.halter("alpha", T_KIND="lauf")
    text = a.warte_auf("ENKEL ", 30)
    enkel = next(z for z in text.splitlines() if z.startswith("ENKEL "))
    assert "START " in enkel and "MELDUNG " not in enkel, text


# --- AC-7 -------------------------------------------------------------------

def _pytest_projekt(tmp: Path) -> Path:
    root = tmp / "pp"
    (root / "tests").mkdir(parents=True)
    (root / "conftest.py").write_text(
        f"import sys\nsys.path.insert(0, {str(HOOKS_DIR)!r})\n"
        "import volllauf_sperre\n\n"
        "def pytest_configure(config):\n"
        "    volllauf_sperre.pytest_anmelden(config, 'beta')\n")
    (root / "tests" / "test_a.py").write_text("def test_a():\n    assert True\n")
    return root


def _pytest(buehne, root: Path, *args) -> Prozess:
    return buehne.start([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", *args],
                        cwd=root)


@pytest.mark.parametrize("args", [
    ("tests/test_a.py",),
    ("tests/test_a.py::test_a",),
    ("tests", "-k", "test_a"),
    ("tests", "--collect-only"),
    ("--version",),
], ids=["datei", "einzeltest", "k", "collect-only", "version"])
def test_ac7_kein_warten_ohne_volllauf(buehne, args):
    root = _pytest_projekt(buehne.tmp)
    a, _ = buehne.halter("alpha")
    lauf = _pytest(buehne, root, *args)
    assert lauf.ende(30) == 0, lauf.text()
    assert a.p.poll() is None


@pytest.mark.parametrize("args", [("tests",), (".",), ()],
                         ids=["ordner", "punkt", "ohne-ziel"])
@NUR_LINUX
def test_ac7_ordnerlauf_wartet_sichtbar_und_startet_selbst(buehne, args):
    root = _pytest_projekt(buehne.tmp)
    a, stop = buehne.halter("alpha")
    lauf = _pytest(buehne, root, *args)
    meldung = lauf.warte_auf(str(a.pid))  # sichtbar, obwohl pytest mitschneidet
    assert "alpha" in meldung
    time.sleep(3)
    assert lauf.p.poll() is None, lauf.text()
    stop.touch()
    assert lauf.ende(30) == 0, lauf.text()
    assert "1 passed" in lauf.text()


@NUR_LINUX
def test_ac7_volllauf_haelt_sperre_bis_zum_ende(buehne):
    root = _pytest_projekt(buehne.tmp)
    los = buehne.tmp / "los"
    (root / "tests" / "test_a.py").write_text(
        "import os, time\n\ndef test_a():\n"
        f"    while not os.path.exists({str(los)!r}):\n        time.sleep(0.05)\n")
    lauf = _pytest(buehne, root, "tests")
    ende = time.monotonic() + 20
    while time.monotonic() < ende and not (buehne.ablage / "halter.json").exists():
        time.sleep(0.1)
    b, _ = buehne.lauf("gamma")
    b.warte_auf("MELDUNG ")
    assert b.wartet_noch(3), b.text()
    los.touch()
    assert lauf.ende(30) == 0, lauf.text()
    b.warte_auf("START ", WENIGE_SEKUNDEN)


@NUR_LINUX
def test_ac7_dieses_repo_ist_angemeldet(buehne):
    """Ordnerlauf ueber tests/ (ohne ein einziges Testmodul) nimmt die Sperre."""
    a, stop = buehne.halter("alpha")
    lauf = _pytest(buehne, REPO_ROOT, "tests", "--ignore-glob=*test_*.py")
    lauf.warte_auf(str(a.pid))
    stop.touch()
    assert lauf.ende(60) == 5, lauf.text()  # 5 = keine Tests gesammelt


# --- AC-8 -------------------------------------------------------------------

def test_ac8_anderes_betriebssystem_laeuft_ohne_sperre(buehne):
    a, _ = buehne.halter("alpha")
    b, stop = buehne.lauf("beta", T_PLATTFORM="darwin")
    b.warte_auf("START ", WENIGE_SEKUNDEN)
    stop.touch()
    assert b.ende() == 0, b.text()


def test_ac8_unbeschreibbare_ablage_laeuft_mit_hinweis(buehne):
    sperrig = buehne.tmp / "datei"
    sperrig.write_text("x")
    b, stop = buehne.lauf("beta", OPENSPEC_VOLLLAUF_DIR=sperrig / "unter")
    text = b.warte_auf("START ", WENIGE_SEKUNDEN)
    assert "ohne Sperre" in text, text
    stop.touch()
    assert b.ende() == 0, b.text()


# --- Befunde der Gegenpruefung (F002 bis F004) --------------------------------

@pytest.mark.parametrize("signum", [signal.SIGTERM, signal.SIGINT], ids=["term", "int"])
@NUR_LINUX
def test_f002_abbruch_beim_warten_leert_waiting_on(buehne, signum):
    root = _projekt(buehne.tmp, test_command="echo '3 passed in 0.1s'", serial_run=True)
    buehne.halter("alpha")
    gate = _gate(buehne, root)
    ende = time.monotonic() + 20
    while time.monotonic() < ende and not _wartet_auf(root):
        assert gate.p.poll() is None, gate.text()
        time.sleep(0.1)
    assert _wartet_auf(root), gate.text()
    os.kill(gate.pid, signum)
    gate.ende(30)
    assert _wartet_auf(root) == "", gate.text()


def test_f003_anderer_sperrfehler_startet_ohne_sperre(buehne, tmp_path):
    skript = tmp_path / "enolck.py"
    skript.write_text(
        "import errno, fcntl, os, sys\n"
        f"sys.path.insert(0, {str(HOOKS_DIR)!r})\n"
        "def kaputt(*a, **k):\n"
        "    raise OSError(errno.ENOLCK, os.strerror(errno.ENOLCK))\n"
        "fcntl.lockf = kaputt\n"
        "import volllauf_sperre as v\n"
        "v.belegen('beta', lambda t: print('MELDUNG ' + t, flush=True))\n"
        "print('START', flush=True)\n")
    p = buehne.start([sys.executable, str(skript)])
    text = p.warte_auf("START", WENIGE_SEKUNDEN)
    assert "ohne Sperre" in text, text


def test_f004_nur_lesbarer_ordner_startet_ohne_sperre(buehne):
    if os.geteuid() == 0:
        pytest.skip("root umgeht Dateirechte")
    buehne.ablage.mkdir(parents=True)
    (buehne.ablage / "sperre.lock").write_text("")
    buehne.ablage.chmod(0o555)
    try:
        b, stop = buehne.lauf("beta")
        text = b.warte_auf("START ", WENIGE_SEKUNDEN)
        assert "ohne Sperre" in text, text
        stop.touch()
        assert b.ende() == 0, b.text()
    finally:
        buehne.ablage.chmod(0o755)
