"""Tests fuer den Plugin-Aufraeumer (#1664): Fassungen und .trash auf den Macs."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "core" / "hooks" / "plugin_cleanup.py"
INSTALLER = ROOT / "scripts" / "install_plugin_cleanup_service.sh"
PLIST = ROOT / "scripts" / "launchd" / "com.henemm.plugin-cleanup.plist"

H = 3600
DEAD_PID = 2_999_999


def mk_version(cache, name, age_h=None, pids=()):
    d = cache / name
    d.mkdir(parents=True)
    (d / "datei.txt").write_text("x" * 100)
    if age_h is not None:
        ms = int((time.time() - age_h * H) * 1000)
        (d / ".orphaned_at").write_text(str(ms))
    if pids:
        (d / ".in_use").mkdir()
        for p in pids:
            (d / ".in_use" / str(p)).write_text("")
    return d


@pytest.fixture
def env(tmp_path):
    cache = tmp_path / "cache" / "henemm-private" / "agent-os-openspec"
    cache.mkdir(parents=True)
    trash = tmp_path / "trash"
    trash.mkdir()
    inst = tmp_path / "installed_plugins.json"
    e = {
        "cache": cache, "trash": trash, "inst": inst, "tmp": tmp_path,
    }
    return e


def write_installed(env, *names):
    entries = [{"scope": "user", "installPath": str(env["cache"] / n)} for n in names]
    env["inst"].write_text(json.dumps(
        {"version": 2, "plugins": {"agent-os-openspec@henemm-private": entries}}))


def run(env):
    e = dict(os.environ)
    e.update({
        "PLUGIN_CLEANUP_CACHE": str(env["cache"]),
        "PLUGIN_CLEANUP_INSTALLED": str(env["inst"]),
        "PLUGIN_CLEANUP_TRASH": str(env["trash"]),
    })
    return subprocess.run([sys.executable, str(SCRIPT)], env=e,
                          capture_output=True, text=True, timeout=60)


def old_set(env):
    """Fuenf alte Fassungen 1.0.1..1.0.5; 1.0.3..1.0.5 sind die neuesten drei."""
    return [mk_version(env["cache"], f"1.0.{i}", age_h=48) for i in range(1, 6)]


def test_ac1_alte_unbenutzte_fassung_wird_geloescht(env):
    v = old_set(env)
    write_installed(env, "1.0.5")
    r = run(env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not v[0].exists() and not v[1].exists()


def test_ac2_junge_lebende_und_eingetragene_bleiben(env):
    old_set(env)
    jung = mk_version(env["cache"], "0.9.1", age_h=2)
    lebend = mk_version(env["cache"], "0.9.2", age_h=48, pids=[os.getpid()])
    eingetragen = mk_version(env["cache"], "0.9.3", age_h=48)
    write_installed(env, "1.0.5", "0.9.3")
    r = run(env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert jung.exists() and lebend.exists() and eingetragen.exists()


def test_ac3_neueste_drei_bleiben(env):
    v = old_set(env)
    write_installed(env, "1.0.5")
    run(env)
    assert v[2].exists() and v[3].exists() and v[4].exists()


@pytest.mark.parametrize("modus", ["fehlt", "kaputt", "ohne_cache_eintrag"])
def test_ac4_ohne_lesbare_installationsliste_wird_nichts_geloescht(env, modus):
    v = old_set(env)
    if modus == "kaputt":
        env["inst"].write_text("{nicht json")
    elif modus == "ohne_cache_eintrag":
        env["inst"].write_text(json.dumps({"plugins": {"anderes@x": [
            {"installPath": "/woanders/1.0.0"}]}}))
    r = run(env)
    assert r.returncode == 1
    assert all(d.exists() for d in v)


def test_ac5_nur_von_lebenden_gehalten_wird_gemeldet(env):
    old_set(env)
    lebend = mk_version(env["cache"], "0.9.2", age_h=48, pids=[os.getpid()])
    write_installed(env, "1.0.5")
    r = run(env)
    assert lebend.exists()
    assert str(os.getpid()) in r.stdout
    assert "1" in r.stdout


def test_ac6_alter_trash_wird_geloescht_junger_bleibt(env):
    alt = env["trash"] / "henemm-private.bak"
    alt.mkdir()
    (alt / "a.txt").write_text("a")
    jung = env["trash"] / "neu.bak"
    jung.mkdir()
    (jung / "a.txt").write_text("a")
    t = time.time() - 48 * H
    os.utime(alt, (t, t))
    write_installed(env, "1.0.5")
    mk_version(env["cache"], "1.0.5", age_h=None)
    r = run(env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not alt.exists() and jung.exists()


def git(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@x",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@x"})


def make_repo(env, name, mode):
    remote = env["tmp"] / f"remote-{name}.git"
    git(env["tmp"], "init", "--bare", "-b", "main", str(remote))
    repo = env["trash"] / name
    git(env["tmp"], "init", "-b", "main", str(repo))
    (repo / "f.txt").write_text("1")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "eins")
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-u", "origin", "main")
    if mode == "ungepusht":
        (repo / "f.txt").write_text("2")
        git(repo, "commit", "-am", "zwei")
    elif mode == "dirty":
        (repo / "f.txt").write_text("2")
    elif mode == "ohne_remote":
        git(repo, "remote", "remove", "origin")
    t = time.time() - 48 * H
    os.utime(repo, (t, t))
    return repo


def test_ac6_sauberes_gepushtes_repo_wird_geloescht(env):
    repo = make_repo(env, "sauber.bak", "sauber")
    write_installed(env, "1.0.5")
    mk_version(env["cache"], "1.0.5")
    r = run(env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert not repo.exists()


@pytest.mark.parametrize("mode", ["ungepusht", "dirty", "ohne_remote"])
def test_ac7_riskantes_repo_bleibt_und_wird_gemeldet(env, mode):
    repo = make_repo(env, "risiko.bak", mode)
    write_installed(env, "1.0.5")
    mk_version(env["cache"], "1.0.5")
    r = run(env)
    assert repo.exists()
    assert "risiko.bak" in r.stdout


def test_ac8_installer_legt_launchd_eintrag_an(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    bindir = tmp_path / "bin"
    bindir.mkdir()
    logf = tmp_path / "launchctl.log"
    fake = bindir / "launchctl"
    fake.write_text(f'#!/bin/sh\necho "$@" >> {logf}\n')
    fake.chmod(0o755)
    e = {**os.environ, "HOME": str(home), "PATH": f"{bindir}:{os.environ['PATH']}"}
    r = subprocess.run(["bash", str(INSTALLER), str(SCRIPT)], env=e,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    plist = home / "Library" / "LaunchAgents" / "com.henemm.plugin-cleanup.plist"
    text = plist.read_text()
    assert "com.henemm.plugin-cleanup" in text
    assert "<key>StartInterval</key>" in text and "<integer>3600</integer>" in text
    assert "Library/Logs/plugin-cleanup.log" in text
    assert "__" not in text
    assert "bootstrap" in logf.read_text()
    assert PLIST.exists()


def test_f001_verschachteltes_riskantes_repo_haelt_trash_eintrag(env):
    huelle = env["trash"] / "huelle.bak"
    huelle.mkdir()
    remote = env["tmp"] / "remote-innen.git"
    git(env["tmp"], "init", "--bare", "-b", "main", str(remote))
    repo = huelle / "unter" / "innen"
    git(env["tmp"], "init", "-b", "main", str(repo))
    (repo / "f.txt").write_text("1")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "eins")
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-u", "origin", "main")
    (repo / "f.txt").write_text("2")
    t = time.time() - 48 * H
    os.utime(huelle, (t, t))
    write_installed(env, "1.0.5")
    mk_version(env["cache"], "1.0.5")
    r = run(env)
    assert repo.exists()
    assert "huelle.bak" in r.stdout


def test_f002_nicht_ascii_ziffer_in_in_use_gilt_als_lebend(env):
    old_set(env)
    komisch = mk_version(env["cache"], "0.9.2", age_h=48, pids=["\u00b2"])
    write_installed(env, "1.0.5")
    r = run(env)
    assert "Traceback" not in r.stderr, r.stderr
    assert r.returncode == 0, r.stdout + r.stderr
    assert komisch.exists()


def test_loeschen_wiederholt_bei_nicht_leer(tmp_path, monkeypatch):
    """Neustart-Race: rmtree scheitert einmal an ENOTEMPTY, der Lauf versucht es erneut."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("plugin_cleanup_retry", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    d = tmp_path / "v"
    d.mkdir()
    (d / "a.txt").write_text("x")
    real = mod.shutil.rmtree
    calls = []

    def flaky(p, *a, **k):
        calls.append(1)
        if len(calls) == 1:
            raise OSError(66, "Directory not empty")
        return real(p, *a, **k)

    monkeypatch.setattr(mod.shutil, "rmtree", flaky)
    monkeypatch.setattr(mod.time, "sleep", lambda s: None)
    mod.remove(d)
    assert not d.exists() and len(calls) == 2
