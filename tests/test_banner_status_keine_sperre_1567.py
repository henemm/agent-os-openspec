"""Issue #1567: _status() legt per `git status` keine index.lock an (--no-optional-locks)."""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))

import session_banner  # noqa: E402


def test_status_ruft_git_mit_no_optional_locks(monkeypatch, tmp_path):
    calls = []

    def fake_git(args, cwd, timeout):
        calls.append(list(args))
        return ""

    monkeypatch.setattr(session_banner, "_git", fake_git)
    session_banner._status(tmp_path, lambda n: n)
    assert calls, "git status wurde nicht aufgerufen"
    for args in calls:
        assert args[0] == "--no-optional-locks", args
        assert "status" in args
