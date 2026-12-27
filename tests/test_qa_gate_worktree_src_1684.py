"""Issue #1684: qa_gate --run setzt im Worktree mit src/-Layout PYTHONPATH=<worktree>/src."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))
import qa_gate  # noqa: E402


def test_worktree_mit_src_setzt_pythonpath(tmp_path, monkeypatch):
    (tmp_path / "src").mkdir()
    monkeypatch.setattr(qa_gate, "find_worktree_root", lambda: tmp_path)
    env = qa_gate._mit_worktree_src({"PYTHONPATH": "/alt"})
    assert env["PYTHONPATH"].split(":")[0] == str(tmp_path / "src")
    assert "/alt" in env["PYTHONPATH"]


def test_ohne_src_oder_ohne_worktree_unveraendert(tmp_path, monkeypatch):
    monkeypatch.setattr(qa_gate, "find_worktree_root", lambda: tmp_path)
    assert "PYTHONPATH" not in qa_gate._mit_worktree_src({})
    (tmp_path / "src").mkdir()
    monkeypatch.setattr(qa_gate, "find_worktree_root", lambda: None)
    assert "PYTHONPATH" not in qa_gate._mit_worktree_src({})
