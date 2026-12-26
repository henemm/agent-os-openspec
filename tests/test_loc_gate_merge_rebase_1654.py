"""Regressionstest #1654: LoC-Gate zaehlt im Merge-Zustand hereingeholte
main-Aenderungen als eigenes Delta (`git diff HEAD` enthaelt alles, was der
laufende Merge ins Arbeitsverzeichnis gebracht hat).

Echte Git-Repos, echte Merge-/Rebase-Zustaende, kein Mock.
"""

import subprocess
import sys
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import edit_gate  # noqa: E402

PROD_LIMIT = 250
SCOPE_CFG = {
    "max_loc_delta": PROD_LIMIT,
    "loc_exclude_patterns": [],
    "max_test_loc_delta": 500,
    "test_path_patterns": [r"(^|/)tests?/"],
}


def _git(args, cwd, check=True):
    return subprocess.run(["git", *args], cwd=str(cwd), check=check,
                          capture_output=True, text=True)


def _lines(path: Path, count: int, tag: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        for i in range(count):
            f.write(f"{tag}_{i} = {i}\n")


def _commit(repo, msg):
    _git(["add", "-A"], repo)
    _git(["commit", "-m", msg], repo)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(["init", "-b", "main"], r)
    _git(["config", "user.email", "t@example.invalid"], r)
    _git(["config", "user.name", "T"], r)
    _git(["config", "commit.gpgsign", "false"], r)
    (r / "src").mkdir()
    (r / "src" / "app.py").write_text("BASE = 0\n")
    _commit(r, "init")
    return r


def _check(repo, monkeypatch):
    monkeypatch.chdir(repo)
    orig = edit_gate._root
    edit_gate._root = repo
    try:
        wf = {"name": "t", "current_phase": "phase6_implement"}
        return edit_gate._check_loc_delta({"scope_guard": dict(SCOPE_CFG)}, wf)
    finally:
        edit_gate._root = orig


def _branch_vs_main(repo, branch_lines, main_lines):
    """Zweig `feat` mit eigenen Zeilen, main mit anderen Zeilen in anderer Datei."""
    _git(["checkout", "-b", "feat"], repo)
    _lines(repo / "src" / "mine.py", branch_lines, "MINE")
    _commit(repo, "feat")
    _git(["checkout", "main"], repo)
    _lines(repo / "src" / "theirs.py", main_lines, "THEIRS")
    _commit(repo, "main work")
    _git(["checkout", "feat"], repo)


def test_merge_state_ignores_lines_brought_in_from_main(repo, monkeypatch):
    """AC-1: 600 Zeilen von main duerfen im Merge nicht zaehlen."""
    _branch_vs_main(repo, branch_lines=30, main_lines=600)
    _git(["merge", "--no-commit", "--no-ff", "main"], repo)
    assert (repo / ".git" / "MERGE_HEAD").exists()
    assert _check(repo, monkeypatch) is None


def test_merge_state_still_blocks_own_oversize(repo, monkeypatch):
    """AC-4: grosser eigener Beitrag blockiert weiterhin, gemeldet wird er."""
    _branch_vs_main(repo, branch_lines=300, main_lines=600)
    _git(["merge", "--no-commit", "--no-ff", "main"], repo)
    result = _check(repo, monkeypatch)
    assert result is not None
    assert f"Produktiv 300/{PROD_LIMIT}" in result


def test_rebase_conflict_ignores_lines_brought_in_from_main(repo, monkeypatch):
    """AC-2: Konflikt im Rebase, grosser main-Vorsprung zaehlt nicht."""
    _git(["checkout", "-b", "feat"], repo)
    _lines(repo / "src" / "app.py", 20, "MINE")
    _commit(repo, "feat")
    _git(["checkout", "main"], repo)
    _lines(repo / "src" / "app.py", 600, "THEIRS")
    _commit(repo, "main work")
    _git(["checkout", "feat"], repo)
    res = _git(["rebase", "main"], repo, check=False)
    assert res.returncode != 0
    assert (repo / ".git" / "rebase-merge").exists()
    assert _check(repo, monkeypatch) is None


def test_normal_state_counts_uncommitted_against_head(repo, monkeypatch):
    """AC-3: ohne Merge/Rebase unveraendert gegen HEAD."""
    _lines(repo / "src" / "app.py", 300, "X")
    result = _check(repo, monkeypatch)
    assert result is not None
    assert f"Produktiv 300/{PROD_LIMIT}" in result
