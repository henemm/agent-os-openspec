"""Worktree-Sitzungen lesen die Projekt-Config aus dem gemergten Stand (#885).

Aufbau je Test: lokales "origin" (bare), Haupt-Ordner auf altem Stand, der
neuere Stand nur per fetch bekannt, dazu ein echter Worktree. Gelesen wird in
Subprozessen: `load_config()` und `find_project_root()` sind gecacht.
"""

import json
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"


def _clean_env() -> dict:
    return {k: v for k, v in os.environ.items()
            if not k.startswith(("GIT_", "OPENSPEC_"))
            and k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_TOOL_INPUT")}


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True,
                   capture_output=True, text=True, env=_clean_env())


def _identity(repo: Path) -> None:
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "Test")
    _git(repo, "config", "commit.gpgsign", "false")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(text))


OLD = """\
scope_guard:
  max_loc_delta: 50
"""

NEW = """\
scope_guard:
  max_loc_delta: 50
qa_gate:
  test_command: merged-command
"""


class Repos:
    """origin + Haupt-Ordner `main` (alt) + `pusher` (bringt Neues nach origin)."""

    def __init__(self, tmp: Path, old: "str | None" = OLD,
                 cfg: str = "openspec.yaml"):
        self.tmp, self.cfg = tmp, cfg
        self.origin = tmp / "origin.git"
        self.main = tmp / "main"
        self.pusher = tmp / "pusher"
        self.wt = tmp / "worktrees" / "wt"
        _git(tmp, "init", "--bare", "-b", "main", str(self.origin))
        _git(tmp, "clone", str(self.origin), str(self.main))
        _identity(self.main)
        _write(self.main / "README.md", "x\n")
        if old is not None:
            _write(self.main / cfg, old)
        _git(self.main, "add", "-A")
        _git(self.main, "commit", "-m", "old")
        _git(self.main, "push", "origin", "HEAD:main")
        _git(self.main, "remote", "set-head", "origin", "main")

    def publish(self, text: "str | None", path: "str | None" = None) -> None:
        """Neuen Stand nach origin bringen; `main` holt ihn, merged ihn aber nicht."""
        if not self.pusher.exists():
            _git(self.tmp, "clone", str(self.origin), str(self.pusher))
            _identity(self.pusher)
        target = self.pusher / (path or self.cfg)
        if text is None:
            target.unlink()
        else:
            _write(target, text)
        _git(self.pusher, "add", "-A")
        _git(self.pusher, "commit", "-m", "new")
        _git(self.pusher, "push", "origin", "HEAD:main")
        _git(self.main, "fetch", "origin")

    def worktree(self) -> Path:
        _git(self.main, "worktree", "add", str(self.wt), "-b", "wt", "origin/main")
        return self.wt


def _probe(cwd: Path, code: str, env: "dict | None" = None):
    """`code` als Subprozess ausfuehren; er setzt `out`, das als JSON zurueckkommt."""
    script = (f"import json, sys\nsys.path.insert(0, {str(HOOKS_DIR)!r})\n"
              f"{textwrap.dedent(code)}\nprint(json.dumps(out))\n")
    full = _clean_env()
    full.update(env or {})
    proc = subprocess.run([sys.executable, "-c", script], cwd=str(cwd), env=full,
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def _load(cwd: Path, env: "dict | None" = None) -> dict:
    return _probe(cwd, "import config_loader\nout = config_loader.load_config()", env)


def _command(cfg: dict):
    return (cfg.get("qa_gate") or {}).get("test_command")


def _fake_git(tmp: Path, body: str) -> "tuple[dict, Path]":
    """`git` im PATH ersetzen; jeder Aufruf wird in `log` vermerkt."""
    bin_dir, log = tmp / "fakebin", tmp / "git.log"
    bin_dir.mkdir()
    script = bin_dir / "git"
    script.write_text(f"#!/bin/sh\necho \"$@\" >> '{log}'\n{body}\n")
    script.chmod(0o755)
    return {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}, log


@pytest.fixture
def stale(tmp_path):
    repos = Repos(tmp_path)
    repos.publish(NEW)
    repos.worktree()
    return repos


def test_stale_main_folder_uses_merged_value(stale):
    assert _command(_load(stale.wt)) == "merged-command"


def test_config_missing_in_main_folder_origin_wins(tmp_path):
    repos = Repos(tmp_path, old=None)
    repos.publish(NEW)
    assert _command(_load(repos.worktree())) == "merged-command"


def test_branch_only_change_has_no_effect(stale):
    _write(stale.wt / "openspec.yaml", NEW.replace("50", "99999"))
    _git(stale.wt, "commit", "-am", "loosen")
    cfg = _load(stale.wt)
    assert cfg["scope_guard"]["max_loc_delta"] == 50
    assert _command(cfg) == "merged-command"


# --- Ohne origin/HEAD: origin/main, ersatzweise origin/master ----------------
# HEAD und Verweise erst nach dem letzten fetch aendern (git >= 2.48 legt an).

HEAD_REF = "refs/remotes/origin/HEAD"
MAIN_REF = "refs/remotes/origin/main"
MASTER_REF = "refs/remotes/origin/master"


def _drop_head(repos: Repos) -> None:
    _git(repos.main, "remote", "set-head", "origin", "--delete")


def _move_ref(repos: Repos, new: str) -> None:
    """Stand von origin/main unter dem Namen `new` fuehren, origin/main entfernen."""
    tmp = "refs/tmp/moved"
    _git(repos.main, "update-ref", tmp, MAIN_REF)
    _git(repos.main, "update-ref", "-d", MAIN_REF)
    _git(repos.main, "update-ref", new, tmp)


def _assert_main_folder(cfg: dict) -> None:
    assert _command(cfg) is None
    assert cfg["scope_guard"]["max_loc_delta"] == 50


def test_without_origin_head_uses_origin_main(stale):
    _drop_head(stale)
    assert _command(_load(stale.wt)) == "merged-command"


def test_without_origin_head_uses_origin_master(stale):
    _drop_head(stale)
    _move_ref(stale, MASTER_REF)
    assert _command(_load(stale.wt)) == "merged-command"


def test_without_origin_head_main_wins_over_master(tmp_path):
    repos = Repos(tmp_path)
    repos.publish(NEW.replace("merged-command", "master-command"))
    _git(repos.main, "update-ref", MASTER_REF, MAIN_REF)
    repos.publish(NEW)
    repos.worktree()
    _drop_head(repos)
    assert _command(_load(repos.wt)) == "merged-command"


def test_fallback_without_any_known_ref(stale):
    _drop_head(stale)
    _git(stale.main, "update-ref", "-d", MAIN_REF)
    _assert_main_folder(_load(stale.wt))


def test_prefix_match_is_not_origin_main(stale):
    _drop_head(stale)
    _move_ref(stale, MAIN_REF + "/x")
    _assert_main_folder(_load(stale.wt))


def test_origin_head_target_wins_over_main(stale):
    develop = "refs/remotes/origin/develop"
    _git(stale.main, "update-ref", develop, MAIN_REF)
    stale.publish(NEW.replace("merged-command", "main-command"))
    _git(stale.main, "symbolic-ref", HEAD_REF, develop)
    assert _command(_load(stale.wt)) == "merged-command"


def test_dangling_origin_head_uses_origin_main(stale):
    _git(stale.main, "symbolic-ref", HEAD_REF, "refs/remotes/origin/gone")
    assert _command(_load(stale.wt)) == "merged-command"


def test_non_symbolic_origin_head_falls_back(stale):
    _drop_head(stale)
    _git(stale.main, "update-ref", "--no-deref", HEAD_REF, MAIN_REF)
    _assert_main_folder(_load(stale.wt))


def test_other_default_branch_without_head_uses_main(stale):
    """Bekannte Grenze: alter origin/main gilt, der Hauptzweig heisst anders."""
    _git(stale.pusher, "checkout", "-b", "trunk")
    _write(stale.pusher / "openspec.yaml", NEW.replace("merged-command", "trunk-command"))
    _git(stale.pusher, "commit", "-am", "trunk")
    _git(stale.pusher, "push", "origin", "trunk")
    _git(stale.main, "fetch", "origin")
    _drop_head(stale)
    assert _command(_load(stale.wt)) == "merged-command"


@pytest.mark.parametrize("body", ["exit 128", "exec sleep 20"],
                         ids=["error", "timeout"])
def test_fallback_on_git_error_or_timeout(stale, tmp_path, body):
    env, log = _fake_git(tmp_path, body)
    cfg = _load(stale.wt, env)
    assert _command(cfg) is None
    assert cfg["scope_guard"]["max_loc_delta"] == 50
    assert log.exists(), "git wurde gar nicht versucht"


def test_fallback_when_origin_has_no_config(tmp_path):
    repos = Repos(tmp_path)
    repos.publish(None)
    assert _load(repos.worktree())["scope_guard"]["max_loc_delta"] == 50


@pytest.mark.parametrize("state", ["uncommitted", "untracked", "committed_not_merged"])
def test_fallback_on_own_change_in_main_folder(stale, state):
    own = OLD.replace("50", "77")
    if state == "untracked":
        _write(stale.main / ".claude" / "openspec.yaml", own)
        expected = 50  # Root-Datei des Haupt-Ordners gewinnt wie bisher
    else:
        _write(stale.main / "openspec.yaml", own)
        expected = 77
        if state == "committed_not_merged":
            _git(stale.main, "commit", "-am", "own")
    cfg = _load(stale.wt)
    assert cfg["scope_guard"]["max_loc_delta"] == expected
    assert _command(cfg) is None


def test_main_folder_session_unchanged_no_git_call(stale, tmp_path):
    env, log = _fake_git(tmp_path, f"exec '{shutil.which('git')}' \"$@\"")
    cfg = _load(stale.main, env)
    assert _command(cfg) is None
    assert cfg["scope_guard"]["max_loc_delta"] == 50
    assert not log.exists(), log.read_text()


def test_local_overrides_stay_in_main_folder_and_win(stale):
    _write(stale.main / ".claude" / "settings.local.json",
           json.dumps({"scope_guard": {"max_loc_delta": 123}}))
    cfg = _load(stale.wt)
    assert cfg["scope_guard"]["max_loc_delta"] == 123
    assert _command(cfg) == "merged-command"


def test_trusted_config_and_evidence_gate_share_source(tmp_path):
    repos = Repos(tmp_path)
    repos.publish(NEW + "autonomy:\n  mode: auto\n")
    repos.worktree()
    code = """\
        import config_loader, workflow, evidence_gate
        out = {"trusted": workflow.trusted_config(),
               "loaded": config_loader.load_config().get("autonomy"),
               "broken": evidence_gate._raw_config_mentions_gate()}
    """
    first = _probe(repos.wt, code)
    assert first["trusted"]["autonomy"] == {"mode": "auto"}
    assert first["loaded"] == {"mode": "auto"}
    assert first["broken"] is False

    repos.publish("evidence_checks:\n  commit: [unclosed\n")
    assert _probe(repos.wt, code)["broken"] is True


AUTONOMOUS = OLD + "deploy:\n  autonomous: true\n"


@pytest.mark.parametrize("case, expected", [
    ("merged_true", True),
    ("main_changed", False),
    ("no_origin_head", True),
    ("committed_not_merged", False),
    ("no_origin_head_main_changed", False),
    ("no_origin_head_committed_not_merged", False),
])
def test_deploy_autonomous_behaviour_unchanged(tmp_path, case, expected):
    repos = Repos(tmp_path)
    repos.publish(AUTONOMOUS)
    repos.worktree()
    if case.endswith(("main_changed", "committed_not_merged")):
        _write(repos.main / "openspec.yaml", OLD.replace("50", "77"))
        if case.endswith("committed_not_merged"):
            _git(repos.main, "commit", "-am", "own")
    if case.startswith("no_origin_head"):
        _drop_head(repos)
    assert _probe(repos.wt, "import workflow\nout = workflow.deploy_autonomous()") is expected


def test_config_source_note_names_actual_source(stale):
    code = "import config_loader\nout = config_loader.config_source_note()"
    assert "origin/HEAD" in _probe(stale.wt, code)
    _drop_head(stale)
    assert "gemergter Stand (origin/main)" in _probe(stale.wt, code)
    _git(stale.main, "update-ref", "-d", MAIN_REF)
    note = _probe(stale.wt, code)
    assert str((stale.main / "openspec.yaml").resolve()) in note
    assert "gemergt" not in note.split("|")[0]


def test_project_in_subfolder_of_repo(tmp_path):
    repos = Repos(tmp_path, cfg="sub/openspec.yaml")
    repos.publish(NEW)
    repos.worktree()
    env = {"CLAUDE_PROJECT_DIR": str(repos.main / "sub")}
    assert _command(_load(repos.wt, env)) == "merged-command"


def test_app_config_without_plugin_keys_is_skipped(tmp_path):
    repos = Repos(tmp_path, old=None)
    repos.publish("app_setting: 1\n", path="config.yaml")
    repos.publish(NEW, path=".claude/openspec.yaml")
    cfg = _load(repos.worktree())
    assert "app_setting" not in cfg
    assert _command(cfg) == "merged-command"


def test_secrets_guard_floor_remains(tmp_path):
    repos = Repos(tmp_path)
    repos.publish(OLD + "secrets_guard:\n  sensitive_patterns: ['merged_extra']\n")
    repos.worktree()
    code = """\
        import config_loader, hook_utils
        out = {"got": config_loader.secrets_guard_patterns()[0],
               "base": list(hook_utils.SECRETS_SENSITIVE_PATTERNS)}
    """
    merged = _probe(repos.wt, code)
    assert "merged_extra" in merged["got"]

    _write(repos.wt / "openspec.yaml",
           OLD + "secrets_guard:\n  sensitive_patterns: ['branch_extra']\n")
    branch = _probe(repos.wt, code)
    assert "branch_extra" in branch["got"]
    assert set(branch["base"]) <= set(branch["got"])


def test_inherited_git_env_does_not_redirect(stale, tmp_path):
    other = tmp_path / "other"
    other.mkdir()
    foreign = Repos(other)
    foreign.publish(NEW.replace("merged-command", "foreign-command"))
    env = {"GIT_DIR": str(foreign.main / ".git"), "GIT_WORK_TREE": str(foreign.main)}
    assert _command(_load(stale.wt, env)) == "merged-command"


# --- Pruefrunde 1 (adversary-dialog F001-F007) -------------------------------

def test_symlinked_config_falls_back_to_main_folder(tmp_path):
    """F001: eingecheckter Symlink als Config liefert nicht nur den Zieltext."""
    repos = Repos(tmp_path, old=None)
    _write(repos.main / "config" / "shared.yaml", OLD.replace("50", "70"))
    (repos.main / "openspec.yaml").symlink_to("config/shared.yaml")
    _git(repos.main, "add", "-A")
    _git(repos.main, "commit", "-m", "symlink")
    _git(repos.main, "push", "origin", "HEAD:main")
    repos.publish(NEW, path="config/shared.yaml")
    repos.worktree()
    code = """\
        import config_loader, workflow
        out = {"loaded": config_loader.load_config()["scope_guard"]["max_loc_delta"],
               "trusted": workflow.trusted_config()}
    """
    got = _probe(repos.wt, code)
    assert got["loaded"] == 70
    assert got["trusted"] == {"scope_guard": {"max_loc_delta": 70}}


def test_main_folder_index_is_not_written(stale):
    """F002: nur lesende git-Aufrufe, .git/index des Haupt-Ordners bleibt unberuehrt."""
    index = stale.main / ".git" / "index"
    os.utime(stale.main / "openspec.yaml", (1_000_000_000, 1_000_000_000))
    before = index.read_bytes()
    assert _command(_load(stale.wt)) == "merged-command"
    assert index.read_bytes() == before


def test_ignored_own_config_in_main_folder_falls_back(tmp_path):
    """F003: eine ignorierte eigene Config im Haupt-Ordner zaehlt als eigene Aenderung."""
    repos = Repos(tmp_path, old=None)
    repos.publish(OLD)
    (repos.main / ".git" / "info").mkdir(exist_ok=True)
    (repos.main / ".git" / "info" / "exclude").write_text("openspec.yaml\n")
    _write(repos.main / "openspec.yaml", OLD.replace("50", "33"))
    assert _load(repos.worktree())["scope_guard"]["max_loc_delta"] == 33


def test_total_git_time_budget(stale, tmp_path):
    """F004: Zeitgrenze gilt fuer alle git-Aufrufe zusammen, nicht je Aufruf."""
    import time
    env, _log = _fake_git(tmp_path, f"sleep 1.5\nexec '{shutil.which('git')}' \"$@\"")
    start = time.monotonic()
    cfg = _load(stale.wt, env)
    assert time.monotonic() - start < 5
    assert cfg["scope_guard"]["max_loc_delta"] == 50


def test_few_git_calls(stale, tmp_path):
    """F004: Kandidaten per ls-tree, hoechstens 5 git-Aufrufe."""
    env, log = _fake_git(tmp_path, f"exec '{shutil.which('git')}' \"$@\"")
    stale.publish(NEW, path=".claude/.openspec.yaml")
    (stale.pusher / "openspec.yaml").unlink()
    _git(stale.pusher, "commit", "-am", "only-hidden")
    _git(stale.pusher, "push", "origin", "HEAD:main")
    _git(stale.main, "fetch", "origin")
    assert _command(_load(stale.wt, env)) == "merged-command"
    assert len(log.read_text().splitlines()) <= 5


def test_few_git_calls_without_origin_head(stale, tmp_path):
    env, log = _fake_git(tmp_path, f"exec '{shutil.which('git')}' \"$@\"")
    _drop_head(stale)
    assert _command(_load(stale.wt, env)) == "merged-command"
    assert len(log.read_text().splitlines()) <= 5


def test_origin_head_must_point_to_origin(stale):
    """F005: origin/HEAD auf einen lokalen Zweig fuehrt zum Rueckfall."""
    _write(stale.wt / "openspec.yaml", NEW.replace("50", "99999"))
    _git(stale.wt, "commit", "-am", "loosen")
    _git(stale.main, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/heads/wt")
    _assert_main_folder(_load(stale.wt))


def test_app_config_in_main_folder_does_not_block(stale):
    """F006: untracked App-config.yaml ohne Plugin-Schluessel loest keinen Rueckfall aus."""
    _write(stale.main / "config.yaml", "app_setting: 1\n")
    assert _command(_load(stale.wt)) == "merged-command"


def test_deploy_autonomous_from_origin_without_main_config(tmp_path):
    """F007 (gewollt, AC-2): Haupt-Ordner ohne Config, origin mit autonomous: true."""
    repos = Repos(tmp_path, old=None)
    repos.publish(AUTONOMOUS)
    repos.worktree()
    assert _probe(repos.wt, "import workflow\nout = workflow.deploy_autonomous()") is True
