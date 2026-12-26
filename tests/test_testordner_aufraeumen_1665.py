"""#1665: Testordner abgebrochener pytest-Laeufe beim naechsten Laufstart loeschen.

Schnittstelle von `tests/_testordner_1665.py` (von diesen Tests festgelegt):

- `cleanup_stale(root: Path, own_base: Path | None = None) -> list[Path]`
  Prueft jeden direkten Unterordner `pytest-<N>` von `root` (der Wurzel
  `pytest-of-<user>`) und loescht genau die Ordner, deren `.lock` eine gueltige
  PID eines beendeten Laufs enthaelt:
    * kein `.lock`, unlesbares `.lock`, keine gueltige PID (leer, Text, <= 0) -> bleibt;
    * PID lebt (auch `PermissionError` bei Signal 0) und der Prozess ist aelter
      als die Sperre (mtime der `.lock`) -> bleibt;
    * PID lebt nicht -> geloescht;
    * PID lebt, Prozess juenger als die Sperre (PID wiederverwendet) -> geloescht;
    * `own_base` wird nie geloescht; Symlinks werden nie verfolgt oder geloescht;
    * Ordner, die nicht `pytest-<N>` heissen, bleiben;
    * fehlt `root`, Ergebnis `[]`; Fehler beim Loeschen werden verschluckt.
  Rueckgabe: Liste der geloeschten Ordner.
- `is_main_process(environ: Mapping[str, str]) -> bool`
  False, wenn `PYTEST_XDIST_WORKER` gesetzt ist (xdist-Worker), sonst True.

`tests/conftest.py` ruft `cleanup_stale` in `pytest_sessionstart` auf, nur wenn
`is_main_process(os.environ)`. Die Integrationstests kopieren `conftest.py` und
`_testordner_1665.py` (nebeneinander) in einen eigenen Laufordner und starten pytest
mit eigener Wurzel (`PYTEST_DEBUG_TEMPROOT` in `tmp_path`); die echte Wurzel des
Nutzers wird nie beruehrt.
"""

import importlib
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
REPO_ROOT = TESTS.parent
MODUL = TESTS / "_testordner_1665.py"


@pytest.fixture
def mod():
    return importlib.import_module("_testordner_1665")


def _tote_pid() -> int:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait()
    return proc.pid


def _ordner(root: Path, name: str, lock: "str | None" = None) -> Path:
    d = root / name
    d.mkdir(parents=True)
    (d / "inhalt.txt").write_text("x")
    if lock is not None:
        (d / ".lock").write_text(lock)
    return d


# --- Unit-Tests der Funktion (AC-3, AC-4, AC-5) ------------------------------

def test_ac3_nie_geloescht_ohne_sperre_ungueltig_symlink_eigener(mod, tmp_path):
    root = tmp_path / "pytest-of-tester"
    tot = str(_tote_pid())

    ohne = _ordner(root, "pytest-0")
    lock_ordner = _ordner(root, "pytest-1")
    (lock_ordner / ".lock").mkdir()  # unlesbar: Verzeichnis statt Datei
    unlesbar = _ordner(root, "pytest-2", tot)
    text = _ordner(root, "pytest-3", "keine-pid")
    leer = _ordner(root, "pytest-4", "")
    null = _ordner(root, "pytest-5", "0")
    negativ = _ordner(root, "pytest-6", "-1")

    ziel = _ordner(tmp_path / "draussen", "ziel", tot)
    link = root / "pytest-7"
    link.symlink_to(ziel, target_is_directory=True)

    eigener = _ordner(root, "pytest-8", tot)
    fremd_name = _ordner(root, "anderer-ordner", tot)

    # Positivkontrolle: toter Lauf mit Symlink nach draussen; Ziel bleibt unberuehrt.
    draussen_datei = tmp_path / "draussen2" / "wichtig.txt"
    draussen_datei.parent.mkdir()
    draussen_datei.write_text("bleibt")
    toter = _ordner(root, "pytest-9", tot)
    (toter / "link").symlink_to(draussen_datei.parent, target_is_directory=True)

    os.chmod(unlesbar / ".lock", 0o000)
    try:
        geloescht = mod.cleanup_stale(root, own_base=eigener)
    finally:
        if (unlesbar / ".lock").exists():
            os.chmod(unlesbar / ".lock", 0o644)

    assert [Path(p) for p in geloescht] == [toter]
    assert not toter.exists()
    for bleibt in (ohne, lock_ordner, unlesbar, text, leer, null, negativ, eigener, fremd_name):
        assert bleibt.is_dir(), bleibt
        assert (bleibt / "inhalt.txt").exists(), bleibt
    assert link.is_symlink()
    assert (ziel / ".lock").exists() and (ziel / "inhalt.txt").exists()
    assert draussen_datei.read_text() == "bleibt"


def test_ac3_fehlende_wurzel_und_loeschfehler_werfen_nicht(mod, tmp_path):
    assert list(mod.cleanup_stale(tmp_path / "gibt-es-nicht")) == []

    root = tmp_path / "pytest-of-tester"
    toter = _ordner(root, "pytest-0", str(_tote_pid()))
    gesperrt = toter / "gesperrt"
    gesperrt.mkdir()
    (gesperrt / "datei").write_text("x")
    os.chmod(gesperrt, 0o500)
    try:
        mod.cleanup_stale(root)  # darf nicht werfen
    finally:
        if gesperrt.exists():
            os.chmod(gesperrt, 0o700)


def test_lebender_aelterer_prozess_behaelt_ordner(mod, tmp_path):
    """Laufender Lauf: Prozess aelter als die Sperre. PID 1 zusaetzlich fuer den
    Fall `PermissionError` beim Signal 0 (fremder Nutzer, gilt als lebend)."""
    root = tmp_path / "pytest-of-tester"
    eigener_prozess = _ordner(root, "pytest-0", str(os.getpid()))
    pid_eins = _ordner(root, "pytest-1", "1")
    assert mod.cleanup_stale(root) == []
    assert eigener_prozess.is_dir() and pid_eins.is_dir()


def test_ac4_wiederverwendete_pid_gilt_als_tot(mod, tmp_path):
    root = tmp_path / "pytest-of-tester"
    lebend = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        time.sleep(1.5)  # Startzeit des Prozesses liegt sicher vor der frischen Sperre
        frisch = _ordner(root, "pytest-0", str(lebend.pid))
        alt = _ordner(root, "pytest-1", str(lebend.pid))
        vor_einem_tag = time.time() - 86400
        os.utime(alt / ".lock", (vor_einem_tag, vor_einem_tag))

        geloescht = mod.cleanup_stale(root)

        assert [Path(p) for p in geloescht] == [alt]
        assert not alt.exists()
        assert frisch.is_dir(), "Prozess aelter als die Sperre: laufender Lauf, bleibt"
    finally:
        lebend.kill()
        lebend.wait()


def test_ac5_nur_hauptprozess_raeumt(mod):
    assert mod.is_main_process({}) is True
    assert mod.is_main_process({"PATH": "/usr/bin"}) is True
    assert mod.is_main_process({"PYTEST_XDIST_WORKER": "gw0"}) is False


# --- Integrationstests mit echtem pytest-Unterprozess (AC-1, AC-2, AC-5) ----

INNEN_HAENGT = """
import os, time

def test_haengt(tmp_path):
    with open(os.environ["MARKER_1665"], "w") as f:
        f.write(str(tmp_path))
    time.sleep(120)
"""

INNEN_OK = """
def test_ok(tmp_path):
    assert tmp_path.is_dir()
"""


def _laufordner(tmp_path: Path) -> Path:
    lauf = tmp_path / "lauf"
    lauf.mkdir()
    shutil.copy(TESTS / "conftest.py", lauf / "conftest.py")
    if MODUL.exists():  # vor der Umsetzung fehlt es: der Folgelauf raeumt dann nichts
        shutil.copy(MODUL, lauf / MODUL.name)
    (lauf / "test_haengt.py").write_text(INNEN_HAENGT)
    (lauf / "test_ok.py").write_text(INNEN_OK)
    return lauf


def _env(temproot: Path, **extra) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("PYTEST_", "OPENSPEC_"))
           and k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT")}
    temproot.mkdir(parents=True, exist_ok=True)  # pytest legt nur pytest-of-<user> an
    env["PYTEST_DEBUG_TEMPROOT"] = str(temproot)
    env.update(extra)
    return env


def _pytest_cmd(datei: Path) -> list:
    return [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:xdist",
            str(datei)]


def _starte_haengenden_lauf(lauf: Path, env: dict, marker: Path):
    proc = subprocess.Popen(_pytest_cmd(lauf / "test_haengt.py"), cwd=str(lauf),
                            env=dict(env, MARKER_1665=str(marker)),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ende = time.monotonic() + 60
    while time.monotonic() < ende and not marker.exists():
        if proc.poll() is not None:
            break
        time.sleep(0.1)
    assert marker.exists(), "Innerer Lauf erreichte seinen Test nicht"
    # tmp_path des Tests liegt in <wurzel>/pytest-<N>/<test>0
    basis = Path(marker.read_text()).parent
    assert basis.name.startswith("pytest-") and (basis / ".lock").is_file()
    return proc, basis


def _folgelauf(lauf: Path, env: dict) -> subprocess.CompletedProcess:
    proc = subprocess.run(_pytest_cmd(lauf / "test_ok.py"), cwd=str(lauf), env=env,
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-2000:]
    return proc


def _toter_rest(wurzel: Path, name: str) -> Path:
    rest = wurzel / name
    rest.mkdir()
    (rest / "inhalt.txt").write_text("x")
    (rest / ".lock").write_text(str(_tote_pid()))
    return rest


def test_ac1_rest_eines_sigkill_laufs_verschwindet_beim_naechsten_lauf(tmp_path):
    lauf = _laufordner(tmp_path)
    env = _env(tmp_path / "temproot")
    proc, basis = _starte_haengenden_lauf(lauf, env, tmp_path / "marker")
    try:
        proc.send_signal(signal.SIGKILL)
        proc.wait(timeout=30)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    assert (basis / ".lock").is_file(), "SIGKILL laesst Ordner mit Sperre zurueck (Ausgangslage)"

    alt_tmp = Path((tmp_path / "marker").read_text())
    alte_pid = (basis / ".lock").read_text()

    _folgelauf(lauf, env)

    # Der Folgelauf vergibt nach dem Loeschen womoeglich dieselbe Nummer neu
    # (pytest-0); entscheidend ist, dass Inhalt und Sperre des alten Laufs weg sind.
    assert not alt_tmp.exists(), f"Rest des abgebrochenen Laufs liegt noch: {alt_tmp}"
    lock = basis / ".lock"
    assert not lock.exists() or lock.read_text() != alte_pid, "Sperre des toten Laufs liegt noch"


def test_ac2_laufender_lauf_behaelt_seinen_ordner(tmp_path):
    lauf = _laufordner(tmp_path)
    env = _env(tmp_path / "temproot")
    proc, basis = _starte_haengenden_lauf(lauf, env, tmp_path / "marker")
    try:
        toter = _toter_rest(basis.parent, "pytest-50")

        _folgelauf(lauf, env)

        assert not toter.exists(), "Folgelauf hat nicht aufgeraeumt (Kontrolle)"
        assert proc.poll() is None, "Innerer Lauf muss noch laufen"
        assert basis.is_dir() and (basis / ".lock").is_file(), \
            "Ordner des laufenden Laufs wurde geloescht"
    finally:
        proc.kill()
        proc.wait()


def test_ac5_xdist_worker_raeumt_beim_start_nicht(tmp_path):
    from _pytest.tmpdir import get_user

    lauf = _laufordner(tmp_path)
    temproot = (tmp_path / "temproot")
    wurzel = temproot.resolve() / f"pytest-of-{get_user() or 'unknown'}"
    wurzel.mkdir(parents=True, exist_ok=True)
    toter = _toter_rest(wurzel, "pytest-0")

    _folgelauf(lauf, _env(temproot, PYTEST_XDIST_WORKER="gw0"))
    assert toter.is_dir(), "xdist-Worker darf beim Start nicht aufraeumen"

    _folgelauf(lauf, _env(temproot))
    assert not (toter / "inhalt.txt").exists(), "Hauptprozess raeumt den toten Rest auf (Kontrolle)"


# --- AC-6: Klon-Test raeumt seinen Klon selbst weg ---------------------------

def test_ac6_klon_test_hinterlaesst_keinen_klon(tmp_path):
    basetemp = tmp_path / "bt"
    env = _env(tmp_path / "temproot")
    ziel = ("tests/test_gate_event_log_worktree_280.py"
            "::test_previously_leaky_suites_do_not_touch_the_real_log")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:xdist",
         "--basetemp", str(basetemp), ziel],
        cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=900,
    )
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-2000:]
    reste = sorted(basetemp.glob("*/klon"))
    assert reste == [], f"Klon liegt nach dem Lauf noch im tmp_path: {reste}"
