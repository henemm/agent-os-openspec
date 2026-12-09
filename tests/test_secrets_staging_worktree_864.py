"""Issue #864: Staging-Schalter des Secrets-Schutzes wirkt im Worktree.

In einer Worktree-Sitzung suchten beide Gates (`secrets_guard.py`,
`bash_gate.py`) den Marker `.claude/staging` nur im Haupt-Ordner, den die
Sitzung nicht beschreiben darf. Danach wirkt `touch .claude/staging` im
Arbeitsordner der Sitzung (auch im Worktree) in beiden Gates; die
Sperrmeldungen nennen nur Wege, die wirklich wirken.

Echte Repos, echter `git worktree add`, Hooks als Subprozess mit
JSON-Payload auf stdin.
"""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
GATES = ("secrets_guard.py", "bash_gate.py")
ENV_DROP = ("CLAUDE_PROJECT_DIR", "CLAUDE_TOOL_INPUT", "CLAUDE_TOOL_NAME",
            "OPENSPEC_FRAMEWORK", "OPENSPEC_ENV", "OPENSPEC_ACTIVE_WORKFLOW")
CFG = "framework:\n  enabled: true\n"
SECRET_FILE = ".env"


def _git(args, cwd):
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    main = tmp_path / "main"
    main.mkdir()
    _git(["init", "-q", "-b", "main"], main)
    _git(["config", "user.email", "t@example.invalid"], main)
    _git(["config", "user.name", "T"], main)
    _git(["config", "commit.gpgsign", "false"], main)
    (main / "openspec.yaml").write_text(CFG)
    (main / "README.md").write_text("hallo\n")
    _git(["add", "-A"], main)
    _git(["commit", "-qm", "init"], main)
    wt = tmp_path / "wt"
    _git(["worktree", "add", "-q", "-b", "feat", str(wt)], main)
    for d in (main, wt):
        (d / SECRET_FILE).write_text("X=1\n")
        (d / "credentials.json").write_text("{}\n")
        (d / "id_rsa.pem").write_text("k\n")
    return main, wt


def _mark(root: Path) -> None:
    (root / ".claude").mkdir(exist_ok=True)
    (root / ".claude" / "staging").touch()


def _env(extra=None):
    env = {k: v for k, v in os.environ.items() if k not in ENV_DROP}
    if extra:
        env.update(extra)
    return env


def _run(hook, cwd, payload, extra_env=None):
    return subprocess.run([sys.executable, str(HOOKS_DIR / hook)], input=json.dumps(payload),
                          capture_output=True, text=True, env=_env(extra_env),
                          cwd=str(cwd), timeout=30)


def _bash(hook, cwd, command, extra_env=None, payload_cwd=None):
    payload = {"tool_name": "Bash", "tool_input": {"command": command}}
    if payload_cwd is not None:
        payload["cwd"] = str(payload_cwd)
    return _run(hook, cwd, payload, extra_env)


def _read(cwd, path, payload_cwd=None):
    payload = {"tool_name": "Read", "tool_input": {"file_path": str(path)}}
    if payload_cwd is not None:
        payload["cwd"] = str(payload_cwd)
    return _run("secrets_guard.py", cwd, payload)


CAT_ENV = "cat " + SECRET_FILE


def test_1_secrets_guard_bash_marker_in_worktree(repo):
    """GIVEN Worktree mit .claude/staging, Haupt-Ordner ohne Marker
    WHEN secrets_guard prueft `cat .env` mit CWD im Worktree
    THEN Exit 0."""
    main, wt = repo
    _mark(wt)
    r = _bash("secrets_guard.py", wt, CAT_ENV)
    assert r.returncode == 0, r.stderr[-400:]


def test_2_bash_gate_marker_in_worktree(repo):
    """GIVEN Worktree mit .claude/staging, Haupt-Ordner ohne Marker
    WHEN bash_gate prueft `cat .env` mit CWD im Worktree
    THEN Exit 0."""
    main, wt = repo
    _mark(wt)
    r = _bash("bash_gate.py", wt, CAT_ENV)
    assert r.returncode == 0, r.stderr[-400:]


def test_3_secrets_guard_read_marker_in_worktree(repo):
    """GIVEN Worktree mit Marker
    WHEN secrets_guard prueft Read auf <wt>/.env
    THEN Exit 0."""
    main, wt = repo
    _mark(wt)
    r = _read(wt, wt / SECRET_FILE)
    assert r.returncode == 0, r.stderr[-400:]


@pytest.mark.parametrize("hook", GATES)
def test_4_marker_in_foreign_worktree_does_not_open(repo, tmp_path, hook):
    """GIVEN Worktree ohne Marker, Marker nur in einem anderen Worktree
    WHEN beide Gates pruefen `cat .env`
    THEN Exit 2."""
    main, wt = repo
    other = tmp_path / "other"
    _git(["worktree", "add", "-q", "-b", "other", str(other)], main)
    _mark(other)
    r = _bash(hook, wt, CAT_ENV)
    assert r.returncode == 2, (hook, r.stderr[-400:])


@pytest.mark.parametrize("hook", GATES)
@pytest.mark.parametrize("cmd", ["cat id_rsa.pem", "cat credentials.json"])
def test_5_always_blocked_stays_blocked_with_marker(repo, hook, cmd):
    """GIVEN Worktree mit Marker
    WHEN beide Gates pruefen `cat id_rsa.pem` bzw. `cat credentials.json`
    THEN Exit 2 (always_blocked)."""
    main, wt = repo
    _mark(wt)
    r = _bash(hook, wt, cmd)
    assert r.returncode == 2, (hook, cmd, r.stderr[-400:])


@pytest.mark.parametrize("hook", GATES)
def test_6_marker_in_main_session_in_main(repo, hook):
    """GIVEN Marker im Haupt-Ordner, Sitzung im Haupt-Ordner
    WHEN beide Gates pruefen `cat .env`
    THEN Exit 0 (Bestand)."""
    main, wt = repo
    _mark(main)
    r = _bash(hook, main, CAT_ENV)
    assert r.returncode == 0, (hook, r.stderr[-400:])


def test_7_bash_gate_honours_openspec_env(repo):
    """GIVEN OPENSPEC_ENV=staging in der Hook-Umgebung, kein Marker
    WHEN bash_gate prueft `cat .env`
    THEN Exit 0."""
    main, wt = repo
    r = _bash("bash_gate.py", main, CAT_ENV, extra_env={"OPENSPEC_ENV": "staging"})
    assert r.returncode == 0, r.stderr[-400:]


@pytest.mark.parametrize("hook", GATES)
def test_8_block_message_names_only_working_ways(repo, hook):
    """GIVEN kein Staging
    WHEN beide Gates blocken (Bash `cat .env`, bei secrets_guard auch Read)
    THEN Meldung enthaelt `touch .claude/staging` und `Arbeitsordner der Sitzung`,
    aber nicht `export OPENSPEC_ENV`."""
    main, wt = repo
    results = [_bash(hook, wt, CAT_ENV)]
    if hook == "secrets_guard.py":
        results.append(_read(wt, wt / SECRET_FILE))
    for r in results:
        assert r.returncode == 2, (hook, r.stderr[-400:])
        msg = r.stdout + r.stderr
        assert "touch .claude/staging" in msg, (hook, msg[-400:])
        assert "Arbeitsordner der Sitzung" in msg, (hook, msg[-400:])
        assert "export OPENSPEC_ENV" not in msg, (hook, msg[-400:])


def test_9_project_dir_is_worktree_cwd_in_subfolder(repo):
    """GIVEN CLAUDE_PROJECT_DIR = Worktree mit Marker, CWD = Unterordner des Worktrees
    WHEN secrets_guard prueft `cat .env`
    THEN Exit 0."""
    main, wt = repo
    _mark(wt)
    sub = wt / "sub" / "deeper"
    sub.mkdir(parents=True)
    r = _bash("secrets_guard.py", sub, "cat ../../" + SECRET_FILE,
              extra_env={"CLAUDE_PROJECT_DIR": str(wt)})
    assert r.returncode == 0, r.stderr[-400:]


@pytest.mark.parametrize("hook", GATES)
def test_10_payload_cwd_points_to_worktree(repo, tmp_path, hook):
    """GIVEN Prozess-CWD ausserhalb des Worktrees, Payload-Feld `cwd` = Worktree mit Marker
    WHEN beide Gates pruefen `cat .env`
    THEN Exit 0.

    Kontrolle: ohne Marker blockt dasselbe Kommando mit Exit 2 und einer
    Secrets-Meldung, und ein harmloses Kommando geht durch — ein Exit 2 kommt
    also vom Secrets-Check, nicht von anderen Gates."""
    main, wt = repo
    outside = tmp_path / "outside"
    outside.mkdir()
    harmless = _bash(hook, outside, "cat README.md", payload_cwd=wt)
    assert harmless.returncode == 0, (hook, harmless.stderr[-400:])
    blocked = _bash(hook, outside, CAT_ENV, payload_cwd=wt)
    assert blocked.returncode == 2, (hook, blocked.stderr[-400:])
    msg = (blocked.stdout + blocked.stderr).lower()
    assert "secrets guard" in msg or "secrets_guard" in msg, (hook, msg[-400:])

    _mark(wt)
    r = _bash(hook, outside, CAT_ENV, payload_cwd=wt)
    assert r.returncode == 0, (hook, r.stderr[-400:])


def test_11_setup_gitignore_contains_staging_marker(tmp_path):
    """GIVEN ensure_gitignore_entries auf ein leeres Projekt
    WHEN ausgefuehrt
    THEN enthaelt .gitignore die Zeile `.claude/staging`."""
    spec = importlib.util.spec_from_file_location("setup_864", REPO_ROOT / "setup.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.ensure_gitignore_entries(tmp_path)
    lines = [ln.strip() for ln in (tmp_path / ".gitignore").read_text().splitlines()]
    assert ".claude/staging" in lines
