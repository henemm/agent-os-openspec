"""#1734: Arbeitskopien fertiger Sitzungen entfernen, ungesicherte und offene Arbeit nie.

Echte Git-Repos in tmp_path; `gh`, `lsof` und `hc` sind Fake-Skripte im PATH.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS))
import arbeitskopien as ak  # noqa: E402
import selbst_schliessen as ss  # noqa: E402

TOT = 2 ** 22 + 12345  # liegt ueber der hoechsten PID von macOS und Linux


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def _skript(pfad, text):
    pfad.write_text(text)
    pfad.chmod(0o755)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    for k in [k for k in os.environ if k.startswith("GIT_")]:
        monkeypatch.delenv(k)
    home = tmp_path / "home"
    (home / ".claude" / "sessions").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(home))
    (home / ".gitconfig").write_text("[user]\nname=t\nemail=t@example.com\n[init]\ndefaultBranch=main\n")
    fake = tmp_path / "bin"
    fake.mkdir()
    (tmp_path / "pulls.json").write_text("[]")
    _skript(fake / "gh", f'#!/bin/sh\necho "$@" >> {tmp_path}/gh.log\ncat {tmp_path}/pulls.json\n')
    (tmp_path / "cwds").write_text("")
    _skript(fake / "lsof", f'#!/bin/sh\nprintf "p$PPID\\nfcwd\\nn/\\n"\ncat {tmp_path}/cwds\nexit 1\n')
    monkeypatch.setenv("PATH", f"{fake}:/usr/bin:/bin:{Path(sys.executable).parent}")
    git(tmp_path, "init", "-q", "--bare", "srv.git")
    main = tmp_path / "haupt"
    git(tmp_path, "clone", "-q", str(tmp_path / "srv.git"), str(main))
    (main / "a.txt").write_text("a\n")
    (main / ".gitignore").write_text(".venv/\nbuild/\n*.log\nlokal.cfg\nnotizen/\n")
    git(main, "add", "-A")
    git(main, "commit", "-qm", "eins")
    git(main, "push", "-q", "origin", "main")
    git(main, "remote", "set-head", "origin", "main")
    return main.resolve()


def kopie(main, name="k1", commit=False, alt=True):
    pfad = main / ".claude" / "worktrees" / name
    git(main, "worktree", "add", "-q", "-b", f"worktree-{name}", str(pfad), "origin/main")
    if commit:
        (pfad / "neu.txt").write_text(name)
        git(pfad, "add", "-A")
        git(pfad, "commit", "-qm", name)
    if alt:
        altern(pfad)
    return pfad


def altern(pfad):
    gitdir = Path(git(pfad, "rev-parse", "--absolute-git-dir"))
    for f in [pfad, *(p for p in gitdir.rglob("*") if p.is_file())]:
        os.utime(f, (time.time() - 90000,) * 2)


def gemergt(main, sha, base="main", merged="2027-01-01T00:00:00Z"):
    (main.parent / "pulls.json").write_text(json.dumps(
        [{"merged_at": merged, "base": {"ref": base}, "head": {"sha": sha}}]))


def zweige(main):
    return git(main, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()


def lauf(main, **kw):
    return {Path(p).name: grund for p, grund in ak.aufraeumen(main, **kw)}


# --- wird entfernt ---------------------------------------------------------------

def test_sauber_und_enthalten_wird_samt_zweig_entfernt(repo):
    p = kopie(repo)
    for ordner in (".venv", "build", "__pycache__"):
        (p / ordner).mkdir()
        (p / ordner / "x").write_text("x")
    altern(p)
    assert lauf(repo) == {"k1": None}
    assert not p.exists() and zweige(repo) == ["main"]


def test_squash_ueber_gemergten_pr_wird_entfernt(repo):
    p = kopie(repo, commit=True)
    gemergt(repo, git(p, "rev-parse", "HEAD"))
    assert lauf(repo) == {"k1": None}
    assert not p.exists() and zweige(repo) == ["main"]


def test_dry_run_aendert_nichts(repo):
    p = kopie(repo)
    assert lauf(repo, probe=True) == {"k1": None}
    assert p.exists() and "worktree-k1" in zweige(repo)


def test_gleiche_ignorierte_datei_wie_im_hauptordner_haelt_nicht(repo):
    p = kopie(repo)
    for o in (repo, p):
        (o / "lokal.cfg").write_text("X=1")
        (o / "notizen").mkdir()
        (o / "notizen" / "n.md").write_text("gleich")
    altern(p)
    assert lauf(repo) == {"k1": None}


def _schreibe(ordner, dateien):
    for name, text in dateien.items():
        (ordner / name).parent.mkdir(parents=True, exist_ok=True)
        (ordner / name).write_text(text)


LAUFZEIT = {".claude/gate-events.jsonl": "{}", ".claude/herdr_plan_pane.log": "x",
            ".claude/active_workflow": "w", ".claude/context_usage/s.json": "{}",
            ".claude/stop_lock.json": "{}", ".claude/settings.local.json": json.dumps(
                {"enabledPlugins": {"agent-os-openspec@henemm-private": True},
                 "env": {"OPENSPEC_ACTIVE_WORKFLOW": "w"}})}


@pytest.mark.parametrize("ignoriert", [".claude/\n", "*.log\n", ""])
def test_laufzeitdateien_des_plugins_halten_nicht(repo, ignoriert):
    (repo / ".git" / "info" / "exclude").write_text(ignoriert + "*.egg-info/\n")
    p = kopie(repo)
    _schreibe(p, {**LAUFZEIT, "src/x.egg-info/PKG-INFO": "x"})
    altern(p)
    assert lauf(repo) == {"k1": None}


def test_frueher_versionierter_pycache_haelt_nicht(repo):
    _schreibe(repo, {"h/__pycache__/a.pyc": "1", "h/__pycache__/b.pyc": "1"})
    git(repo, "add", "-f", "h")
    git(repo, "commit", "-qm", "pyc")
    git(repo, "push", "-q", "origin", "main")
    p = kopie(repo)
    (p / "h/__pycache__/a.pyc").write_text("2")
    (p / "h/__pycache__/b.pyc").unlink()
    altern(p)
    assert lauf(repo) == {"k1": None}


# --- bleibt ----------------------------------------------------------------------

@pytest.mark.parametrize("dateien", [
    {".claude/notiz.md": "x"}, {".claude/agents/neu.md": "x"}, {"sub/.claude/active_workflow": "x"},
    {".claude/scheduled_tasks.json": "x"}, {".claude/dist/idee.md": "x"},
    {".claude/settings.local.json": '{"env": {"TOKEN": "x"}}'},
    {".claude/settings.local.json": '{"permissions": {"allow": ["Bash(ls)"]}}'},
    {".claude/settings.local.json": '{"disableAllHooks": false}'}, {"venv/manager.py": "x"},
    {".claude/settings.local.json": "kaputt"}, {".claude/settings.local.json": "[1]"}])
@pytest.mark.parametrize("ignoriert", [".claude/\n", ""])
def test_eigenes_neben_laufzeitdateien_bleibt(repo, dateien, ignoriert):
    (repo / ".git" / "info" / "exclude").write_text(ignoriert)
    p = kopie(repo)
    _schreibe(p, {**LAUFZEIT, **dateien})
    altern(p)
    assert next(iter(dateien)) in _bleibt(repo, p)


def test_inhalt_im_nicht_eingerichteten_untermodul_bleibt(repo):
    sha = git(repo, "rev-parse", "HEAD")
    git(repo, "update-index", "--add", "--cacheinfo", f"160000,{sha},vendor/sub")
    git(repo, "commit", "-qm", "sub")
    git(repo, "push", "-q", "origin", "main")
    leer, p = kopie(repo, "k2"), kopie(repo)
    _schreibe(p, {"vendor/sub/notiz.txt": "x"})
    altern(p)
    assert "vendor/sub" in _bleibt(repo, p)
    assert not leer.exists()


def test_symlink_aus_dem_hauptordner_ist_kein_zweites_exemplar(repo):
    p = kopie(repo)
    _schreibe(p, {"notizen/n.md": "x"})
    (repo / "notizen").symlink_to(p / "notizen")
    altern(p)
    _bleibt(repo, p)


def test_waehrend_der_pruefung_entstandenes_bleibt(repo):
    p = kopie(repo)
    lsof = repo.parent / "bin" / "lsof"
    _skript(lsof, lsof.read_text().replace("#!/bin/sh\n", f"#!/bin/sh\necho x > {p}/spaet.txt\n"))
    assert "spaet.txt" in _bleibt(repo, p)


def test_wachhalter_von_claude_code_haelt_nicht(repo):
    p = kopie(repo)
    (repo.parent / "cwds").write_text(f"p77\nccaffeinate\nfcwd\nn{p}\n")
    assert lauf(repo) == {"k1": None}


def _bleibt(repo, p, **kw):
    sha = git(p, "rev-parse", "HEAD")
    grund = lauf(repo, **kw)[p.name]
    assert grund, "haette bleiben muessen"
    assert p.exists() and git(p, "rev-parse", "HEAD") == sha
    return grund


def test_nicht_ausgelieferter_commit_bleibt(repo):
    assert "ausgeliefert" in _bleibt(repo, kopie(repo, commit=True))


@pytest.mark.parametrize("kw", [{"base": "release"}, {"merged": None}])
def test_pr_offen_oder_in_anderen_zweig_bleibt(repo, kw):
    p = kopie(repo, commit=True)
    gemergt(repo, git(p, "rev-parse", "HEAD"), **kw)
    _bleibt(repo, p)


def test_commit_nach_dem_gemergten_stand_bleibt(repo):
    p = kopie(repo, commit=True)
    gemergt(repo, git(p, "rev-parse", "HEAD"))
    (p / "neu.txt").write_text("spaeter")
    git(p, "commit", "-qam", "spaeter")
    altern(p)
    _bleibt(repo, p)


@pytest.mark.parametrize("was", ["geaendert", "vorgemerkt", "geloescht", "neu", "log", "lokal",
                                 "notizen", "versteckt", "umlaut"])
def test_ungesicherte_arbeit_bleibt(repo, was):
    p = kopie(repo)
    if was == "geaendert":
        (p / "a.txt").write_text("b\n")
    elif was == "vorgemerkt":
        (p / "a.txt").write_text("b\n")
        git(p, "add", "-A")
    elif was == "geloescht":
        (p / "a.txt").unlink()
    elif was == "neu":
        (p / "idee.md").write_text("x")
    elif was == "umlaut":
        (p / "Übergröße neu.md").write_text("x")
    elif was == "log":
        (p / "messung.log").write_text("x")
    elif was == "lokal":
        (repo / "lokal.cfg").write_text("X=1")
        (p / "lokal.cfg").write_text("X=2")
    elif was == "notizen":
        for o in (repo, p):
            (o / "notizen").mkdir()
            (o / "notizen" / "n.md").write_text("x")
        (p / "notizen" / "nur-hier.md").write_text("x")
    else:
        git(p, "update-index", "--assume-unchanged", "a.txt")
        (p / "a.txt").write_text("b\n")
    altern(p)
    _bleibt(repo, p)


def test_build_ordner_zaehlt_nur_ignoriert_als_wegwerfbar(repo):
    p = kopie(repo)
    (p / "dist").mkdir()
    (p / "dist" / "x").write_text("x")
    altern(p)
    _bleibt(repo, p)


def test_laufender_rebase_bleibt(repo):
    p = kopie(repo)
    (Path(git(p, "rev-parse", "--absolute-git-dir")) / "rebase-merge").mkdir()
    _bleibt(repo, p)


@pytest.mark.parametrize("grund", [
    "claude session x (pid 1 start 7)",
    f"aufheben (pid {TOT} start 7)", f"claude session x (pid {TOT} start 7) behalten (wichtig)",
    "bewusst", ""], ids=["lebt", "fremd", "anhang", "text", "leer"])
def test_gesperrte_bleibt(repo, grund):
    p = kopie(repo)
    git(repo, "worktree", "lock", "--reason", grund, str(p))
    assert "gesperrt" in _bleibt(repo, p)


def test_sperre_einer_abgestuerzten_sitzung_haelt_nicht(repo):
    """Claude Code sperrt je Sitzung; stirbt sie, loest niemand mehr die Sperre."""
    p, frisch, offen = kopie(repo), kopie(repo, "k2", alt=False), kopie(repo, "k3", commit=True)
    for k in (p, frisch, offen):
        git(repo, "worktree", "lock", "--reason", f"claude session x (pid {TOT} start 7)", str(k))
    lauf(repo)
    assert not p.exists() and frisch.exists() and offen.exists()


def test_prozess_darin_bleibt(repo):
    p = kopie(repo)
    (repo.parent / "cwds").write_text(f"p77\nfcwd\nn{p}/unter\n")
    assert "benutzt" in _bleibt(repo, p)


def test_prozessliste_nicht_lesbar_bleibt(repo):
    p = kopie(repo)
    _skript(repo.parent / "bin" / "lsof", "#!/bin/sh\nexit 1\n")
    _bleibt(repo, p)


@pytest.mark.parametrize("wo", ["sessions", "register"])
def test_lebende_sitzung_bleibt(repo, wo):
    p = kopie(repo)
    ordner = Path.home() / ".claude" / "sessions" if wo == "sessions" \
        else repo / ".claude" / "session-locks"
    ordner.mkdir(exist_ok=True)
    (ordner / "x.json").write_text(json.dumps({"pid": os.getpid(), "cwd": str(p)}))
    _bleibt(repo, p)


def test_gerade_erst_benutzte_bleibt(repo):
    _bleibt(repo, kopie(repo, alt=False))


def test_server_nicht_erreichbar_bleibt(repo):
    p = kopie(repo)
    git(repo, "remote", "set-url", "origin", str(repo.parent / "weg.git"))
    _bleibt(repo, p)


@pytest.mark.parametrize("text", ["worktree:\n  required: true\n  aufraeumen: false  # nein\n",
                                  "worktree: {required: true, aufraeumen: false}\n"])
def test_abgeschaltet_bleibt(repo, text):
    p = kopie(repo)
    (repo / "openspec.yaml").write_text(text)
    _bleibt(repo, p)


def test_arbeitskopie_ausserhalb_des_sitzungsordners_wird_nicht_angefasst(repo):
    p = repo.parent / "fremd"
    git(repo, "worktree", "add", "-q", "-b", "fremd", str(p), "origin/main")
    altern(p)
    assert lauf(repo) == {} and p.exists()


def test_standardzweig_bleibt_erhalten(repo):
    git(repo, "switch", "-qc", "anderswo")
    p = repo / ".claude" / "worktrees" / "k1"
    git(repo, "worktree", "add", "-q", str(p), "main")
    altern(p)
    assert lauf(repo) == {"k1": None}
    assert not p.exists() and "main" in zweige(repo)


# --- Selbstschliessen --------------------------------------------------------------

def _nach(p, pid):
    """Der losgeloeste Ablauf, gestartet aus der Arbeitskopie wie in echt."""
    subprocess.run([sys.executable, str(HOOKS / "arbeitskopien.py"), "nach", str(p), str(pid)],
                   cwd=p, timeout=60, check=True)


def test_nach_dem_schliessen_eigene_frische_und_gesperrte_kopie_weg(repo):
    p = kopie(repo, alt=False)
    frisch = kopie(repo, "k2", alt=False)
    git(repo, "worktree", "lock", "--reason", f"claude session x (pid {TOT} start y)", str(p))
    (repo / ".claude" / "session-locks").mkdir()
    (repo / ".claude" / "session-locks" / "x.json").write_text(
        json.dumps({"pid": TOT, "cwd": str(p), "last_seen": time.time()}))
    _nach(p, TOT)
    assert not p.exists() and frisch.exists()
    assert "k1" in (Path.home() / ".openspec" / "arbeitskopien.log").read_text()


def test_nach_dem_schliessen_fremde_sperre_bleibt(repo):
    p = kopie(repo)
    git(repo, "worktree", "lock", "--reason", "claude session x (pid 1 start y)", str(p))
    _nach(p, TOT)
    assert p.exists()


def test_eigene_gesperrte_mit_ungesichertem_bleibt_gesperrt(repo):
    p = kopie(repo)
    git(repo, "worktree", "lock", "--reason", f"claude session x (pid {TOT} start y)", str(p))
    (p / "idee.md").write_text("x")
    _nach(p, TOT)
    assert (p / "idee.md").exists()
    assert "\nlocked" in git(repo, "worktree", "list", "--porcelain")


def test_nach_dem_schliessen_raeumt_verwaiste_mit_weg(repo):
    p, alt, offen = kopie(repo), kopie(repo, "k2"), kopie(repo, "k3", commit=True)
    _nach(p, TOT)
    assert not p.exists() and not alt.exists() and offen.exists()


def test_solange_die_sitzung_lebt_bleibt_die_kopie(repo, monkeypatch):
    p = kopie(repo)
    monkeypatch.setattr(ak, "WARTE_ENDE_S", 0.1)
    monkeypatch.chdir(p)
    ak.nach_schliessen(str(p), os.getpid())
    assert p.exists()


def test_close_self_entfernt_eigene_kopie_end_to_end(repo):
    p = kopie(repo, alt=False)
    _skript(repo.parent / "bin" / "hc", f'#!/bin/sh\necho "$@" >> {repo.parent}/hc.log\n')
    env = dict(os.environ, HC_TERMINAL_ID="t1", CLAUDE_PID=str(TOT),
               HERDR_APP_SOCK=str(repo.parent / "nein"))
    r = subprocess.run([sys.executable, str(HOOKS / "workflow.py"), "close-self", "--delay", "0"],
                       cwd=p, env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0 and "ARBEITSKOPIE=wird entfernt" in r.stdout
    ende = time.time() + 30
    while p.exists() and time.time() < ende:
        time.sleep(0.2)
    assert not p.exists()
    assert "kill t1" in (repo.parent / "hc.log").read_text()


def test_keine_shell_wartet_in_der_kopie_auf_das_aufraeumen(repo, monkeypatch):
    """dash (Server) bliebe sonst als Elternprozess im Ordner stehen und hielte ihn."""
    p, pid = kopie(repo), repo.parent / "pid"
    _skript(repo.parent / "bin" / "py", f"#!/bin/sh\necho $$ > {pid}\n")
    monkeypatch.setattr(ak.sys, "executable", str(repo.parent / "bin" / "py"))
    shell = "/bin/dash" if os.path.exists("/bin/dash") else "sh"
    proc = subprocess.Popen([shell, "-c", "true\n" + ak.nach_befehl(str(p))])
    assert proc.wait(timeout=30) == 0
    assert int(pid.read_text()) == proc.pid


@pytest.mark.parametrize("geschlossen", [True, False])
def test_automatisches_schliessen_raeumt_nur_nach_erfolg(repo, monkeypatch, geschlossen):
    import herdr_selbst_schliessen as hss
    p = kopie(repo, alt=False)
    monkeypatch.chdir(p)
    monkeypatch.setenv("CLAUDE_PID", str(TOT))
    monkeypatch.setattr(hss, "schliessen", lambda *a: geschlossen)
    monkeypatch.setattr(sys, "argv", ["x", "schliessen", "t1", "marke", "hc"])
    try:
        hss.main()
    except SystemExit:
        pass
    assert p.exists() is not geschlossen


@pytest.mark.parametrize("args,text", [(["--dry-run"], "ARBEITSKOPIE=bleibt"),
                                       (["--dry-run", "--same"], None)])
def test_close_self_meldet_was_bleibt(repo, capsys, monkeypatch, args, text):
    p = kopie(repo)
    (p / "idee.md").write_text("x")
    monkeypatch.chdir(p)
    monkeypatch.setenv("HC_TERMINAL_ID", "t1")
    monkeypatch.setenv("HERDR_APP_SOCK", str(repo.parent / "nein"))
    assert ss.main(args) == 0
    out = capsys.readouterr().out
    assert (text in out and "idee.md" in out) if text else "ARBEITSKOPIE" not in out


def test_befehl_aufraeumen_zeigt_und_raeumt(repo):
    p, offen = kopie(repo), kopie(repo, "k2", commit=True)
    cmd = [sys.executable, str(HOOKS / "workflow.py"), "aufraeumen"]
    r = subprocess.run([*cmd, "--dry-run"], cwd=repo, capture_output=True, text=True)
    assert r.returncode == 0 and p.exists() and "WUERDE ENTFERNT k1" in r.stdout
    r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True)
    assert not p.exists() and offen.exists()
    assert "ENTFERNT k1" in r.stdout and "BLEIBT k2" in r.stdout
