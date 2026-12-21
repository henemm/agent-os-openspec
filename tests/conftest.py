"""Schliesst tests/fixtures/ von der pytest-Sammlung aus.

tests/fixtures/precondition_origins/{swift,python}/... enthaelt absichtlich
nachgebauten Beispielcode, der wie eine echte Test-/Produktionsdatei aussieht
(z.B. python/tests/test_task.py) -- das ist Testmaterial FUER
precondition_origins.py, kein Testmodul fuer pytest selbst.

Bewusst HIER (tests/conftest.py), nicht in tests/fixtures/conftest.py: Ein
conftest.py DIREKT in tests/fixtures/ zwingt pytest, dieses Verzeichnis beim
Einlesen der Ignore-Regel selbst auf sys.path zu setzen -- damit waere
`tests/fixtures/precondition_origins/` als bare `import precondition_origins`
erreichbar und koennte das echte Modul aus core/hooks/precondition_origins.py
verdecken (implizites Namespace-Package, PEP 420). tests/ steht ohnehin schon
auf sys.path (alle Testmodule hier werden so importiert); ein zusaetzliches
conftest.py an dieser Stelle aendert daran nichts.
"""

collect_ignore = ["fixtures"]


# --- Volllauf-Sperre (Issue #1033) -------------------------------------------
# Ein Lauf ueber Testordner (Volllauf) nimmt die rechnerweite Sperre; ein zweiter
# Volllauf auf demselben Rechner wartet sichtbar. Einzelne Dateien, -k und
# --collect-only warten nie.
import importlib.util as _ilu  # noqa: E402
from pathlib import Path as _Path  # noqa: E402

# Per Dateipfad geladen: sys.path der Tests bleibt unveraendert. Fehlt das Modul
# (Tests kopieren diese Datei in fremde Ordner, #1000), entfaellt die Anmeldung.
_SPERRE = _Path(__file__).resolve().parent.parent / "core" / "hooks" / "volllauf_sperre.py"


# --- Kein ssh an echte Rechner (Issue #1170) ---------------------------------
# Testdateien entfernen fuer ihre Abschottung alle OPENSPEC_-Variablen, auch die
# Schalter gegen ssh (OPENSPEC_LAGEBILD_VERTEILEN, OPENSPEC_KAPAZITAET); der
# Dirigent kopierte dann Test-Lagebilder auf iMac, MacBook Pro und Air. Darum
# steht fuer den ganzen Lauf ein verweigerndes `ssh` vorn im Suchpfad: es schreibt
# jeden Aufruf nach `ssh.log` daneben und endet mit 255 (wie ein Verbindungsfehler).
# Tests mit eigenem ssh-Ersatz stellen ihren Ordner davor und gewinnen.
_SSH_SPERRE = (
    "#!/bin/sh\n"
    "printf '%s\\n' \"$*\" >> \"$(dirname \"$0\")/ssh.log\"\n"
    "echo \"ssh im Testlauf gesperrt (#1170): $*\" >&2\n"
    "exit 255\n"
)


def _ssh_sperren():
    import os as _os
    import tempfile as _tempfile
    ordner = _Path(_tempfile.mkdtemp(prefix="ssh-sperre-1170-"))
    skript = ordner / "ssh"
    skript.write_text(_SSH_SPERRE)
    skript.chmod(0o755)
    (ordner / "ssh.log").write_text("")
    _os.environ["PATH"] = f"{ordner}{_os.pathsep}{_os.environ.get('PATH', '')}"
    return ordner


def pytest_unconfigure(config):
    import shutil as _shutil
    ordner = getattr(config, "_ssh_sperre_1170", None)
    if ordner is not None:
        _shutil.rmtree(ordner, ignore_errors=True)


def pytest_configure(config):
    config._ssh_sperre_1170 = _ssh_sperren()
    if not _SPERRE.is_file():
        return
    spec = _ilu.spec_from_file_location("_volllauf_sperre_conftest", _SPERRE)
    modul = _ilu.module_from_spec(spec)
    spec.loader.exec_module(modul)
    modul.pytest_anmelden(config, "agent-os-openspec")


# --- Herdr-Isolation (Issue #466, AC-15) ------------------------------------
# Laeuft ein Entwickler in einem Herdr-Pane, sind HERDR_* im Environment gesetzt
# und wuerden an jeden Subprozess der Tests vererbt. Die Herdr-Bridge
# (core/hooks/herdr_bridge.py) wuerde dann die echte Sidebar des Entwicklers mit
# Test-Workflows bespielen. Deshalb entfernt diese autouse-Fixture die Variablen
# fuer jeden Test; Tests, die die Bridge pruefen, setzen sie per monkeypatch neu.
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _strip_herdr_env(monkeypatch):
    for var in ("HERDR_ENV", "HERDR_PANE_ID", "HERDR_BIN_PATH", "HERDR_SOCKET_PATH"):
        monkeypatch.delenv(var, raising=False)
    # #1114: neue Herdr-App (`hc`); sonst ueberschreiben Testlaeufe in der App
    # die echten Labels der laufenden Sitzung.
    for var in ("HC_TERMINAL_ID", "HC_TERMINAL_SOCKET"):
        monkeypatch.delenv(var, raising=False)
    # #489: benutzerweite Schalter (#480/#481) aus der Entwicklerumgebung
    # duerfen Tests nicht beeinflussen; Tests setzen sie bei Bedarf selbst.
    for var in ("OPENSPEC_AUTONOMY", "OPENSPEC_HERDR_AUTO_CLEAR", "OPENSPEC_ACTIVE_WORKFLOW"):
        monkeypatch.delenv(var, raising=False)
    # #520: In Cloud-Sitzungen setzt Claude Code CLAUDE_CODE_REMOTE=true; vererbt
    # an die Subprozesse schaltete das die Worktree-Pflicht des Guards ab und
    # liesse dessen Tests scheitern. Cloud-Tests setzen die Variable selbst.
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)
    # #461: `workflow.py start/switch/phase` registriert sich per `gh` am Issue.
    # Kein Test darf echtes GitHub erreichen; Tests der Registrierung (mit
    # Fake-`gh` im PATH) entfernen die Variable gezielt wieder.
    monkeypatch.setenv("OPENSPEC_ISSUE_CLAIM", "0")


# --- Abnahme des neuen Dirigenten ohne echtes gh (Issue #1152) ----------------
# `dirigent_herdr.runde` liest und schreibt fuer geschlossene Aufgaben per gh
# (`dirigent_herdr_abnahme`). Kein Test darf echtes GitHub erreichen: der
# Stichtag liegt hier in der Zukunft, geschlossene Aufgaben gelten wie vor #1152
# als erledigt. Tests der Abnahme ersetzen die Stellen per monkeypatch selbst.
# Nur wenn core/hooks schon im Suchpfad steht (der Pfad bleibt unveraendert).
@pytest.fixture(autouse=True)
def _abnahme_ohne_gh_1152(monkeypatch):
    import sys as _sys
    hooks = str(_Path(__file__).resolve().parents[1] / "core" / "hooks")
    if hooks not in _sys.path:
        return
    import dirigent_herdr_abnahme as dha
    monkeypatch.setattr(dha, "kommentare_lesen", lambda repo, n: [
        {"rolle": "OWNER", "text": "Abnahme: Stichtag (Test)", "zeit": 1e12}])
    monkeypatch.setattr(dha, "issue_lesen", lambda repo, n: {
        "state": "closed", "grund": "completed", "closed_at": 0.0, "labels": []})
    monkeypatch.setattr(dha, "kommentieren", lambda repo, n, text: False)
    monkeypatch.setattr(dha, "freigeben", lambda repo, n, jetzt: (_ for _ in ()).throw(
        RuntimeError("gh im Test gesperrt (#1152)")))
    monkeypatch.setattr(dha, "oeffnen", lambda repo, n: (False, "gh im Test gesperrt (#1152)"))
    # #1188: Epic-Pruefung ohne gh; das Epic gilt als geschlossen (Dirigent endet wie bisher).
    import dirigent_herdr_epic as dhe
    monkeypatch.setattr(dhe, "epic_lesen", lambda repo, n: {"state": "closed", "labels": []})
    monkeypatch.setattr(dhe, "kommentare_lesen", lambda repo, n: [])
    monkeypatch.setattr(dhe, "kommentieren", lambda repo, n, text: False)
    monkeypatch.setattr(dhe, "schliessen", lambda repo, n: (False, "gh im Test gesperrt (#1188)"))


# --- Simulator-Aufraeumen abschalten (Issue #939) ---------------------------
# `workflow.py phase/complete` loescht beim Erreichen von phase8_complete echte
# Simulator-Geraete per `xcrun simctl`. Tests duerfen das nie ausloesen; Tests
# des Aufraeumens entfernen die Variable gezielt und nutzen ein simuliertes simctl.
@pytest.fixture(autouse=True)
def _disable_sim_cleanup(monkeypatch):
    monkeypatch.setenv("OPENSPEC_SIM_CLEANUP", "0")


# --- Auslastungsmessung abschalten (Issue #963) -----------------------------
# Der Dirigent-Dienst ruft je Lauf `lage.py --kapazitaet` (ssh zu allen Rechnern).
# Tests duerfen echte Rechner nie messen; Tests der Messung uebergeben `lauf` selbst
# oder ersetzen `kapazitaet_holen`.
@pytest.fixture(autouse=True)
def _disable_kapazitaet(monkeypatch):
    monkeypatch.setenv("OPENSPEC_KAPAZITAET", "0")
    # #1095: das Lagebild liest Modelle nie vom echten Bildschirm (Tests setzen "1" selbst)
    monkeypatch.setenv("OPENSPEC_MODELL_LESEN", "0")
    # #1095: keine Kopie des Lagebilds per ssh an echte Rechner (Tests uebergeben `lauf`)
    monkeypatch.setenv("OPENSPEC_LAGEBILD_VERTEILEN", "0")


# --- Ausfall-Versand abschalten (Issue #983) --------------------------------
# Der Dirigent-Dienst meldet einen Rechner-Ausfall ueber `~/claude-mq/send.sh`
# (ersetzbar per OPENSPEC_DIRIGENT_MELDEN). Kein Test darf das echte send.sh
# erreichen: Standard ist ein stilles Skript mit Exit 0; Tests des Versands
# setzen die Variable selbst.
@pytest.fixture(scope="session")
def _stilles_senden(tmp_path_factory):
    skript = tmp_path_factory.mktemp("senden-983") / "send.sh"
    skript.write_text("#!/bin/sh\nexit 0\n")
    skript.chmod(0o755)
    return str(skript)


@pytest.fixture(autouse=True)
def _disable_ausfall_senden(monkeypatch, _stilles_senden):
    monkeypatch.setenv("OPENSPEC_DIRIGENT_MELDEN", _stilles_senden)


# --- Rechnerliste als ausdrueckliche Einstellungsdatei (Issue #1049) --------
# Der Dirigent kennt keine festen Rechner mehr; er liest `<Dirigent-Ordner>/rechner.json`.
# Die bisherigen Tests bekommen die bisherige Liste als Datei in einem eigenen Ordner, nie
# den echten `~/.openspec/dirigent`. Tests mit eigenem Ordner rufen `bisherige_rechner`.
BISHERIGE_RECHNER = {
    "iMac": {"plaetze": 5, "ssh": "imac", "mobil": False},
    "Server": {"plaetze": 2, "ssh": None, "mobil": False},
    "MacBook Pro": {"plaetze": 4, "ssh": "mbp", "mobil": True},
    "MacBook Air": {"plaetze": 0, "ssh": "mba", "mobil": True},
}


def bisherige_rechner(ordner):
    """Bisherige Rechnerliste als `rechner.json` in `ordner` schreiben; Rueckgabe: Pfad."""
    import json as _json
    ordner = _Path(ordner)
    ordner.mkdir(parents=True, exist_ok=True)
    pfad = ordner / "rechner.json"
    pfad.write_text(_json.dumps(BISHERIGE_RECHNER), encoding="utf-8")
    return pfad


@pytest.fixture(autouse=True)
def _dirigent_rechnerliste_1049(monkeypatch, tmp_path_factory):
    ordner = tmp_path_factory.mktemp("dirigent-1049")
    bisherige_rechner(ordner)
    monkeypatch.setenv("OPENSPEC_DIRIGENT_DIR", str(ordner))
    monkeypatch.delenv("OPENSPEC_DIRIGENT_RECHNER", raising=False)
    # #1336: Die Liste ist aus Sicht des Servers geschrieben; der Rechnername des Testrechners
    # (z. B. "MacBook-Pro") darf `eigener()` nicht ändern.
    import socket as _socket
    monkeypatch.setattr(_socket, "gethostname", lambda: "testserver")


# --- Lastfester Subprozess-Timeout (Issue #860) -----------------------------
# Tests geben Subprozessen feste Grenzen (meist timeout=60). Auf einem
# belasteten Rechner (pytest -n 4, hohe Last) misst eine feste Grenze die
# Rechnerlast statt des Verhaltens. Diese autouse-Fixture multipliziert ein
# uebergebenes timeout mit OPENSPEC_TEST_TIMEOUT_FACTOR (Standard 4, `1`
# schaltet ab) -- aber NUR, wenn der direkte Aufrufer in tests/ liegt.
# Gepruefter App-/Hook-Code im selben Prozess behaelt seine echte Grenze.
# Doppel-Skalierung ist ausgeschlossen: subprocess.run ruft communicate/wait
# intern aus subprocess.py auf, dieser Aufrufer liegt nicht in tests/.
import os  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

_TESTS_DIR = Path(__file__).resolve().parent
_TIMEOUT_FAKTOR_STANDARD = 4


def _timeout_faktor():
    """Faktor aus OPENSPEC_TEST_TIMEOUT_FACTOR (int > 0), sonst Standard 4."""
    wert = os.environ.get("OPENSPEC_TEST_TIMEOUT_FACTOR", "")
    try:
        faktor = int(wert.strip())
    except ValueError:
        return _TIMEOUT_FAKTOR_STANDARD
    return faktor if faktor > 0 else _TIMEOUT_FAKTOR_STANDARD


def _aufrufer_in_tests(tiefe=2):
    """True, wenn der Aufrufer des Wrappers (Frame `tiefe`) unter tests/ liegt."""
    try:
        datei = sys._getframe(tiefe).f_code.co_filename
    except ValueError:
        return False
    try:
        Path(datei).resolve().relative_to(_TESTS_DIR)
    except (ValueError, OSError):
        return False
    return True


def _skaliert(timeout):
    if timeout is None:
        return None
    return timeout * _timeout_faktor()


@pytest.fixture(autouse=True)
def _timeout_faktor_860(monkeypatch):
    orig_run = subprocess.run
    orig_communicate = subprocess.Popen.communicate
    orig_wait = subprocess.Popen.wait

    def run(*args, **kwargs):
        if kwargs.get("timeout") is not None and _aufrufer_in_tests():
            kwargs["timeout"] = _skaliert(kwargs["timeout"])
        return orig_run(*args, **kwargs)

    def communicate(self, input=None, timeout=None):
        if timeout is not None and _aufrufer_in_tests():
            timeout = _skaliert(timeout)
        return orig_communicate(self, input=input, timeout=timeout)

    def wait(self, timeout=None):
        if timeout is not None and _aufrufer_in_tests():
            timeout = _skaliert(timeout)
        return orig_wait(self, timeout=timeout)

    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess.Popen, "communicate", communicate)
    monkeypatch.setattr(subprocess.Popen, "wait", wait)
    yield


# --- Abgekoppelte Aufraeumer beenden (Issue #1000) --------------------------
# Uebergabe-Tests starten `herdr_bridge.py handoff-cleanup[-self]` abgekoppelt; mit
# simuliertem herdr ruht die Vorgaengerin nie, der Prozess liefe bis zu 12 h weiter.
# Am Ende des Laufs (bei xdist: je Worker) werden genau die Aufraeumer beendet, deren
# Skript im Temp-Ordner dieses Laufs liegt, nie andere.
import signal  # noqa: E402


def _beende_aufraeumer(basetemp):
    out = subprocess.run(["ps", "-axww", "-o", "pid=,command="],
                         capture_output=True, text=True).stdout
    for zeile in out.splitlines():
        pid, _, befehl = zeile.strip().partition(" ")
        if f"{basetemp}{os.sep}" in befehl and "herdr_bridge.py handoff-cleanup" in befehl:
            try:
                os.kill(int(pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass


def _alter_s(etime):
    """`ps -o etime` ([[dd-]hh:]mm:ss) in Sekunden; ungueltig -> 0 (nie beenden)."""
    try:
        tage, _, rest = etime.strip().rpartition("-")
        teile = [int(t) for t in rest.split(":")]
        sek = 0
        for t in teile:
            sek = sek * 60 + t
        return sek + (int(tage) * 86400 if tage else 0)
    except ValueError:
        return 0


def _beende_alte_aufraeumer(wurzeln, ab_s=2 * 3600):
    """#1052: Aufraeumer aus Laeufen, die nie bis zum Ende kamen (SIGTERM/SIGKILL, Zeitlimit),
    beenden: Skript unter einer der `wurzeln` und aelter als `ab_s`. Juengere gehoeren
    womoeglich einem laufenden Lauf einer anderen Sitzung und bleiben."""
    out = subprocess.run(["ps", "-axww", "-o", "pid=,etime=,command="],
                         capture_output=True, text=True).stdout
    for zeile in out.splitlines():
        teile = zeile.split(None, 2)
        if len(teile) < 3 or "herdr_bridge.py handoff-cleanup" not in teile[2]:
            continue
        if _alter_s(teile[1]) < ab_s or not any(f"{w}{os.sep}" in teile[2] for w in wurzeln):
            continue
        try:
            os.kill(int(teile[0]), signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


@pytest.fixture(scope="session", autouse=True)
def _aufraeumer_beenden_1000(tmp_path_factory):
    basetemp = tmp_path_factory.getbasetemp().resolve()
    _beende_alte_aufraeumer([str(basetemp.parent)])  # #1052: Reste frueherer, abgebrochener Laeufe

    def _bei_signal(signum, _frame):  # #1052: SIGTERM/SIGHUP (Zeitlimit, Fenster zu): kein Teardown
        _beende_aufraeumer(basetemp)
        signal.signal(signum, signal.SIG_DFL)
        os.kill(os.getpid(), signum)

    alt = {}
    try:
        for sig in (signal.SIGTERM, signal.SIGHUP):
            alt[sig] = signal.signal(sig, _bei_signal)
    except ValueError:  # nicht im Hauptthread
        alt = {}
    yield
    for sig, handler in alt.items():
        signal.signal(sig, handler)
    _beende_aufraeumer(basetemp)
