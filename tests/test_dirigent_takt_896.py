"""#896: Dirigent-Dienst 2, Server-Takt mit Heartbeat.

Spec: docs/specs/fast/dirigent-takt-896.md (AC-1 bis AC-5).

Das Takt-Skript liegt in henemm-infra (`scripts/dirigent-takt.sh`); der Pfad kommt aus
`DIRIGENT_TAKT_SCRIPT` (Standard `~/Developer/henemm-infra/scripts/dirigent-takt.sh`).
Fehlt das Skript oder `flock` im Test-PATH (/usr/bin:/bin, etwa auf macOS), werden nur die
Skript-Tests uebersprungen.

Vertrag des Skripts (per Env konfigurierbar):
- `DIRIGENT_CHECKOUT` (eigener Checkout von agent-os-openspec), `DIRIGENT_TAKT_LOCK`
  (Sperre), `DIRIGENT_HEARTBEAT_URL`, `DIRIGENT_TAKT_LOG` (Logdatei).
- `git -C <checkout> fetch origin` + `reset --hard origin/main`, `command -v herdr`,
  `python3 <checkout>/core/hooks/dirigent.py run` genau einmal, `curl <heartbeat>` nur bei
  Exit 0 von dirigent.py.

Attrappen (git, python3, curl, herdr) liegen in einem Testordner vorn im PATH; der PATH
enthaelt sonst nur /usr/bin:/bin, damit ein echtes herdr nicht gefunden wird.
"""

import os
import shutil
import subprocess
import textwrap
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
DIRIGENT_MD = REPO_ROOT / "core" / "commands" / "dirigent.md"
SKRIPT = Path(os.environ.get(
    "DIRIGENT_TAKT_SCRIPT",
    str(Path.home() / "Developer" / "henemm-infra" / "scripts" / "dirigent-takt.sh"),
))
HEARTBEAT = "https://heartbeat.example/test-896"

# Die Attrappen ersetzen flock nicht; das Skript braucht es im Test-PATH (/usr/bin:/bin).
FLOCK = shutil.which("flock", path="/usr/bin:/bin")

skript_noetig = pytest.mark.skipif(
    not SKRIPT.is_file() or FLOCK is None,
    reason=(f"Takt-Skript fehlt: {SKRIPT}" if not SKRIPT.is_file()
            else "flock fehlt in /usr/bin:/bin (z. B. macOS); Takt-Skript braucht es"))

FAKE_GIT = textwrap.dedent('''\
    #!/bin/bash
    echo "git $*" >> "$FAKE_LOG"
    [ -n "${FAKE_GIT_FAIL:-}" ] && { echo "fatal: unable to access origin" >&2; exit 128; }
    exit 0
''')

FAKE_PYTHON = textwrap.dedent('''\
    #!/bin/bash
    echo "python3 $*" >> "$FAKE_LOG"
    if [ -n "${FAKE_WAIT_FILE:-}" ]; then
        touch "$FAKE_WAIT_FILE.started"
        for _ in $(seq 1 200); do [ -e "$FAKE_WAIT_FILE" ] && break; sleep 0.05; done
    fi
    echo "dirigent-ausgabe exit=${FAKE_DIRIGENT_EXIT:-0}"
    exit "${FAKE_DIRIGENT_EXIT:-0}"
''')

FAKE_CURL = textwrap.dedent('''\
    #!/bin/bash
    echo "curl $*" >> "$FAKE_LOG"
    exit 0
''')

FAKE_HERDR = "#!/bin/bash\nexit 0\n"


def _umgebung(tmp_path, herdr=True, **extra):
    fakes = tmp_path / "fakes"
    fakes.mkdir(exist_ok=True)
    attrappen = {"git": FAKE_GIT, "python3": FAKE_PYTHON, "curl": FAKE_CURL}
    if herdr:
        attrappen["herdr"] = FAKE_HERDR
    for name, inhalt in attrappen.items():
        datei = fakes / name
        datei.write_text(inhalt)
        datei.chmod(0o755)
    checkout = tmp_path / "checkout"
    (checkout / ".git").mkdir(parents=True, exist_ok=True)
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env = {
        "PATH": f"{fakes}:/usr/bin:/bin",
        "HOME": str(home),
        "FAKE_LOG": str(tmp_path / "aufrufe.log"),
        "DIRIGENT_CHECKOUT": str(checkout),
        "DIRIGENT_TAKT_LOCK": str(tmp_path / "takt.lock"),
        "DIRIGENT_HEARTBEAT_URL": HEARTBEAT,
        "DIRIGENT_TAKT_LOG": str(tmp_path / "takt.log"),
    }
    env.update(extra)
    return env


def _lauf(env):
    return subprocess.run(["bash", str(SKRIPT)], env=env, capture_output=True,
                          text=True, timeout=30)


def _aufrufe(tmp_path):
    datei = tmp_path / "aufrufe.log"
    return datei.read_text().splitlines() if datei.exists() else []


def _log(tmp_path):
    datei = tmp_path / "takt.log"
    return datei.read_text() if datei.exists() else ""


def _pings(tmp_path):
    return [z for z in _aufrufe(tmp_path) if z.startswith("curl ") and HEARTBEAT in z]


def _dirigent_laeufe(tmp_path):
    return [z for z in _aufrufe(tmp_path)
            if z.startswith("python3 ") and z.endswith("core/hooks/dirigent.py run")]


# --- AC-1 / AC-2: Erfolg ------------------------------------------------------

@skript_noetig
def test_erfolg_aktualisiert_checkout_ruft_run_einmal_und_pingt_einmal(tmp_path):
    env = _umgebung(tmp_path)
    ergebnis = _lauf(env)
    assert ergebnis.returncode == 0, ergebnis.stderr + _log(tmp_path)
    aufrufe = _aufrufe(tmp_path)
    checkout = env["DIRIGENT_CHECKOUT"]
    assert f"git -C {checkout} fetch origin" in aufrufe
    assert f"git -C {checkout} reset --hard origin/main" in aufrufe
    assert _dirigent_laeufe(tmp_path) == [f"python3 {checkout}/core/hooks/dirigent.py run"]
    assert len(_pings(tmp_path)) == 1
    # Readiness: Ping erst nach der Arbeit
    idx_run = aufrufe.index(_dirigent_laeufe(tmp_path)[0])
    idx_ping = aufrufe.index(_pings(tmp_path)[0])
    assert idx_ping > idx_run


# --- AC-3: kein Ping bei Fehler, Ursache im Log --------------------------------

@skript_noetig
def test_dirigent_fehler_kein_ping_ursache_im_log(tmp_path):
    env = _umgebung(tmp_path, FAKE_DIRIGENT_EXIT="1")
    ergebnis = _lauf(env)
    assert ergebnis.returncode != 0
    assert _pings(tmp_path) == []
    assert len(_dirigent_laeufe(tmp_path)) == 1
    log = _log(tmp_path)
    assert "dirigent.py run" in log and "1" in log
    assert "FEHLER" in log


@skript_noetig
def test_git_update_scheitert_kein_ping_kein_run(tmp_path):
    env = _umgebung(tmp_path, FAKE_GIT_FAIL="1")
    ergebnis = _lauf(env)
    assert ergebnis.returncode != 0
    assert _pings(tmp_path) == []
    assert _dirigent_laeufe(tmp_path) == []
    log = _log(tmp_path)
    assert "FEHLER" in log and "Checkout" in log


@skript_noetig
def test_herdr_fehlt_kein_ping_kein_run(tmp_path):
    env = _umgebung(tmp_path, herdr=False)
    ergebnis = _lauf(env)
    assert ergebnis.returncode != 0
    assert _pings(tmp_path) == []
    assert _dirigent_laeufe(tmp_path) == []
    log = _log(tmp_path)
    assert "FEHLER" in log and "herdr" in log


# --- AC-4: Sperre ---------------------------------------------------------------

@skript_noetig
def test_sperre_zweiter_lauf_still_ohne_ping(tmp_path):
    warte = tmp_path / "freigabe"
    env = _umgebung(tmp_path, FAKE_WAIT_FILE=str(warte))
    erster = subprocess.Popen(["bash", str(SKRIPT)], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        gestartet = Path(str(warte) + ".started")
        for _ in range(200):
            if gestartet.exists():
                break
            time.sleep(0.05)
        assert gestartet.exists(), "erster Lauf hat dirigent.py nicht erreicht"
        zweiter = _lauf(env)
        assert zweiter.returncode == 0, zweiter.stderr
        assert _pings(tmp_path) == []
        assert "FEHLER" not in _log(tmp_path)
    finally:
        warte.touch()
        erster.communicate(timeout=30)
    assert erster.returncode == 0
    assert len(_dirigent_laeufe(tmp_path)) == 1
    assert len(_pings(tmp_path)) == 1
    assert "FEHLER" not in _log(tmp_path)


@skript_noetig
def test_verwaiste_sperre_wird_uebernommen(tmp_path):
    env = _umgebung(tmp_path)
    sperre = Path(env["DIRIGENT_TAKT_LOCK"])
    sperre.mkdir()
    (sperre / "pid").write_text("999999\n")
    ergebnis = _lauf(env)
    assert ergebnis.returncode == 0, ergebnis.stderr + _log(tmp_path)
    assert len(_dirigent_laeufe(tmp_path)) == 1
    assert len(_pings(tmp_path)) == 1


# --- AC-5: Befehlstext ohne Schleife -------------------------------------------

def test_befehlstext_registriert_nur_den_auftrag():
    text = DIRIGENT_MD.read_text()
    assert "auftrag add" in text
    assert "auftrag list" in text
    assert "dirigent.log" in text
    assert "2 Minuten" in text


def test_befehlstext_ohne_schleife_und_ohne_wecker():
    text = DIRIGENT_MD.read_text()
    assert "Pflicht" not in text
    assert "Wecker" not in text
    assert "zurück zu 1" not in text
    assert "## Runde" not in text
    # warten bleibt nur als Altweg erwaehnt
    for zeile in text.splitlines():
        if "warten" in zeile:
            assert "Altweg" in zeile, zeile
