"""#1573: git commit & Co. im Haupt-Ordner per -C/cd aus einer Arbeitskopie gesperrt."""
import io
import contextlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
import session_singleton_guard as ssg


def _repo(base: Path, name: str) -> Path:
    main = base / name
    (main / ".git").mkdir(parents=True)
    (main / ".claude" / "worktrees" / "wt").mkdir(parents=True)
    (main / ".claude" / "worktrees" / "wt" / ".git").write_text("gitdir: x")
    return main


def _no_worktree_pflicht(repo: Path) -> None:
    """Echte Projekt-Konfigurationsdatei mit `worktree: required: false`."""
    (repo / ".claude").mkdir(parents=True, exist_ok=True)
    (repo / ".claude" / "config.yaml").write_text("worktree:\n  required: false\n")


def _run(cwd: Path, command: str, **extra) -> int:
    payload = {"session_id": "s1", "cwd": str(cwd), "tool_name": "Bash",
               "tool_input": {"command": command}, **extra}
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            ssg._do_guard(payload)
        return 0
    except SystemExit as e:
        return int(e.code or 0)


@pytest.fixture(autouse=True)
def hermetic(tmp_path, monkeypatch):
    monkeypatch.setattr(ssg, "_has_override_token", lambda: False)
    monkeypatch.setattr(ssg, "_locks_dir", lambda: tmp_path / "locks")
    monkeypatch.delenv("CLAUDE_CODE_REMOTE", raising=False)


@pytest.mark.parametrize("sub", ["commit -m x", "checkout main", "switch main",
                                 "reset --hard", "merge foo", "rebase main"])
@pytest.mark.parametrize("fremd", [False, True])
def test_c_und_cd_gesperrt(tmp_path, sub, fremd):
    eigen = _repo(tmp_path, "eigen")
    ziel = _repo(tmp_path, "fremd") if fremd else eigen
    wt = eigen / ".claude" / "worktrees" / "wt"
    assert _run(wt, f"git -C {ziel} {sub}") == 2
    assert _run(wt, f"cd {ziel} && git {sub}") == 2


def test_relatives_c_gesperrt(tmp_path):
    eigen = _repo(tmp_path, "eigen")
    wt = eigen / ".claude" / "worktrees" / "wt"
    assert _run(wt, "git -C ../../.. commit -m x") == 2


@pytest.mark.parametrize("cmd", [
    'git -C {m} commit -m "a && b"',
    'git -C {m} commit -m "a; b"',
    'git -C {m} commit -m "a | b"',
    'cd {m} && git commit -m "x; y"',
])
def test_trenner_in_anfuehrungszeichen_gesperrt(tmp_path, cmd):
    """Adversary F1: Trenner im Commit-Text darf die Sperre nicht umgehen."""
    m = _repo(tmp_path, "eigen")
    wt = m / ".claude" / "worktrees" / "wt"
    assert _run(wt, cmd.format(m=m)) == 2


@pytest.mark.parametrize("cmd", [
    "git -C {m} worktree add .claude/worktrees/n",
    "git -C {m} fetch",
    "git -C {m} status",
    "git -C {m} log -1",
    "cd {m} && git status",
    "git commit -m x",
    "git -C {wt} commit -m x",
    "cd {wt} && git checkout -b foo",
    "echo git commit",
    'echo "a && git -C {m} commit"',
])
def test_freie_faelle(tmp_path, cmd):
    m = _repo(tmp_path, "eigen")
    wt = m / ".claude" / "worktrees" / "wt"
    assert _run(wt, cmd.format(m=m, wt=wt)) == 0


def test_override_token_frei(tmp_path, monkeypatch):
    m = _repo(tmp_path, "eigen")
    wt = m / ".claude" / "worktrees" / "wt"
    monkeypatch.setattr(ssg, "_has_override_token", lambda: True)
    assert _run(wt, f"git -C {m} commit -m x") == 0


@pytest.mark.parametrize("fremd", [False, True])
def test_ziel_repo_nicht_erforderlich_frei(tmp_path, fremd):
    """AC-4: `required: false` in der Konfiguration des ZIEL-Repos gibt frei."""
    eigen = _repo(tmp_path, "eigen")
    ziel = _repo(tmp_path, "fremd") if fremd else eigen
    _no_worktree_pflicht(ziel)
    wt = eigen / ".claude" / "worktrees" / "wt"
    assert ssg._target_requires_worktree(str(ziel)) is False
    assert _run(wt, f"git -C {ziel} commit -m x") == 0
    assert _run(wt, f"cd {ziel} && git checkout main") == 0


def test_nur_arbeitsordner_nicht_erforderlich_gibt_fremdes_ziel_nicht_frei(tmp_path):
    """AC-4: der Schalter des Arbeitsordner-Repos gilt nicht fuer ein fremdes Ziel."""
    eigen = _repo(tmp_path, "eigen")
    fremd = _repo(tmp_path, "fremd")
    _no_worktree_pflicht(eigen)
    wt = eigen / ".claude" / "worktrees" / "wt"
    _no_worktree_pflicht(wt)
    assert ssg._target_requires_worktree(str(fremd)) is True
    assert _run(wt, f"git -C {fremd} commit -m x") == 2


def test_target_requires_worktree_ohne_config_und_kaputt(tmp_path):
    """Fehler oder fehlende Datei -> Pflicht gilt."""
    m = _repo(tmp_path, "eigen")
    assert ssg._target_requires_worktree(str(m)) is True
    (m / ".claude" / "config.yaml").write_text("worktree: [kaputt\n")
    assert ssg._target_requires_worktree(str(m)) is True


def test_repo_ohne_claude_ordner_frei(tmp_path):
    m = _repo(tmp_path, "eigen")
    scratch = tmp_path / "scratch"
    (scratch / ".git").mkdir(parents=True)
    wt = m / ".claude" / "worktrees" / "wt"
    assert _run(wt, f"git -C {scratch} commit -m x") == 0


def test_cloud_sitzung_frei(tmp_path, monkeypatch):
    """AC-5: Cloud-Sitzung endet vor dem Worktree-Zweig."""
    m = _repo(tmp_path, "eigen")
    wt = m / ".claude" / "worktrees" / "wt"
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    assert _run(wt, f"git -C {m} commit -m x") == 0


@pytest.mark.parametrize("im_worktree", [False, True])
def test_leitstand_frei(tmp_path, im_worktree):
    """AC-5: Leitstand-Hauptsitzung endet vor dem Worktree-Zweig."""
    m = _repo(tmp_path, "eigen")
    cwd = m / ".claude" / "worktrees" / "wt" if im_worktree else m
    assert _run(cwd, f"git -C {m} commit -m x", agent_type="leitstand") == 0


def test_sync_main_aus_arbeitskopie_frei(tmp_path):
    """AC-5: `python3 <guard> sync-main` ist kein git-Unterbefehl der Liste."""
    m = _repo(tmp_path, "eigen")
    wt = m / ".claude" / "worktrees" / "wt"
    guard = Path(ssg.__file__).resolve()
    assert _run(wt, f"python3 {guard} sync-main") == 0
