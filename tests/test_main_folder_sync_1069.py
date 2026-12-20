"""#1069 — Hauptordner nach Uebernahme auf main selbst nachziehen, auch aus dem Worktree.

Spec: docs/specs/fix-1069-hauptordner-nachziehen.md (AC-1 bis AC-17, AC-19; AC-18 ist
`tests/test_banner_behind_origin_185.py::test_behind_sauber_wird_nachgezogen_ohne_git_vokabular`).

Wegwerf-Repos mit echtem Git: ein Bare-"origin", der Hauptordner als Klon, ein
zweiter Klon ("pusher"), der stellvertretend fuer GitHub Commits auf main bringt,
und ein echter Worktree per `git worktree add` unter `<haupt>/.claude/worktrees/w1`.
`gh` ist ein Stub auf dem PATH. Hooks laufen als Unterprozess mit echtem
stdin-JSON (Form wie Claude Code: `tool_input.command`, `tool_response.stdout/stderr`,
bei PostToolUseFailure das Feld `error`). Die Git-Umgebung ist isoliert: eigenes
HOME, eigene globale Git-Config, keine System-Config, keine geerbten GIT_*/
OPENSPEC_*/CLAUDE_*-Variablen.

Negativfaelle (stumm/unveraendert) tragen, wo moeglich, im selben Test eine
Positivkontrolle, damit sie nicht schon ohne Umsetzung gruen sind.
"""
from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parent.parent
HOOKS = REPO / "core" / "hooks"
POST_BASH = HOOKS / "post_bash.py"
GUARD = HOOKS / "session_singleton_guard.py"
SHIP = REPO / "scripts" / "ship.py"
sys.path.insert(0, str(HOOKS))

BUDGET_CFG = "context_budget:\n  enabled: true\n  clear_threshold_tokens: 100000\n"
AUTO_SYNC_OFF_CFG = "main_folder:\n  auto_sync: false\n"
FRAMEWORK_OFF_CFG = "framework:\n  enabled: false\n"

# Grund in Alltagssprache je Ausschlussgrund (bewusst grob, Wortlaut ist frei).
REASON_UNCOMMITTED = re.compile(r"(Ä|Ae|ä|ae)nderung|gespeichert", re.I)
REASON_MERGE = re.compile(r"Merge|Rebase|Zusammenf|laufend|unterbrochen", re.I)
REASON_OWN = re.compile(r"eigene|lokal|Historie|abgewichen|voraus", re.I)
REASON_BRANCH = re.compile(r"Zweig|Standard|detached|losgel", re.I)


# --- Umgebung ----------------------------------------------------------------

def _clear_config_caches() -> None:
    try:
        import config_loader
    except Exception:
        return
    for name in ("find_project_root", "load_config", "merged_config_text",
                 "_worktree_secrets_section"):
        fn = getattr(config_loader, name, None)
        if hasattr(fn, "cache_clear"):
            fn.cache_clear()


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Isolierte Git- und Hook-Umgebung (auch fuer In-Prozess-Aufrufe)."""
    home = tmp_path / "home"
    home.mkdir()
    gitcfg = tmp_path / "gitconfig"
    gitcfg.write_text(
        "[user]\n\temail = t@t\n\tname = t\n[init]\n\tdefaultBranch = main\n"
        "[advice]\n\tdetachedHead = false\n[maintenance]\n\tauto = false\n"
        "[gc]\n\tauto = 0\n")
    for key in list(os.environ):
        if key.startswith(("GIT_", "OPENSPEC_", "HERDR_", "CLAUDE_", "STUB_")):
            monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(gitcfg))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "0")
    _clear_config_caches()
    yield
    _clear_config_caches()


def _g(cwd, *args, check=True) -> str:
    res = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                         timeout=60)
    if check and res.returncode != 0:
        raise AssertionError(f"git {args} in {cwd}: {res.stderr}")
    return res.stdout.strip()


def _head(repo, ref="HEAD") -> str:
    return _g(repo, "rev-parse", ref)


def _make_repo(tmp_path: Path, config: "str | None" = None, worktrees=("w1",)):
    """origin (bare) + Hauptordner + pusher + echte Worktrees unter .claude/worktrees/."""
    base = tmp_path.resolve()
    origin = base / "origin.git"
    _g(base, "init", "-q", "--bare", "-b", "main", str(origin))
    main = base / "main"
    _g(base, "clone", "-q", str(origin), str(main))
    (main / "a.txt").write_text("1\n")
    _g(main, "add", "a.txt")
    if config is not None:
        (main / ".claude").mkdir(exist_ok=True)
        (main / ".claude" / "config.yaml").write_text(config)
        _g(main, "add", ".claude/config.yaml")
    _g(main, "commit", "-q", "-m", "init")
    _g(main, "push", "-q", "-u", "origin", "main")
    _g(main, "remote", "set-head", "origin", "main")  # Standardzweig = origin/HEAD
    pusher = base / "pusher"
    _g(base, "clone", "-q", str(origin), str(pusher))
    wts = {}
    for name in worktrees:
        wt = main / ".claude" / "worktrees" / name
        _g(main, "worktree", "add", "-q", "-b", name, str(wt), "origin/main")
        wts[name] = wt
    return SimpleNamespace(origin=origin, main=main, pusher=pusher,
                           wt=wts.get("w1"), wts=wts)


@pytest.fixture
def repo(env, tmp_path):
    return _make_repo(tmp_path)


def _push_new_commit(r, name="b.txt", quiet=False) -> str:
    """Neuer Commit auf origin/main (stellvertretend fuer Push/Merge). Liefert stderr."""
    (r.pusher / name).write_text(f"{name}\n")
    _g(r.pusher, "add", name)
    _g(r.pusher, "commit", "-q", "-m", f"add {name}")
    args = ["git", "push"] + (["-q"] if quiet else []) + ["origin", "main"]
    res = subprocess.run(args, cwd=str(r.pusher), capture_output=True, text=True, timeout=60)
    assert res.returncode == 0, res.stderr
    return res.stderr


def _origin_tip(r) -> str:
    return _g(r.origin, "rev-parse", "main")


def _hook_env(cwd, extra=None, path_prefix=None) -> dict:
    e = dict(os.environ)
    e["CLAUDE_PROJECT_DIR"] = str(cwd)
    if path_prefix:
        e["PATH"] = f"{path_prefix}{os.pathsep}{e.get('PATH', '')}"
    if extra:
        e.update(extra)
    return e


def _post_bash(cwd, payload: dict, extra_env=None, path_prefix=None,
               timeout=60) -> subprocess.CompletedProcess:
    payload = {"session_id": "s1", "cwd": str(cwd), "tool_name": "Bash", **payload}
    return subprocess.run([sys.executable, str(POST_BASH)], input=json.dumps(payload),
                          cwd=str(cwd), env=_hook_env(cwd, extra_env, path_prefix),
                          capture_output=True, text=True, timeout=timeout)


def _push_event(command: str, stderr: str = "", stdout: str = "") -> dict:
    return {"hook_event_name": "PostToolUse", "tool_input": {"command": command},
            "tool_response": {"stdout": stdout, "stderr": stderr, "interrupted": False}}


def _merge_event(failure: bool = False, command="gh pr merge 7 --squash --delete-branch"):
    if failure:
        return {"hook_event_name": "PostToolUseFailure", "tool_input": {"command": command},
                "error": ("Exit code 1\nfailed to run git: fatal: 'main' is already used "
                          "by worktree at '/elsewhere/main'")}
    return {"hook_event_name": "PostToolUse", "tool_input": {"command": command},
            "tool_response": {"stdout": "Squashed and merged pull request #7",
                              "stderr": "", "interrupted": False}}


def _note(res: subprocess.CompletedProcess) -> str:
    """additionalContext der Hook-Ausgabe; leer bei stummer Ausgabe. Genau EIN JSON-Objekt."""
    out = res.stdout.strip()
    if not out:
        return ""
    data = json.loads(out)  # mehrere Zeilen JSON -> "Extra data" -> Fehler
    return (data.get("hookSpecificOutput") or {}).get("additionalContext") or ""


def _sync_main(cwd, timeout=60) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GUARD), "sync-main"], cwd=str(cwd),
                          env=_hook_env(cwd), stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=timeout)


def _assert_pulled(r, msg=""):
    assert _head(r.main) == _origin_tip(r), f"Hauptordner nicht nachgezogen {msg}"


def _push_main_event(r, name="b.txt") -> dict:
    return _push_event("git push origin main", stderr=_push_new_commit(r, name))


# --- gh-Stub und ship.py ------------------------------------------------------

GH_STUB = """#!{python}
import json, os, subprocess, sys
a = sys.argv[1:]
log = os.environ.get("STUB_GH_LOG")
if log:
    with open(log, "a") as f:
        f.write(" ".join(a) + "\\n")
if a[:2] == ["auth", "status"]:
    sys.exit(0)
if a[:2] == ["pr", "list"]:
    print(json.dumps([{{"number": 7, "url": "https://example.invalid/pull/7",
                       "isDraft": False, "baseRefName": "main"}}]))
    sys.exit(0)
if a[:2] == ["pr", "view"]:
    if "body" in a:
        print(json.dumps({{"body": "Closes #1069"}}))
    else:
        print(json.dumps({{"statusCheckRollup": [{{"__typename": "CheckRun", "name": "t",
                          "status": "COMPLETED", "conclusion": "SUCCESS"}}],
                          "mergeStateStatus": "CLEAN", "mergeable": "MERGEABLE",
                          "url": "https://example.invalid/pull/7", "isDraft": False,
                          "headRefName": "w1"}}))
    sys.exit(0)
if a[:2] == ["pr", "merge"]:
    pusher = os.environ["STUB_PUSHER"]
    with open(os.path.join(pusher, "merged.txt"), "a") as f:
        f.write("m\\n")
    for cmd in (["add", "merged.txt"], ["commit", "-q", "-m", "merge pr 7"],
                ["push", "-q", "origin", "main"]):
        subprocess.run(["git", *cmd], cwd=pusher, check=True, capture_output=True)
    off = os.environ.get("STUB_OFFLINE_ORIGIN")
    if off:
        os.rename(off, off + ".offline")
    sys.exit(0)
if a[:2] == ["run", "list"]:
    print("[]")
sys.exit(0)
"""


def _install_gh_stub(tmp_path: Path, monkeypatch, r) -> Path:
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    stub = bindir / "gh"
    stub.write_text(GH_STUB.format(python=sys.executable))
    stub.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.setenv("STUB_PUSHER", str(r.pusher))
    return bindir


def _load_ship(monkeypatch, r, refresh_log: list):
    """scripts/ship.py frisch laden; Workflow-Vermerke still, Issue-Nummer fest."""
    spec = importlib.util.spec_from_file_location(f"ship_1069_{id(refresh_log)}", SHIP)
    ship = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ship)
    monkeypatch.setattr(ship, "ship_status", lambda *a, **k: None)
    monkeypatch.setattr(ship, "stage_dialog", lambda *a, **k: None)
    monkeypatch.setattr(ship, "ensure_direct_trailer", lambda *a, **k: None)
    monkeypatch.setattr(ship, "_issue_number", lambda: 1069)

    def _refresh(*a, **k):
        refresh_log.append({"main_head": _head(r.main),
                            "merged_present": (r.main / "merged.txt").exists()})
        return False

    monkeypatch.setattr(ship, "start_plugin_refresh", _refresh)
    return ship


def _commit_in_worktree(r, name="w.txt"):
    (r.wt / name).write_text("w\n")
    _g(r.wt, "add", name)
    _g(r.wt, "commit", "-q", "-m", f"wt {name}")


def _run_ship(ship, r, monkeypatch, capsys) -> "tuple[int, str]":
    monkeypatch.chdir(r.wt)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(r.wt))
    _clear_config_caches()
    capsys.readouterr()
    rc = ship.main(["--merge", "squash", "--interval", "5", "--timeout", "60"])
    err = capsys.readouterr().err
    _clear_config_caches()
    return rc, err


# --- AC-1 bis AC-4: Ausloeser in post_bash -------------------------------------

def test_git_push_to_default_branch_pulls_main_folder(repo):
    """AC-1: erfolgreicher `git push origin main` (Ziel `-> main` in stderr) zieht nach."""
    stderr = _push_new_commit(repo)
    assert "-> main" in stderr, stderr
    res = _post_bash(repo.wt, _push_event("git push origin main", stderr=stderr))
    assert res.returncode == 0, res.stderr
    _assert_pulled(repo)
    assert (repo.main / "b.txt").exists()
    assert _note(res) == "", res.stdout


@pytest.mark.parametrize("command", ["git push -q origin main", "git push -q origin HEAD:main"])
def test_quiet_push_target_taken_from_refspec(repo, command):
    """AC-2: `-q` ohne Zielausgabe: der Refspec im Befehl belegt das Ziel."""
    stderr = _push_new_commit(repo, quiet=True)
    assert "->" not in stderr
    res = _post_bash(repo.wt, _push_event(command, stderr=stderr))
    assert res.returncode == 0, res.stderr
    _assert_pulled(repo)
    assert _note(res) == ""


def test_gh_pr_merge_pulls_on_success_and_on_failure_event(repo):
    """AC-3: `gh pr merge` als PostToolUse und als PostToolUseFailure (Feld `error`)."""
    _push_new_commit(repo, "b.txt")
    res = _post_bash(repo.wt, _merge_event(failure=False))
    assert res.returncode == 0, res.stderr
    _assert_pulled(repo, "(PostToolUse)")

    _push_new_commit(repo, "c.txt")
    res = _post_bash(repo.wt, _merge_event(failure=True))
    assert res.returncode == 0, res.stderr
    _assert_pulled(repo, "(PostToolUseFailure)")
    assert (repo.main / "c.txt").exists()


def test_gh_pr_merge_without_change_is_silent(repo):
    """AC-4: nichts uebernommen -> unveraendert, kein Hinweis; Positivkontrolle danach."""
    before = _head(repo.main)
    res = _post_bash(repo.wt, _merge_event())
    assert res.returncode == 0, res.stderr
    assert _head(repo.main) == before
    assert _note(res) == "", res.stdout
    assert res.stdout.strip() == ""

    # Positivkontrolle: dieselbe Lage mit echter Uebernahme zieht nach.
    _push_new_commit(repo)
    res = _post_bash(repo.wt, _merge_event())
    assert res.returncode == 0, res.stderr
    _assert_pulled(repo, "(Positivkontrolle)")


# --- AC-5: ship.py -------------------------------------------------------------

def test_ship_pulls_main_folder_after_merge(env, tmp_path, monkeypatch, capsys):
    """AC-5: nach erfolgreichem Merge zieht ship.py nach, vor start_plugin_refresh; Exit 0."""
    r = _make_repo(tmp_path)
    _install_gh_stub(tmp_path, monkeypatch, r)
    _commit_in_worktree(r)
    refresh: list = []
    ship = _load_ship(monkeypatch, r, refresh)
    rc, err = _run_ship(ship, r, monkeypatch, capsys)
    assert rc == 0, err
    assert len(refresh) == 1, "start_plugin_refresh nicht aufgerufen"
    _assert_pulled(r)
    assert (r.main / "merged.txt").exists()
    assert refresh[0]["merged_present"] and refresh[0]["main_head"] == _origin_tip(r), \
        "Nachzug lief nicht vor start_plugin_refresh"


# --- AC-6 bis AC-9: Ausschlussgruende ------------------------------------------

def _assert_blocked(r, res, before, reason_re):
    assert res.returncode == 0, res.stderr
    assert _head(r.main) == before, "Hauptordner wurde veraendert"
    assert not (r.main / "b.txt").exists()
    note = _note(res)
    assert note, f"kein Hinweis an Claude, stdout={res.stdout!r} stderr={res.stderr!r}"
    assert reason_re.search(note), f"Grund fehlt im Hinweis: {note!r}"


def test_blocked_by_uncommitted_changes_notes_reason(repo):
    """AC-6: ungespeicherte Aenderung an versionierter Datei -> unveraendert, Hinweis."""
    (repo.main / "a.txt").write_text("lokal geaendert\n")
    before = _head(repo.main)
    res = _post_bash(repo.wt, _push_main_event(repo))
    _assert_blocked(repo, res, before, REASON_UNCOMMITTED)
    assert (repo.main / "a.txt").read_text() == "lokal geaendert\n"


@pytest.mark.parametrize("marker", ["merge", "rebase_merge", "rebase_apply"])
def test_blocked_by_running_merge_or_rebase(repo, marker):
    """AC-7: laufender Merge oder Rebase (je Marker) -> unveraendert, Hinweis."""
    gitdir = repo.main / ".git"
    if marker == "merge":
        (gitdir / "MERGE_HEAD").write_text(_head(repo.main) + "\n")
    else:
        (gitdir / marker.replace("_", "-")).mkdir()
    before = _head(repo.main)
    res = _post_bash(repo.wt, _push_main_event(repo))
    _assert_blocked(repo, res, before, REASON_MERGE)


def test_blocked_by_own_commits(repo):
    """AC-8: eigene Commits im Hauptordner, die origin nicht kennt -> unveraendert, Hinweis."""
    (repo.main / "lokal.txt").write_text("l\n")
    _g(repo.main, "add", "lokal.txt")
    _g(repo.main, "commit", "-q", "-m", "lokal")
    before = _head(repo.main)
    res = _post_bash(repo.wt, _push_main_event(repo))
    _assert_blocked(repo, res, before, REASON_OWN)


@pytest.mark.parametrize("state", ["other_branch", "detached"])
def test_blocked_when_main_folder_on_other_branch_or_detached(repo, state):
    """AC-9: Hauptordner auf anderem Zweig (mit Upstream origin/main) oder detached."""
    main_ref_before = _head(repo.main, "refs/heads/main")
    if state == "other_branch":
        # Upstream origin/main: ein Kern ohne Standardzweig-Pruefung zoege hier nach.
        _g(repo.main, "switch", "-q", "-c", "feature", "--track", "origin/main")
    else:
        _g(repo.main, "checkout", "-q", "--detach")
    before = _head(repo.main)
    res = _post_bash(repo.wt, _push_main_event(repo))
    _assert_blocked(repo, res, before, REASON_BRANCH)
    assert _head(repo.main, "refs/heads/main") == main_ref_before
    if state == "other_branch":
        assert _g(repo.main, "rev-parse", "--abbrev-ref", "HEAD") == "feature"


# --- AC-10, AC-11: stumm -------------------------------------------------------

def test_push_to_work_branch_is_silent(repo):
    """AC-10: Push auf Arbeitszweig -> kein Nachziehen, kein Hinweis, kein Fetch."""
    _push_new_commit(repo, "pre.txt")  # origin/main ist voraus, der Hauptordner weiss es nicht
    before = _head(repo.main)
    tracking_before = _head(repo.main, "refs/remotes/origin/main")
    _commit_in_worktree(repo)
    push = subprocess.run(["git", "push", "-u", "origin", "w1"], cwd=str(repo.wt),
                          capture_output=True, text=True, timeout=60)
    assert push.returncode == 0 and "-> w1" in push.stderr, push.stderr
    res = _post_bash(repo.wt, _push_event("git push -u origin w1", stderr=push.stderr))
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == ""
    assert _head(repo.main) == before
    assert _head(repo.main, "refs/remotes/origin/main") == tracking_before, "Fetch gelaufen"

    # Positivkontrolle: derselbe Rueckstand, Push auf main -> nachgezogen.
    res = _post_bash(repo.wt, _push_main_event(repo))
    assert res.returncode == 0, res.stderr
    _assert_pulled(repo, "(Positivkontrolle)")


def test_offline_is_silent_for_automatic_and_exit_1_for_sync_main(env, tmp_path,
                                                                   monkeypatch, capsys):
    """AC-11: Fetch scheitert -> post_bash und ship.py stumm/unveraendert, sync-main Exit 1."""
    r = _make_repo(tmp_path)
    # Positivkontrolle online.
    res = _post_bash(r.wt, _push_main_event(r))
    assert res.returncode == 0, res.stderr
    _assert_pulled(r, "(online)")

    # post_bash offline.
    event = _push_main_event(r, "c.txt")
    offline = Path(str(r.origin) + ".offline")
    r.origin.rename(offline)
    before = _head(r.main)
    res = _post_bash(r.wt, event)
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "", res.stdout
    assert _head(r.main) == before
    offline.rename(r.origin)

    # ship.py: Merge gelingt, danach ist origin weg (Stub benennt um).
    _install_gh_stub(tmp_path, monkeypatch, r)
    monkeypatch.setenv("STUB_OFFLINE_ORIGIN", str(r.origin))
    _commit_in_worktree(r)
    refresh: list = []
    ship = _load_ship(monkeypatch, r, refresh)
    rc, err = _run_ship(ship, r, monkeypatch, capsys)
    assert rc == 0, err
    assert err.strip() == "", f"ship.py offline nicht stumm: {err!r}"
    assert _head(r.main) == before
    assert not r.origin.exists()

    # sync-main von Hand: Exit 1 mit Meldung.
    res = _sync_main(r.wt)
    assert res.returncode == 1, res.stdout
    assert res.stdout.strip()
    assert "Das ist ein Worktree" not in res.stdout, res.stdout
    assert _head(r.main) == before


# --- AC-12, AC-13: sync-main ---------------------------------------------------

def test_sync_main_from_worktree_acts_on_main_folder(repo):
    """AC-12: sync-main im Worktree wirkt auf den Hauptordner (nachgezogen/aktuell/voraus: 0)."""
    _push_new_commit(repo)
    res = _sync_main(repo.wt)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "nachgezogen" in res.stdout, res.stdout
    _assert_pulled(repo)
    assert (repo.main / "b.txt").exists()
    assert not (repo.wt / "b.txt").exists(), "Worktree statt Hauptordner nachgezogen"

    res = _sync_main(repo.wt)  # aktuell
    assert res.returncode == 0, res.stdout + res.stderr

    (repo.main / "lokal.txt").write_text("l\n")
    _g(repo.main, "add", "lokal.txt")
    _g(repo.main, "commit", "-q", "-m", "lokal")
    before = _head(repo.main)
    res = _sync_main(repo.wt)  # lokal voraus
    assert res.returncode == 0, res.stdout + res.stderr
    assert _head(repo.main) == before


def test_other_git_commands_on_main_folder_stay_blocked(repo, tmp_path, monkeypatch):
    """AC-13: im Hauptordner bleibt nur der exakte sync-main-Aufruf erlaubt."""
    import contextlib
    import hook_utils
    import session_singleton_guard as ssg

    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(repo.main))
    _clear_config_caches()
    monkeypatch.setattr(ssg, "_has_override_token", lambda: False)
    monkeypatch.setattr(ssg, "_locks_dir", lambda: tmp_path / "locks")
    monkeypatch.setattr(hook_utils, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(ssg, "find_project_root", lambda: tmp_path, raising=False)

    def guard(command):
        payload = {"session_id": "s1", "cwd": str(repo.main), "tool_name": "Bash",
                   "tool_input": {"command": command}}
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                ssg._do_guard(payload)
            return 0
        except SystemExit as e:
            return int(e.code or 0)

    for cmd in ("git pull --ff-only",
                f"git -C {repo.main} merge --ff-only origin/main",
                f"python3 {GUARD} sync-main --foo"):
        assert guard(cmd) == 2, f"nicht gesperrt: {cmd}"
    assert guard(f"python3 {GUARD} sync-main") == 0


# --- AC-14: Schalter -------------------------------------------------------------

def test_auto_sync_switch_off_disables_only_the_automatism(env, tmp_path, monkeypatch, capsys):
    """AC-14: `main_folder.auto_sync: false` -> post_bash und ship.py ziehen nicht nach,
    kein Fetch, kein Unterprozess; sync-main von Hand zieht trotzdem nach; Vorgabe an."""
    r = _make_repo(tmp_path, config=AUTO_SYNC_OFF_CFG)
    before = _head(r.main)
    tracking_before = _head(r.main, "refs/remotes/origin/main")
    res = _post_bash(r.wt, _push_main_event(r))
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == ""
    assert _head(r.main) == before
    assert _head(r.main, "refs/remotes/origin/main") == tracking_before, "Fetch gelaufen"

    # ship.py: kein sync-main-Unterprozess.
    _install_gh_stub(tmp_path, monkeypatch, r)
    _commit_in_worktree(r)
    refresh: list = []
    ship = _load_ship(monkeypatch, r, refresh)
    calls: list = []
    real_run, real_popen = subprocess.run, subprocess.Popen

    def spy_run(args, *a, **k):
        if "sync-main" in " ".join(map(str, args if isinstance(args, (list, tuple)) else [args])):
            calls.append(args)
        return real_run(args, *a, **k)

    class SpyPopen(real_popen):
        def __init__(self, args, *a, **k):
            if "sync-main" in " ".join(map(str, args if isinstance(args, (list, tuple))
                                           else [args])):
                calls.append(args)
            super().__init__(args, *a, **k)

    monkeypatch.setattr(ship.subprocess, "run", spy_run)
    monkeypatch.setattr(ship.subprocess, "Popen", SpyPopen)
    rc, err = _run_ship(ship, r, monkeypatch, capsys)
    monkeypatch.setattr(ship.subprocess, "run", real_run)
    monkeypatch.setattr(ship.subprocess, "Popen", real_popen)
    assert rc == 0, err
    assert calls == [], f"sync-main trotz Schalter aus aufgerufen: {calls}"
    assert _head(r.main) == before

    # sync-main von Hand kennt den Schalter nicht.
    res = _sync_main(r.wt)
    assert res.returncode == 0, res.stdout + res.stderr
    _assert_pulled(r, "(sync-main von Hand)")

    # Ohne Schluessel ist der Automatismus an.
    import config_loader
    assert config_loader.get_default_config()["main_folder"]["auto_sync"] is True
    assert "main_folder" in config_loader.PLUGIN_CONFIG_KEYS


# --- AC-15: gleichzeitig -----------------------------------------------------------

def test_concurrent_sync_ends_consistent(env, tmp_path):
    """AC-15: zwei Worktrees ziehen gleichzeitig nach -> Stand von origin, keine Fehler."""
    r = _make_repo(tmp_path, worktrees=("w1", "w2"))
    for i in range(3):
        stderr = _push_new_commit(r, f"n{i}.txt")
        payload = {"session_id": "s2", "cwd": str(r.wts["w2"]), "tool_name": "Bash",
                   **_push_event("git push origin main", stderr=stderr)}
        a = subprocess.Popen([sys.executable, str(GUARD), "sync-main"], cwd=str(r.wts["w1"]),
                             env=_hook_env(r.wts["w1"]), stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        b = subprocess.Popen([sys.executable, str(POST_BASH)], cwd=str(r.wts["w2"]),
                             env=_hook_env(r.wts["w2"]), stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        b_out, b_err = b.communicate(json.dumps(payload), timeout=60)
        a_out, a_err = a.communicate(timeout=60)
        assert a.returncode == 0, f"Runde {i}: sync-main {a_out}{a_err}"
        assert b.returncode == 0, f"Runde {i}: post_bash {b_err}"
        assert b_out.strip() == "", f"Runde {i}: post_bash meldet {b_out!r}"
        _assert_pulled(r, f"(Runde {i})")


# --- AC-16: Fehler im Nachziehen ----------------------------------------------------

def test_sync_failure_never_breaks_push_or_ship(env, tmp_path, monkeypatch, capsys):
    """AC-16: Ausnahme im Kern oder Timeout -> post_bash Exit 0, ship.py Exit unveraendert."""
    r = _make_repo(tmp_path)

    # (a) Ausnahme im Kern, post_bash in-process.
    import session_banner
    calls = {"n": 0}

    def boom(*a, **k):
        calls["n"] += 1
        raise RuntimeError("kaputt")

    monkeypatch.setattr(session_banner, "sync_folder", boom, raising=False)
    event = {"session_id": "s1", "cwd": str(r.wt), "tool_name": "Bash",
             **_push_main_event(r)}
    monkeypatch.chdir(r.wt)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(r.wt))
    _clear_config_caches()
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(event)))
    spec = importlib.util.spec_from_file_location("post_bash_1069", POST_BASH)
    pb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pb)
    with pytest.raises(SystemExit) as exc:
        pb.main()
    assert int(exc.value.code or 0) == 0
    assert calls["n"] >= 1, "post_bash hat den Kern nicht aufgerufen"
    _clear_config_caches()

    # (b) Timeout: haengender Fetch, post_bash bleibt unter dem Hook-Timeout (30 s).
    real_git = shutil.which("git")
    bindir = tmp_path / "hangbin"
    bindir.mkdir()
    fake = bindir / "git"
    fake.write_text("#!/bin/sh\nfor a in \"$@\"; do\n  if [ \"$a\" = fetch ]; then exec sleep 60; fi\n"
                    f"done\nexec {real_git} \"$@\"\n")
    fake.chmod(0o755)
    event = _push_main_event(r, "c.txt")
    t0 = time.monotonic()
    res = _post_bash(r.wt, event, path_prefix=str(bindir), timeout=45)
    assert res.returncode == 0, res.stderr
    assert time.monotonic() - t0 < 30, "post_bash ueberschreitet den Hook-Timeout"

    # (c) ship.py: sync-main-Unterprozess wirft Timeout bzw. OSError.
    _install_gh_stub(tmp_path, monkeypatch, r)
    for exc_kind in ("timeout", "oserror"):
        _commit_in_worktree(r, f"w_{exc_kind}.txt")
        refresh: list = []
        ship = _load_ship(monkeypatch, r, refresh)
        attempts: list = []
        real_run, real_popen = subprocess.run, subprocess.Popen

        def is_sync(args):
            seq = args if isinstance(args, (list, tuple)) else [args]
            return "sync-main" in " ".join(map(str, seq))

        def failing_run(args, *a, _kind=exc_kind, **k):
            if is_sync(args):
                attempts.append(args)
                if _kind == "timeout":
                    raise subprocess.TimeoutExpired(args, 20)
                raise OSError("kaputt")
            return real_run(args, *a, **k)

        class FailingPopen(real_popen):
            def __init__(self, args, *a, **k):
                if is_sync(args):
                    attempts.append(args)
                    raise OSError("kaputt")
                super().__init__(args, *a, **k)

        monkeypatch.setattr(ship.subprocess, "run", failing_run)
        monkeypatch.setattr(ship.subprocess, "Popen", FailingPopen)
        rc, err = _run_ship(ship, r, monkeypatch, capsys)
        monkeypatch.setattr(ship.subprocess, "run", real_run)
        monkeypatch.setattr(ship.subprocess, "Popen", real_popen)
        assert rc == 0, f"{exc_kind}: {err}"
        assert attempts, f"{exc_kind}: ship.py hat sync-main nicht aufgerufen"
        assert len(refresh) == 1, f"{exc_kind}: start_plugin_refresh fehlt"


# --- AC-17: framework.enabled false --------------------------------------------------

def test_sync_runs_even_when_framework_disabled(env, tmp_path):
    """AC-17: `framework.enabled: false` -> post_bash zieht trotzdem nach."""
    r = _make_repo(tmp_path, config=FRAMEWORK_OFF_CFG)
    res = _post_bash(r.wt, _push_main_event(r))
    assert res.returncode == 0, res.stderr
    _assert_pulled(r)


# --- AC-19: mehrere Hinweise -> ein JSON-Objekt ----------------------------------------

def _transcript(path: Path, tokens: int) -> Path:
    rows = [{"type": "user", "message": {}},
            {"type": "assistant", "message": {"usage": {
                "input_tokens": 40, "cache_creation_input_tokens": 2000,
                "cache_read_input_tokens": tokens - 2040, "output_tokens": 5}}}]
    path.write_text("\n".join(json.dumps(x) for x in rows) + "\n")
    return path


def test_multiple_notes_are_one_json_object(env, tmp_path):
    """AC-19: Kontext-Hinweis und Hauptordner-Hinweis in genau EINEM JSON-Objekt."""
    r = _make_repo(tmp_path, config=BUDGET_CFG)
    extra = {"OPENSPEC_AUTONOMY": "auto"}
    tr = tmp_path / "t.jsonl"
    base = {"session_id": "s1", "transcript_path": str(tr)}

    _transcript(tr, 20_000)  # Grundkontext, kein Hinweis
    first = _post_bash(r.wt, {**base, **_push_event("ls")}, extra_env=extra)
    assert first.returncode == 0, first.stderr
    assert first.stdout.strip() == ""

    (r.main / "a.txt").write_text("lokal geaendert\n")  # blockiert das Nachziehen
    _transcript(tr, 150_000)
    res = _post_bash(r.wt, {**base, **_push_main_event(r)}, extra_env=extra)
    assert res.returncode == 0, res.stderr
    out = res.stdout.strip()
    assert out, f"keine Ausgabe, stderr={res.stderr!r}"
    data = json.loads(out)  # genau ein Objekt, keine zweite Zeile
    ctx = data["hookSpecificOutput"]["additionalContext"]
    assert "KONTEXT-SCHWELLE" in ctx, ctx
    assert re.search(r"Haupt-?ordner|" + re.escape(str(r.main)), ctx, re.I), \
        f"Hauptordner-Hinweis fehlt: {ctx!r}"
    assert REASON_UNCOMMITTED.search(ctx), ctx
    assert _head(r.main) != _origin_tip(r)


# --- Nachpruefung (Adversary F001-F004) -------------------------------------------------

def test_separate_git_dir_clone_is_not_a_worktree(env, tmp_path):
    """F001: Klon mit --separate-git-dir ist kein Worktree; sync-main dort wie heute."""
    r = _make_repo(tmp_path, worktrees=())
    sep = tmp_path.resolve() / "sep"
    _g(tmp_path, "clone", "-q", "--separate-git-dir", str(tmp_path.resolve() / "sep.git"),
       str(r.origin), str(sep))
    before = _head(sep)
    res = _post_bash(sep, _push_main_event(r))
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "", res.stdout
    assert _head(sep) == before, "post_bash hat ausserhalb eines Worktrees nachgezogen"
    res = _sync_main(sep)
    assert res.returncode == 0, res.stdout + res.stderr
    assert _head(sep) == _origin_tip(r)


@pytest.mark.parametrize("command", [
    "git push -q origin main; git status",
    "git push -q origin main&& echo ok",
    "git stash push -m x && git push -q origin main",
    "git -c k=v push -q origin main",
    "git --no-pager push -q origin main",
])
def test_chained_or_optioned_push_is_recognized(repo, command):
    """F002: verkettete Befehle und globale git-Optionen belegen das Ziel ebenfalls."""
    stderr = _push_new_commit(repo, quiet=True)
    res = _post_bash(repo.wt, _push_event(command, stderr=stderr))
    assert res.returncode == 0, res.stderr
    _assert_pulled(repo, f"({command})")


def test_ship_sync_from_subfolder(env, tmp_path, monkeypatch):
    """F003: ship.py aus einem Unterordner des Worktrees zieht den Hauptordner nach."""
    r = _make_repo(tmp_path)
    ship = _load_ship(monkeypatch, r, [])
    sub = r.wt / "sub"
    sub.mkdir()
    _push_new_commit(r)
    monkeypatch.chdir(sub)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(r.wt))
    _clear_config_caches()
    ship.sync_main_folder()
    _clear_config_caches()
    _assert_pulled(r)


def test_detached_old_state_is_not_reported_current(repo):
    """F004: Hauptordner losgeloest auf altem Stand, lokaler main aktuell -> nicht 'aktuell'."""
    _g(repo.main, "checkout", "-q", "--detach")
    before = _head(repo.main)
    _push_new_commit(repo)
    _g(repo.main, "fetch", "-q", "origin")
    _g(repo.main, "branch", "-f", "main", "origin/main")
    res = _sync_main(repo.wt)
    assert res.returncode == 1, res.stdout
    assert "aktuell" not in res.stdout, res.stdout
    assert REASON_BRANCH.search(res.stdout), res.stdout
    assert _head(repo.main) == before


@pytest.mark.parametrize("command", [
    "git status\ngit push -q origin main",
    "git push -q \\\n  origin main",
    "GIT_TRACE=0 git push -q origin main",
    "timeout 30 git push -q origin main",
    "/usr/bin/git push -q origin main",
    "if true; then git push -q origin main; fi",
])
def test_multiline_and_prefixed_push_is_recognized(repo, command):
    """F005: Zeilenumbrueche, Fortsetzungen, Umgebungs-/Programm-Praefixe, Pfad zu git."""
    stderr = _push_new_commit(repo, quiet=True)
    res = _post_bash(repo.wt, _push_event(command, stderr=stderr))
    assert res.returncode == 0, res.stderr
    _assert_pulled(repo, f"({command!r})")


def test_quoted_push_text_in_commit_message_does_not_trigger(repo):
    """F005: "git push origin main" im Commit-Text (Anfuehrungszeichen) ist kein Push."""
    _push_new_commit(repo, quiet=True)
    before = _head(repo.main)
    cmd = 'git commit -m "Notiz\ngit push -q origin main"'
    res = _post_bash(repo.wt, _push_event(cmd))
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == ""
    assert _head(repo.main) == before


# --- #1106: kurzzeitig schmutziger Status beim gleichzeitigen Nachziehen -----------

def _blocker_with_status(monkeypatch, tmp_path, outputs):
    """_blocker mit gestelltem `git status`; liefert (Ergebnis, Anzahl Status-Aufrufe, Schlafzeit)."""
    import session_banner
    calls = {"status": 0}
    slept = []

    def fake_git(args, cwd, timeout):
        if args[:1] == ["status"]:
            i = min(calls["status"], len(outputs) - 1)
            calls["status"] += 1
            return outputs[i]
        if args[:1] == ["rev-parse"]:
            return "nonexistent-marker"
        return ""  # merge-base --is-ancestor: Erfolg

    monkeypatch.setattr(session_banner, "_git", fake_git)
    monkeypatch.setattr("time.sleep", lambda s: slept.append(s))
    res = session_banner._blocker(tmp_path, "origin/main", lambda cap: cap)
    return res, calls["status"], sum(slept)


def test_transient_dirty_status_is_remeasured(env, tmp_path, monkeypatch):
    """AC-1 (#1106): erst `A  x` (Index neu, HEAD alt), dann leer -> kein Hindernis."""
    res, n, _ = _blocker_with_status(monkeypatch, tmp_path, ["A  x.txt", ""])
    assert res is None
    assert n == 2


def test_persistent_dirty_status_still_blocks_within_a_second(env, tmp_path, monkeypatch):
    """AC-2 (#1106): dauerhaft schmutzig -> blockiert, Nachmessung hoechstens ~1 s."""
    import session_banner
    res, n, slept = _blocker_with_status(monkeypatch, tmp_path, [" M a.txt"])
    assert res == session_banner._UNSAVED
    assert n >= 2
    assert slept <= 1.0


def test_clean_status_is_measured_once_without_sleep(env, tmp_path, monkeypatch):
    """AC-3 (#1106): sauber -> eine Messung, kein Schlafen."""
    res, n, slept = _blocker_with_status(monkeypatch, tmp_path, [""])
    assert res is None
    assert n == 1
    assert slept == 0
