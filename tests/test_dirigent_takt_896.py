"""Taktgeber des Dirigent-Dienstes im Plugin (#1082, vorher #896 / henemm-infra#715).

Spec: docs/specs/fast/dirigent-takt-plugin-1082.md (AC-1 bis AC-5).

Geprueft wird das Skript aus diesem Repo (`scripts/dirigent-takt.sh`), nie ein fremder
Ordner (AC-4). Uebersprungen werden die Skript-Tests nur, wenn `flock` in /usr/bin:/bin
fehlt (#973, etwa macOS).

Isolation: HOME, Checkout, Stempel und Sperre liegen in tmp_path. git, herdr und curl sind
Attrappen vorn im PATH, die jeden Aufruf protokollieren; dirigent.py ist eine Attrappe im
Checkout und laeuft mit dem echten python3. Kein Netz, der laufende Server-Takt wird nie
beruehrt. Nur der Einrichtungstest (AC-5) nutzt das echte git gegen ein lokales Repo in
tmp_path (Klonen per Dateipfad, kein Netz).
"""
import fcntl
import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKRIPT = REPO_ROOT / "scripts" / "dirigent-takt.sh"
DIRIGENT_MD = REPO_ROOT / "core" / "commands" / "dirigent.md"
DOKU = REPO_ROOT / "docs" / "dirigent.md"
CRON_PATH = "/usr/bin:/bin"

FLOCK = shutil.which("flock", path=CRON_PATH)
flock_noetig = pytest.mark.skipif(
    FLOCK is None, reason="flock fehlt in /usr/bin:/bin (z. B. macOS); Takt-Skript braucht es")

DIRIGENT = '''import os, sys
if os.environ.get("FAKE_DIRIGENT_BG_PID"):
    os.system("sleep 30 >/dev/null 2>&1 </dev/null & echo $! > " + os.environ["FAKE_DIRIGENT_BG_PID"])
with open(os.environ["TAKT_AUFRUFE"] + ".herdr_bin", "a") as f:
    f.write(os.environ.get("HERDR_BIN_PATH", "<fehlt>") + "\\n")
with open(os.environ["TAKT_AUFRUFE"], "a") as f:
    f.write("dirigent " + " ".join(sys.argv[1:]) + "\\n")
sys.exit(int(os.environ.get("FAKE_DIRIGENT_RC", "0")))
'''

GIT = r'''#!/bin/bash
echo "git $*" >> "$TAKT_AUFRUFE"
args=("$@"); ziel=""
while [ "${args[0]}" = "-C" ]; do ziel="${args[1]}"; args=("${args[@]:2}"); done
sub=""; for a in "${args[@]}"; do case "$a" in -*) ;; *) sub="$a"; break ;; esac; done
if [ -n "$FAKE_GIT_FAIL" ] && [ "$sub" = "$FAKE_GIT_FAIL" ]; then
    echo "fatal: unable to access 'https://github.com/': Could not resolve host" >&2; exit 128
fi
if [ "$sub" = "clone" ]; then
    dir="${args[${#args[@]}-1]}"
    mkdir -p "$dir/core/hooks"
    cp "$FAKE_DIRIGENT_SRC" "$dir/core/hooks/dirigent.py"
fi
exit 0
'''

PROTOKOLL = '#!/bin/bash\necho "%s $*" >> "$TAKT_AUFRUFE"\nexit 0\n'
HERDR = '#!/bin/bash\necho "herdr $*" >> "$TAKT_AUFRUFE"\nexit ${FAKE_HERDR_RC:-0}\n'


def _ausfuehrbar(pfad, text):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(text)
    pfad.chmod(pfad.stat().st_mode | stat.S_IXUSR)


class Takt:
    def __init__(self, tmp):
        self.tmp = tmp
        self.bin = tmp / "bin"
        self.bin.mkdir()
        self.aufrufe = tmp / "aufrufe.txt"
        self.aufrufe.write_text("")
        self.checkout = tmp / "dirigent" / "agent-os-openspec"
        self.stempel = tmp / "backups" / "dirigent-takt.success"
        self.sperre = tmp / "dirigent" / "takt.lock"
        src = tmp / "dirigent_src.py"
        src.write_text(DIRIGENT)
        _ausfuehrbar(self.bin / "git", GIT)
        _ausfuehrbar(self.bin / "herdr", HERDR)
        _ausfuehrbar(self.bin / "curl", PROTOKOLL % "curl")
        self.env = {
            "HOME": str(tmp), "PATH": f"{self.bin}:{CRON_PATH}",
            "TAKT_AUFRUFE": str(self.aufrufe), "FAKE_DIRIGENT_SRC": str(src),
            "DIRIGENT_TAKT_CHECKOUT": str(self.checkout),
            "DIRIGENT_TAKT_STAMP": str(self.stempel),
            "DIRIGENT_TAKT_LOCK": str(self.sperre),
        }

    def vorhandener_checkout(self):
        (self.checkout / "core" / "hooks").mkdir(parents=True)
        (self.checkout / "core" / "hooks" / "dirigent.py").write_text(DIRIGENT)

    def lauf(self, **env):
        r = subprocess.run(["bash", str(SKRIPT)], env={**self.env, **env},
                           capture_output=True, text=True, timeout=30)
        return r.returncode, r.stdout + r.stderr

    def zeilen(self, prefix):
        return [z for z in self.aufrufe.read_text().splitlines() if z.startswith(prefix)]


@pytest.fixture
def takt(tmp_path):
    return Takt(tmp_path)


# --- AC-1: Skript liegt im Plugin, ohne Secrets-Pfad und private Verweise ----------

def test_skript_liegt_im_plugin_und_ist_ausfuehrbar():
    assert SKRIPT.is_file(), f"Taktgeber fehlt im Plugin: {SKRIPT}"
    assert os.access(SKRIPT, os.X_OK), f"Taktgeber nicht ausfuehrbar: {SKRIPT}"


@pytest.mark.parametrize("verboten", [
    "/etc/henemm", "secrets.env", "henemm-infra", "BetterStack", "monitor.sh", "monitoring.md",
])
def test_skript_ohne_secrets_pfad_und_private_verweise(verboten):
    assert SKRIPT.is_file(), f"Taktgeber fehlt im Plugin: {SKRIPT}"
    assert verboten.lower() not in SKRIPT.read_text().lower(), verboten


# --- AC-2: Variablen und Standardwerte wie in der Vorlage ---------------------------

@pytest.mark.parametrize("zuweisung", [
    'CHECKOUT="${DIRIGENT_TAKT_CHECKOUT:-$HOME/.openspec/dirigent/agent-os-openspec}"',
    'REPO_URL="${DIRIGENT_TAKT_REPO:-https://github.com/henemm/agent-os-openspec.git}"',
    'STAMP="${DIRIGENT_TAKT_STAMP:-$HOME/backups/dirigent-takt.success}"',
    'LOCK="${DIRIGENT_TAKT_LOCK:-$HOME/.openspec/dirigent/takt.lock}"',
])
def test_variablen_und_standardwerte_unveraendert(zuweisung):
    assert SKRIPT.is_file(), f"Taktgeber fehlt im Plugin: {SKRIPT}"
    assert zuweisung in SKRIPT.read_text(), zuweisung


# --- AC-2: Checkout aktualisieren (oder klonen), dann dirigent.py run genau einmal ---

@flock_noetig
def test_vorhandener_checkout_wird_auf_origin_main_gezogen(takt):
    takt.vorhandener_checkout()
    rc, aus = takt.lauf()
    assert rc == 0, aus
    git = takt.zeilen("git ")
    assert any("fetch" in z and "origin" in z for z in git), git
    assert any("reset" in z and "--hard" in z and "origin/main" in z for z in git), git
    assert not any(" clone " in z for z in git)
    assert takt.zeilen("dirigent ") == ["dirigent run"]


@flock_noetig
def test_erstlauf_klont_den_checkout(takt):
    rc, aus = takt.lauf()
    assert rc == 0, aus
    assert any(" clone " in z and str(takt.checkout) in z for z in takt.zeilen("git ")), \
        takt.zeilen("git ")
    assert takt.zeilen("dirigent ") == ["dirigent run"]


@flock_noetig
def test_reihenfolge_git_vor_dirigent(takt):
    takt.vorhandener_checkout()
    rc, aus = takt.lauf()
    assert rc == 0, aus
    alle = takt.aufrufe.read_text().splitlines()
    letzte_git = max(i for i, z in enumerate(alle) if z.startswith("git "))
    assert alle.index("dirigent run") > letzte_git


# --- AC-2 / AC-3: Erfolg -> Stempel, Ping genau einmal nur mit URL -----------------

@flock_noetig
def test_erfolg_setzt_stempel_und_pingt_einmal(takt):
    takt.vorhandener_checkout()
    rc, aus = takt.lauf(DIRIGENT_TAKT_HEARTBEAT_URL="https://hb.example/abc")
    assert rc == 0, aus
    assert takt.stempel.exists()
    curl = takt.zeilen("curl ")
    assert len(curl) == 1 and "https://hb.example/abc" in curl[0], curl
    alle = takt.aufrufe.read_text().splitlines()
    assert alle.index(curl[0]) > alle.index("dirigent run")


@flock_noetig
def test_erfolg_ohne_url_kein_ping(takt):
    takt.vorhandener_checkout()
    rc, aus = takt.lauf()
    assert rc == 0, aus
    assert takt.stempel.exists()
    assert takt.zeilen("curl ") == []


# --- AC-2: Fehler -> kein Stempel, kein Ping, Exit != 0, Ursache in der Ausgabe -----

FEHLER = [
    ("dirigent", {"FAKE_DIRIGENT_RC": "1"}, True, "dirigent"),
    ("fetch", {"FAKE_GIT_FAIL": "fetch"}, True, "fetch"),
    ("reset", {"FAKE_GIT_FAIL": "reset"}, True, "reset"),
    ("clone", {"FAKE_GIT_FAIL": "clone"}, False, "clone"),
]


@flock_noetig
@pytest.mark.parametrize("name,env,checkout,ursache", FEHLER, ids=[f[0] for f in FEHLER])
def test_fehler_ohne_stempel_und_ping(takt, name, env, checkout, ursache):
    if checkout:
        takt.vorhandener_checkout()
    rc, aus = takt.lauf(DIRIGENT_TAKT_HEARTBEAT_URL="https://hb.example/abc", **env)
    assert rc != 0, aus
    assert not takt.stempel.exists()
    assert takt.zeilen("curl ") == []
    assert ursache in aus.lower(), aus
    if name == "dirigent":
        assert takt.zeilen("dirigent ") == ["dirigent run"]
    else:
        assert takt.zeilen("dirigent ") == []


@flock_noetig
def test_herdr_fehlt(takt):
    takt.vorhandener_checkout()
    (takt.bin / "herdr").unlink()
    rc, aus = takt.lauf(DIRIGENT_TAKT_HEARTBEAT_URL="https://hb.example/abc")
    assert rc != 0, aus
    assert "herdr" in aus.lower(), aus
    assert not takt.stempel.exists()
    assert takt.zeilen("curl ") == [] and takt.zeilen("dirigent ") == []


@flock_noetig
def test_herdr_antwortet_nicht_ist_fehler(takt):
    takt.vorhandener_checkout()
    rc, aus = takt.lauf(DIRIGENT_TAKT_HEARTBEAT_URL="https://hb.example/abc", FAKE_HERDR_RC="3")
    assert rc != 0, aus
    assert "herdr" in aus.lower(), aus
    assert not takt.stempel.exists()
    assert takt.zeilen("curl ") == [] and takt.zeilen("dirigent ") == []
    assert takt.zeilen("herdr workspace list")


@flock_noetig
def test_alter_stempel_bleibt_bei_fehler_unveraendert(takt):
    takt.vorhandener_checkout()
    takt.stempel.parent.mkdir(parents=True)
    takt.stempel.write_text("alt")
    os.utime(takt.stempel, (1_000_000, 1_000_000))
    rc, _ = takt.lauf(FAKE_DIRIGENT_RC="1")
    assert rc != 0
    assert takt.zeilen("dirigent ") == ["dirigent run"]
    assert takt.stempel.stat().st_mtime == 1_000_000


# --- AC-2: Sperre --------------------------------------------------------------------

@flock_noetig
def test_belegte_sperre_ueberspringt(takt):
    takt.vorhandener_checkout()
    takt.sperre.parent.mkdir(parents=True, exist_ok=True)
    with open(takt.sperre, "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rc, aus = takt.lauf(DIRIGENT_TAKT_HEARTBEAT_URL="https://hb.example/abc")
    assert rc == 0, aus
    assert "übersprungen" in aus, aus
    assert takt.zeilen("git ") == [] and takt.zeilen("dirigent ") == []
    assert takt.zeilen("curl ") == []
    assert not takt.stempel.exists()


@flock_noetig
def test_nachfahre_haelt_sperre_nicht(takt):
    takt.vorhandener_checkout()
    pidfile = takt.tmp / "bg.pid"
    try:
        rc, aus = takt.lauf(FAKE_DIRIGENT_BG_PID=str(pidfile))
        assert rc == 0, aus
        rc, aus = takt.lauf()
        assert rc == 0, aus
        assert "übersprungen" not in aus, aus
        assert takt.zeilen("dirigent ") == ["dirigent run", "dirigent run"]
    finally:
        if pidfile.exists():
            try:
                os.kill(int(pidfile.read_text().strip()), 9)
            except (ProcessLookupError, ValueError):
                pass


# --- Cron-Umgebung: herdr in ~/.local/bin, HERDR_BIN_PATH (#728) ------------------------

@flock_noetig
def test_herdr_aus_home_local_bin_unter_cron_path(takt):
    takt.vorhandener_checkout()
    lokal = takt.tmp / ".local" / "bin"
    lokal.mkdir(parents=True)
    (takt.bin / "herdr").rename(lokal / "herdr")
    rc, aus = takt.lauf()
    assert rc == 0, aus
    assert takt.stempel.exists()
    assert takt.zeilen("dirigent ") == ["dirigent run"]


def _herdr_bin(takt):
    return Path(str(takt.aufrufe) + ".herdr_bin").read_text().split()


@flock_noetig
def test_herdr_bin_path_wird_unter_leerer_umgebung_gesetzt(takt):
    takt.vorhandener_checkout()
    rc, aus = takt.lauf()
    assert rc == 0, aus
    assert _herdr_bin(takt) == [str(takt.bin / "herdr")]


@flock_noetig
def test_herdr_bin_path_von_aussen_bleibt(takt):
    takt.vorhandener_checkout()
    anders = takt.tmp / "anderswo" / "herdr"
    _ausfuehrbar(anders, (takt.bin / "herdr").read_text())
    rc, aus = takt.lauf(HERDR_BIN_PATH=str(anders))
    assert rc == 0, aus
    assert _herdr_bin(takt) == [str(anders)]


# --- AC-4: Tests pruefen das Skript aus dem Repo -------------------------------------

def test_tests_pruefen_das_skript_aus_dem_repo():
    # fester Pfad im Repo, kein Umschalten per Umgebungsvariable auf einen fremden Ordner
    assert SKRIPT == REPO_ROOT / "scripts" / "dirigent-takt.sh"
    assert SKRIPT.is_file(), f"Taktgeber fehlt im Plugin: {SKRIPT}"


# --- AC-5: Einrichtung allein aus dem Plugin per Cron ---------------------------------

CRON_RE = r"^([0-9*/,-]+\s+){5}"


def _code_zeilen():
    return [z.strip().strip("`").strip() for z in DOKU.read_text().splitlines()]


def _cron_zeile(mit_path=False):
    """Standard-Cron-Zeile (ohne PATH=) bzw. die Variante mit eigenem herdr-Ordner."""
    for zeile in _code_zeilen():
        if ("dirigent-takt.sh" in zeile and re.match(CRON_RE + r"\S", zeile)
                and ("PATH=" in zeile) == mit_path):
            return zeile
    return None


def _erstlauf_mit_herdr_ordner():
    for zeile in _code_zeilen():
        if (zeile.startswith("PATH=<herdr-Ordner>") and "bash " in zeile
                and "<Skriptpfad>" in zeile):
            return zeile
    return None


def test_doku_nennt_voraussetzungen_und_cron_zeile():
    text = DOKU.read_text()
    for wort in ("flock", "timeout", "git", "python3", "herdr", "crontab", "dirigent-takt.sh"):
        assert wort in text, wort
    zeile = _cron_zeile()
    assert zeile, "keine Cron-Zeile mit dirigent-takt.sh in docs/dirigent.md"
    assert ".openspec/dirigent/agent-os-openspec/scripts/dirigent-takt.sh" in zeile, zeile
    assert ">>" in zeile and "2>&1" in zeile, zeile


def _git(*args, cwd):
    env = {"HOME": str(cwd), "PATH": CRON_PATH, "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True)


def _installation(tmp_path, herdr_ordner):
    """Leeres Home, herdr-Attrappe in herdr_ordner, lokales Quell-Repo, Plugin-Ordner."""
    home = tmp_path / "home"
    home.mkdir()
    aufrufe = tmp_path / "aufrufe.txt"
    _ausfuehrbar(Path(str(herdr_ordner).replace("<HOME>", str(home))) / "herdr",
                 "#!/bin/bash\nexit 0\n")

    # lokales Quell-Repo statt GitHub (kein Netz), mit Skript aus diesem Repo
    quelle = tmp_path / "quelle"
    (quelle / "core" / "hooks").mkdir(parents=True)
    (quelle / "core" / "hooks" / "dirigent.py").write_text(
        "import sys\n"
        f"open({str(aufrufe)!r}, 'a').write('dirigent ' + ' '.join(sys.argv[1:]) + '\\n')\n")
    (quelle / "scripts").mkdir()
    shutil.copy2(SKRIPT, quelle / "scripts" / "dirigent-takt.sh")
    _git("init", "-q", "-b", "main", cwd=quelle)
    _git("add", "-A", cwd=quelle)
    _git("commit", "-q", "-m", "init", cwd=quelle)

    # Plugin-Ordner (Installation) mit dem Skript
    plugin = tmp_path / "plugin"
    (plugin / "scripts").mkdir(parents=True)
    shutil.copy2(SKRIPT, plugin / "scripts" / "dirigent-takt.sh")
    basis = {"HOME": str(home), "PATH": CRON_PATH, "GIT_CONFIG_NOSYSTEM": "1"}
    return home, aufrufe, quelle, plugin, basis


def _protokoll(befehl, home):
    ziel = re.search(r">>\s*(\S+)", befehl).group(1)
    ziel = ziel.replace("$HOME", str(home)).replace("${HOME}", str(home))
    if ziel.startswith("~/"):
        ziel = str(home) + ziel[1:]
    return Path(ziel)


@flock_noetig
def test_einrichtung_auf_leerem_home_per_cron(tmp_path):
    assert SKRIPT.is_file(), f"Taktgeber fehlt im Plugin: {SKRIPT}"
    zeile = _cron_zeile()
    assert zeile, "keine Cron-Zeile mit dirigent-takt.sh in docs/dirigent.md"
    # herdr-Attrappe dort, wo das Skript sie unter Cron-PATH selbst sucht
    home, aufrufe, quelle, plugin, basis = _installation(tmp_path, "<HOME>/.local/bin")

    erster = subprocess.run(
        ["bash", str(plugin / "scripts" / "dirigent-takt.sh")],
        env={**basis, "DIRIGENT_TAKT_REPO": str(quelle)},
        capture_output=True, text=True, timeout=60)
    assert erster.returncode == 0, erster.stdout + erster.stderr
    checkout = home / ".openspec" / "dirigent" / "agent-os-openspec"
    assert (checkout / "scripts" / "dirigent-takt.sh").is_file()
    stempel = home / "backups" / "dirigent-takt.success"
    assert stempel.exists()
    assert (home / ".openspec" / "dirigent" / "takt.lock").exists()
    os.utime(stempel, (1_000_000, 1_000_000))

    # Cron-Zeile aus der Doku unter Cron-Umgebung ausfuehren (sh, PATH=/usr/bin:/bin)
    befehl = re.sub(r"^([0-9*/,-]+\s+){5}", "", zeile)
    cron = subprocess.run(["/bin/sh", "-c", befehl], env=basis, cwd=str(home),
                          capture_output=True, text=True, timeout=60)
    assert cron.returncode == 0, befehl + "\n" + cron.stdout + cron.stderr
    assert stempel.stat().st_mtime != 1_000_000, "Cron-Lauf hat den Erfolgsstempel nicht gesetzt"
    assert aufrufe.read_text().splitlines() == ["dirigent run", "dirigent run"]

    protokoll = _protokoll(befehl, home)
    assert protokoll.is_file() and protokoll.read_text().strip(), f"kein Protokoll: {protokoll}"


@flock_noetig
def test_einrichtung_mit_herdr_ausserhalb_der_standardorte(tmp_path):
    """Adversary F001: herdr weder in /usr/bin:/bin noch in ~/.local/bin. Der dokumentierte
    Weg (PATH=<herdr-Ordner>:... vor Erstlauf und Cron-Zeile) muss funktionieren."""
    assert SKRIPT.is_file(), f"Taktgeber fehlt im Plugin: {SKRIPT}"
    erstlauf = _erstlauf_mit_herdr_ordner()
    assert erstlauf, "kein Erstlauf `PATH=<herdr-Ordner>:... bash <Skriptpfad>` in der Doku"
    zeile = _cron_zeile(mit_path=True)
    assert zeile, "keine Cron-Zeile mit PATH=<herdr-Ordner> in der Doku"
    assert "PATH=<herdr-Ordner>:/usr/bin:/bin " in zeile, zeile

    herdr_ordner = tmp_path / "opt" / "herdr" / "bin"
    home, aufrufe, quelle, plugin, basis = _installation(tmp_path, herdr_ordner)
    assert not (home / ".local" / "bin" / "herdr").exists()

    befehl = (erstlauf.replace("<herdr-Ordner>", str(herdr_ordner))
              .replace("<Skriptpfad>", str(plugin / "scripts" / "dirigent-takt.sh")))
    erster = subprocess.run(["/bin/sh", "-c", befehl],
                            env={**basis, "DIRIGENT_TAKT_REPO": str(quelle)}, cwd=str(home),
                            capture_output=True, text=True, timeout=60)
    assert erster.returncode == 0, befehl + "\n" + erster.stdout + erster.stderr
    stempel = home / "backups" / "dirigent-takt.success"
    assert stempel.exists()
    os.utime(stempel, (1_000_000, 1_000_000))

    befehl = re.sub(CRON_RE, "", zeile).replace("<herdr-Ordner>", str(herdr_ordner))
    cron = subprocess.run(["/bin/sh", "-c", befehl], env=basis, cwd=str(home),
                          capture_output=True, text=True, timeout=60)
    assert cron.returncode == 0, befehl + "\n" + cron.stdout + cron.stderr
    assert stempel.stat().st_mtime != 1_000_000, "Cron-Lauf hat den Erfolgsstempel nicht gesetzt"
    assert aufrufe.read_text().splitlines() == ["dirigent run", "dirigent run"]
    protokoll = _protokoll(befehl, home)
    assert protokoll.is_file() and "ok:" in protokoll.read_text(), f"kein Protokoll: {protokoll}"


def _plugin_finder():
    for teil in re.findall(r"`([^`]*plugins/cache[^`]*)`", DOKU.read_text()):
        if teil.lstrip().startswith("ls "):
            return teil
    return None


def test_doku_findet_skript_der_neuesten_installierten_version(tmp_path):
    """Adversary F002: alte Plugin-Versionen ohne Skript duerfen nicht herauskommen."""
    befehl = _plugin_finder()
    assert befehl, "kein ls-Befehl auf ~/.claude/plugins/cache in der Doku"
    cache = tmp_path / ".claude" / "plugins" / "cache" / "markt" / "agent-os-openspec"
    for version, mit_skript in (("4.9.0", True), ("4.55.1", False), ("4.56.0", True)):
        (cache / version).mkdir(parents=True)
        if mit_skript:
            _ausfuehrbar(cache / version / "scripts" / "dirigent-takt.sh", "#!/bin/bash\n")
    r = subprocess.run(["/bin/sh", "-c", befehl], env={"HOME": str(tmp_path), "PATH": CRON_PATH},
                       capture_output=True, text=True, timeout=10)
    zeilen = r.stdout.split()
    assert zeilen == [str(cache / "4.56.0" / "scripts" / "dirigent-takt.sh")], (befehl, r.stdout, r.stderr)


def test_doku_nennt_curl_und_prozent_in_crontab():
    text = DOKU.read_text()
    assert "curl" in text
    assert "%" in text and "crontab" in text
    assert "HERDR_BIN_PATH` in der Cron-Zeile" not in text


# --- Befehlstext dirigent.md ohne Schleife (#896 AC-5, bleibt) -----------------------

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
