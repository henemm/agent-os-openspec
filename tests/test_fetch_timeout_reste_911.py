"""Tests fuer #911: Reste eines abgebrochenen `git fetch` entfernen.

`session_banner._git` beendet einen zu langsamen Fetch hart. Die halb
geschriebenen `tmp_*`-Dateien unter `objects/` sollen danach geloescht sein,
fremde Dateien bleiben. Zuordnung ueber offene Dateien der eigenen
Prozessgruppe (Spec docs/specs/fast/fix-911-tmp-pack.md).

Ausschliesslich Wegwerf-Repos in tmp_path. Der Timeout wird sicher erzwungen:
`remote.origin.uploadpack` zeigt auf ein Wrapper-Script, das die Pack-Daten
nach den ersten 256 KB nur noch tropfenweise weitergibt. Der Fetch schreibt so
garantiert gerade `objects/pack/tmp_pack_*`, wenn der Timeout zuschlaegt.

Schnittstelle fuer die Tests (Vertrag mit der Implementierung):
- `lsof` wird ueber PATH aufgerufen (Fake-`lsof` per PATH simulierbar).
- Das Modul-Attribut `_PROC_ROOT` (Default "/proc") wird zur Laufzeit gelesen;
  die Tests biegen es auf einen leeren Ordner um, damit auch unter Linux der
  `lsof`-Weg geprueft wird ("kein /proc").
"""

import os
import shutil
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import session_banner  # noqa: E402

pytestmark = pytest.mark.skipif(
    not hasattr(os, "killpg") or shutil.which("git") is None,
    reason="braucht Prozessgruppen und git",
)

GIT = shutil.which("git") or "git"
FETCH_TIMEOUT = 1.5

THROTTLE_PY = r"""
import os, sys, time
fast = 256 * 1024
sent = 0
while True:
    chunk = os.read(0, 4096)
    if not chunk:
        break
    os.write(1, chunk)
    sent += len(chunk)
    if sent > fast:
        time.sleep(0.2)
"""


# --- Hilfen -----------------------------------------------------------------

def _run(args, cwd):
    subprocess.run([GIT, "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   cwd=str(cwd), check=True, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL)


@pytest.fixture(autouse=True)
def _isolierte_git_config(tmp_path, monkeypatch):
    empty = tmp_path / "gitconfig-global"
    empty.write_text("")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(empty))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("GIT_DIR", raising=False)
    monkeypatch.delenv("GIT_WORK_TREE", raising=False)


def _server(tmp_path) -> Path:
    server = tmp_path / "server"
    server.mkdir()
    _run(["init", "-q", "-b", "main"], server)
    (server / "gross.bin").write_bytes(os.urandom(3 * 1024 * 1024))
    _run(["add", "gross.bin"], server)
    _run(["commit", "-q", "-m", "gross"], server)
    return server


def _wrapper(tmp_path, pidfile: Path, hold: "list[Path]" = ()) -> Path:
    """upload-pack-Wrapper: merkt seine PID, haelt `hold` offen, drosselt."""
    throttle = tmp_path / "throttle.py"
    throttle.write_text(THROTTLE_PY)
    lines = ["#!/bin/sh", f"echo $$ > '{pidfile}'"]
    for i, p in enumerate(hold, start=3):
        lines.append(f"exec {i}>>'{p}'")
    lines.append(f"'{GIT}' upload-pack \"$@\" | '{sys.executable}' '{throttle}'")
    script = tmp_path / "upload-pack-wrapper.sh"
    script.write_text("\n".join(lines) + "\n")
    script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return script


def _client(tmp_path, server: Path, wrapper: Path, name="client") -> Path:
    client = tmp_path / name
    client.mkdir()
    _run(["init", "-q", "-b", "main"], client)
    _run(["remote", "add", "origin", f"file://{server}"], client)
    # Immer index-pack (tmp_pack_*), nie unpack-objects.
    _run(["config", "fetch.unpackLimit", "1"], client)
    _run(["config", "transfer.unpackLimit", "1"], client)
    _run(["config", "remote.origin.uploadpack", str(wrapper)], client)
    return client


def _tmp_reste(objects: Path) -> "set[Path]":
    return {p for p in objects.rglob("tmp_*") if p.is_file()}


def _fetch_mit_beobachtung(cwd: Path, objects: Path, timeout=FETCH_TIMEOUT,
                           waehrend=None):
    """`_git(["fetch", ...])` im Thread; sammelt die waehrend des Fetch
    gesehenen tmp_*-Dateien. Gibt (Ergebnis, gesehen, Dauer) zurueck."""
    result = {}

    def run():
        t0 = time.monotonic()
        result["out"] = session_banner._git(["fetch", "-q", "origin"], cwd, timeout)
        result["dauer"] = time.monotonic() - t0

    th = threading.Thread(target=run)
    th.start()
    gesehen: "set[Path]" = set()
    gestartet = False
    while th.is_alive():
        gesehen |= _tmp_reste(objects)
        if waehrend is not None and not gestartet:
            waehrend()
            gestartet = True
        time.sleep(0.02)
    th.join()
    return result.get("out", "FEHLT"), gesehen, result.get("dauer", 99.0)


def _ist_beendet(pidfile: Path, frist=2.0) -> bool:
    pid = int(pidfile.read_text().strip())
    ende = time.monotonic() + frist
    while time.monotonic() < ende:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            return False
        time.sleep(0.05)
    return False


def _fake_bin(tmp_path, lsof_body: "str | None") -> Path:
    """PATH-Ordner mit echtem git und optional einem Fake-`lsof`."""
    fb = tmp_path / "fakebin"
    fb.mkdir()
    (fb / "git").symlink_to(GIT)
    if lsof_body is not None:
        lsof = fb / "lsof"
        lsof.write_text("#!/bin/sh\n" + lsof_body + "\n")
        lsof.chmod(0o755)
    return fb


# --- AC-1 -------------------------------------------------------------------

def test_ac1_eigener_tmp_pack_wird_beim_timeout_geloescht(tmp_path):
    server = _server(tmp_path)
    pidfile = tmp_path / "wrapper.pid"
    client = _client(tmp_path, server, _wrapper(tmp_path, pidfile))
    objects = client / ".git" / "objects"

    out, gesehen, _ = _fetch_mit_beobachtung(client, objects)

    assert out is None
    assert any(p.name.startswith("tmp_pack_") for p in gesehen), \
        "Testaufbau: Fetch hat waehrend des Laufs kein tmp_pack_* geschrieben"
    assert _tmp_reste(objects) == set(), f"Reste geblieben: {_tmp_reste(objects)}"
    assert _ist_beendet(pidfile), "Prozessgruppe des Fetch lebt noch"


# --- AC-2 -------------------------------------------------------------------

def test_ac2_fremde_tmp_reste_bleiben(tmp_path):
    server = _server(tmp_path)
    pidfile = tmp_path / "wrapper.pid"
    client = _client(tmp_path, server, _wrapper(tmp_path, pidfile))
    objects = client / ".git" / "objects"
    alt_pack = objects / "pack" / "tmp_pack_altrest"
    alt_pack.write_bytes(b"alt")
    (objects / "ab").mkdir()
    alt_obj = objects / "ab" / "tmp_obj_altrest"
    alt_obj.write_bytes(b"alt")
    neu_parallel = objects / "pack" / "tmp_pack_parallel"
    holder = {}

    def parallel_starten():
        # Fremder git-Vorgang: neuer als der Fetch-Start, haelt die Datei offen,
        # gehoert aber nicht zur Prozessgruppe des Fetch.
        holder["p"] = subprocess.Popen(
            [sys.executable, "-c",
             "import sys,time; f=open(sys.argv[1],'wb'); f.write(b'x'); f.flush(); time.sleep(30)",
             str(neu_parallel)],
            start_new_session=True)

    try:
        out, gesehen, _ = _fetch_mit_beobachtung(client, objects, waehrend=parallel_starten)
        assert out is None
        assert any(p.name.startswith("tmp_pack_") and p not in (alt_pack, neu_parallel)
                   for p in gesehen), "Testaufbau: kein eigenes tmp_pack_* gesehen"
        assert alt_pack.exists()
        assert alt_obj.exists()
        assert neu_parallel.exists()
    finally:
        if "p" in holder:
            holder["p"].kill()
            holder["p"].wait()


# --- AC-3 / AC-6 ------------------------------------------------------------

@pytest.mark.parametrize("lsof_body", [
    None,                              # lsof fehlt
    "exit 1",                          # lsof scheitert
    "echo 'kein lsof-Format'; exit 0", # lsof liefert Unsinn
])
def test_ac3_ermittlung_scheitert_nichts_geloescht_gruppe_beendet(tmp_path, monkeypatch, lsof_body):
    server = _server(tmp_path)
    pidfile = tmp_path / "wrapper.pid"
    client = _client(tmp_path, server, _wrapper(tmp_path, pidfile))
    objects = client / ".git" / "objects"
    monkeypatch.setattr(session_banner, "_PROC_ROOT", str(tmp_path / "kein-proc"), raising=False)
    monkeypatch.setenv("PATH", str(_fake_bin(tmp_path, lsof_body)))

    out, gesehen, _ = _fetch_mit_beobachtung(client, objects)

    assert out is None
    eigene = {p for p in gesehen if p.name.startswith("tmp_pack_")}
    assert eigene, "Testaufbau: kein tmp_pack_* gesehen"
    assert eigene <= _tmp_reste(objects), "ohne Zuordnung darf nichts geloescht werden"
    assert _ist_beendet(pidfile), "Prozessgruppe muss trotzdem enden"


def test_ac3_ac6_haengendes_lsof_begrenzt_und_nichts_geloescht(tmp_path, monkeypatch):
    server = _server(tmp_path)
    pidfile = tmp_path / "wrapper.pid"
    client = _client(tmp_path, server, _wrapper(tmp_path, pidfile))
    objects = client / ".git" / "objects"
    monkeypatch.setattr(session_banner, "_PROC_ROOT", str(tmp_path / "kein-proc"), raising=False)
    # Absoluter Pfad: unter PATH=fakebin gibt es kein `sleep` (sonst endet lsof sofort).
    monkeypatch.setenv("PATH", str(_fake_bin(tmp_path, "exec /bin/sleep 30")))

    out, gesehen, dauer = _fetch_mit_beobachtung(client, objects, timeout=1.0)

    assert out is None
    eigene = {p for p in gesehen if p.name.startswith("tmp_pack_")}
    assert eigene, "Testaufbau: kein tmp_pack_* gesehen"
    assert eigene <= _tmp_reste(objects)
    assert _ist_beendet(pidfile), "Prozessgruppe muss trotzdem enden (nie angehalten zurueck)"
    # Timeout 1.0 s + rund 1 s Aufraeumen; grosszuegiger Puffer gegen Rechnerlast (#1509)
    assert dauer < 1.0 + 10, f"Aufraeumen zu langsam: {dauer:.2f} s"


# --- AC-4 -------------------------------------------------------------------

def test_ac4_offene_nicht_tmp_und_fremde_ordner_bleiben(tmp_path):
    server = _server(tmp_path)
    pidfile = tmp_path / "wrapper.pid"
    anderes = tmp_path / "anderes"
    anderes.mkdir()
    _run(["init", "-q"], anderes)
    client_dir = tmp_path / "client"
    objects = client_dir / ".git" / "objects"
    # Pfade vorab festlegen; der Wrapper (in der eigenen Prozessgruppe) haelt sie offen.
    kein_tmp = objects / "pack" / "behalten.pack"
    tmp_ausserhalb_objects = client_dir / ".git" / "tmp_ausserhalb"
    tmp_anderes_repo = anderes / ".git" / "objects" / "pack" / "tmp_pack_anderes"
    client = _client(tmp_path, server,
                     _wrapper(tmp_path, pidfile,
                              hold=[kein_tmp, tmp_ausserhalb_objects, tmp_anderes_repo]))
    assert client == client_dir

    out, gesehen, _ = _fetch_mit_beobachtung(client, objects)

    assert out is None
    assert kein_tmp.exists()
    assert tmp_ausserhalb_objects.exists()
    assert tmp_anderes_repo.exists()
    assert _ist_beendet(pidfile)


# --- AC-5 -------------------------------------------------------------------

def test_ac5_worktree_loescht_reste_im_gemeinsamen_objects(tmp_path):
    server = _server(tmp_path)
    pidfile = tmp_path / "wrapper.pid"
    client = _client(tmp_path, server, _wrapper(tmp_path, pidfile))
    (client / "readme").write_text("x")
    _run(["add", "readme"], client)
    _run(["commit", "-q", "-m", "init"], client)
    wt = tmp_path / "wt"
    _run(["worktree", "add", "-q", "-b", "wt", str(wt)], client)
    objects = client / ".git" / "objects"

    out, gesehen, _ = _fetch_mit_beobachtung(wt, objects)

    assert out is None
    assert any(p.name.startswith("tmp_pack_") for p in gesehen), \
        "Testaufbau: kein tmp_pack_* im gemeinsamen objects gesehen"
    assert _tmp_reste(objects) == set(), f"Reste geblieben: {_tmp_reste(objects)}"
    assert _ist_beendet(pidfile)


# --- F001: Aufrufer stirbt zwischen SIGSTOP und SIGKILL ----------------------

CALLER_PY = r"""
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import session_banner
session_banner._PROC_ROOT = sys.argv[3]
session_banner._git(["fetch", "-q", "origin"], Path(sys.argv[2]), 1.0)
"""


def _killpg_quiet(pid: int) -> None:
    import signal
    try:
        os.killpg(os.getpgid(pid), signal.SIGKILL)
    except Exception:
        pass


def test_f001_getoeteter_aufrufer_laesst_keine_angehaltene_gruppe_zurueck(tmp_path):
    server = _server(tmp_path)
    pidfile = tmp_path / "wrapper.pid"
    client = _client(tmp_path, server, _wrapper(tmp_path, pidfile))
    marker = tmp_path / "lsof-laeuft"
    fb = _fake_bin(tmp_path, f"echo x > '{marker}'\nexec /bin/sleep 30")
    env = dict(os.environ, PATH=str(fb))
    caller = subprocess.Popen(
        [sys.executable, "-c", CALLER_PY, str(HOOKS_DIR), str(client), str(tmp_path / "kein-proc")],
        env=env, start_new_session=True,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        ende = time.monotonic() + 15
        while not marker.exists() and time.monotonic() < ende and caller.poll() is None:
            time.sleep(0.02)
        assert marker.exists(), "Testaufbau: lsof wurde nicht aufgerufen"
        caller.kill()  # Hook stirbt, waehrend die Fetch-Gruppe angehalten ist
        caller.wait()
        assert _ist_beendet(pidfile, frist=6.0), "Fetch-Gruppe bleibt angehalten zurueck"
    finally:
        if caller.poll() is None:
            caller.kill()
            caller.wait()
        try:  # haengendes Fake-lsof: Gruppe des Aufrufers (pgid == caller.pid)
            os.killpg(caller.pid, 9)
        except Exception:
            pass
        if pidfile.exists():
            _killpg_quiet(int(pidfile.read_text().strip()))


def test_f001_ohne_waechter_kein_anhalten_nichts_geloescht(tmp_path, monkeypatch):
    server = _server(tmp_path)
    pidfile = tmp_path / "wrapper.pid"
    client = _client(tmp_path, server, _wrapper(tmp_path, pidfile))
    objects = client / ".git" / "objects"
    monkeypatch.setattr(session_banner, "_start_waechter", lambda pgid: None)

    out, gesehen, _ = _fetch_mit_beobachtung(client, objects)

    assert out is None
    eigene = {p for p in gesehen if p.name.startswith("tmp_pack_")}
    assert eigene, "Testaufbau: kein tmp_pack_* gesehen"
    assert eigene <= _tmp_reste(objects)
    assert _ist_beendet(pidfile)


# --- F002: Nicht-ASCII-Pfade unter LC_ALL=C ----------------------------------

def test_f002_nicht_ascii_pfad_unter_c_locale(tmp_path, monkeypatch):
    basis = tmp_path / "Müller Prüfung"
    basis.mkdir()
    server = _server(basis)
    pidfile = tmp_path / "wrapper.pid"
    # Wrapper ohne Leerzeichen im Pfad (git startet uploadpack ueber die Shell).
    client = _client(basis, server, _wrapper(tmp_path, pidfile))
    objects = client / ".git" / "objects"
    monkeypatch.setattr(session_banner, "_PROC_ROOT", str(tmp_path / "kein-proc"), raising=False)
    monkeypatch.setenv("LC_ALL", "C")
    monkeypatch.setenv("LANG", "C")

    out, gesehen, _ = _fetch_mit_beobachtung(client, objects)

    assert out is None
    assert any(p.name.startswith("tmp_pack_") for p in gesehen), "Testaufbau: kein tmp_pack_*"
    assert _tmp_reste(objects) == set(), f"Reste geblieben: {_tmp_reste(objects)}"


# --- Unveraendert: erfolgreicher Fetch --------------------------------------

def test_erfolgreicher_fetch_wie_bisher(tmp_path):
    server = _server(tmp_path)
    client = tmp_path / "client"
    client.mkdir()
    _run(["init", "-q", "-b", "main"], client)
    _run(["remote", "add", "origin", f"file://{server}"], client)

    out = session_banner._git(["fetch", "-q", "origin"], client, 20)

    assert out == ""
    assert session_banner._git(["rev-parse", "origin/main"], client, 5)
