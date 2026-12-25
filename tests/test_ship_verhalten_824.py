"""Verhalten von `scripts/ship.py` statt Prosa in 60-validate (Issue #824, Folge aus #817).

Ersetzt die Wortlaut-Pruefungen aus #528/#530 (Default-Branch-Fallback, Exit 2 ohne
`--branch`, Suffix bei belegtem Namen, nie `reset`/`--force`) durch Verhaltenstests:
`ship._git` und `ship._gh` sind per monkeypatch ersetzt, jeder Aufruf wird protokolliert.
Kein echtes git/gh, kein Netz. Die Workflow-Anbindung (`_workflow_py`,
`_active_dialog`, `_shipping_workflow`) ist abgeschaltet, damit der Lauf nicht vom
Workflow-Stand des Rechners abhaengt.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SHIP_PY = Path(__file__).resolve().parent.parent / "scripts" / "ship.py"


def _load_ship():
    spec = importlib.util.spec_from_file_location("ship_verhalten_824", SHIP_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship = _load_ship()


class Fake:
    """Fake fuer git/gh: Regeln nach Argument-Praefix, Aufrufprotokoll."""

    def __init__(self):
        self.git_calls: list[tuple[str, ...]] = []
        self.gh_calls: list[tuple[str, ...]] = []
        self.git_rules: list[tuple[tuple[str, ...], object]] = []
        self.gh_rules: list[tuple[tuple[str, ...], object]] = []

    def git(self, prefix: tuple, rc: int = 0, out: str = "") -> None:
        self.git_rules.insert(0, (prefix, (rc, out)))

    def gh(self, prefix: tuple, rc: int = 0, out=None) -> None:
        self.gh_rules.insert(0, (prefix, (rc, out)))

    @staticmethod
    def _answer(rules, args, tool):
        for prefix, (rc, out) in rules:
            if tuple(args[:len(prefix)]) == prefix:
                text = out() if callable(out) else (out or "")
                return subprocess.CompletedProcess([tool, *args], rc, text, "")
        return subprocess.CompletedProcess([tool, *args], 0, "", "")

    MAX_CALLS = 200  # Schutz gegen Endlosschleifen (z. B. unique_branch bei immer belegtem Namen)

    def run_git(self, *args):
        self.git_calls.append(args)
        if len(self.git_calls) > self.MAX_CALLS:
            raise RuntimeError(f"mehr als {self.MAX_CALLS} git-Aufrufe: {args}")
        return self._answer(self.git_rules, args, "git")

    def run_gh(self, *args):
        self.gh_calls.append(args)
        return self._answer(self.gh_rules, args, "gh")

    def pushes(self) -> list[tuple[str, ...]]:
        return [c for c in self.git_calls if c and c[0] == "push"]

    def index(self, prefix: tuple) -> int:
        for i, c in enumerate(self.git_calls):
            if tuple(c[:len(prefix)]) == prefix:
                return i
        return -1


@pytest.fixture
def fake(monkeypatch):
    f = Fake()
    monkeypatch.setattr(ship, "_git", f.run_git)
    monkeypatch.setattr(ship, "_gh", f.run_gh)
    monkeypatch.setattr(ship, "_workflow_py", lambda: None)
    monkeypatch.setattr(ship, "_active_dialog", lambda: None)
    monkeypatch.setattr(ship, "_shipping_workflow", lambda: None)
    monkeypatch.setattr(ship.time, "sleep", lambda s: None)
    monkeypatch.setattr(ship.shutil, "which", lambda name: f"/usr/bin/{name}")
    return f


SYMREF = ("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
LS_SYMREF = ("ls-remote", "--symref", "origin", "HEAD")
LS_SYMREF_OUT = "ref: refs/heads/trunk\tHEAD\nabc123\tHEAD\n"
CURRENT = ("rev-parse", "--abbrev-ref", "HEAD")


def _on_branch(fake: Fake, branch: str) -> None:
    fake.git(CURRENT, 0, branch + "\n")


# --- default_branch(): Fallback (ersetzt 530 test_ls_remote_fallback..., test_both_fail...) ---

class TestDefaultBranch:

    def test_symbolic_ref_wins(self, fake):
        fake.git(SYMREF, 0, "origin/develop\n")
        assert ship.default_branch() == "develop"
        assert fake.index(LS_SYMREF) == -1

    def test_ls_remote_fallback_after_symbolic_ref_fails(self, fake):
        fake.git(SYMREF, 128, "")
        fake.git(LS_SYMREF, 0, LS_SYMREF_OUT)
        assert ship.default_branch() == "trunk"
        assert 0 <= fake.index(SYMREF) < fake.index(LS_SYMREF)

    def test_both_fail_gives_none(self, fake):
        fake.git(SYMREF, 128, "")
        fake.git(LS_SYMREF, 128, "")
        assert ship.default_branch() is None


# --- main(): Exit 2 ohne Feature-Branch (ersetzt 528 test_switch_branch..., 530 test_both_fail...) ---

class TestRefusesDefaultBranch:

    def test_main_without_branch_flag_exits_2_without_push(self, fake):
        _on_branch(fake, "main")
        fake.git(SYMREF, 0, "origin/main\n")
        assert ship.main(["--title", "T"]) == 2
        assert fake.pushes() == []
        assert fake.index(("switch",)) == -1

    def test_default_branch_unknown_on_main_exits_2_without_push(self, fake):
        _on_branch(fake, "main")
        fake.git(SYMREF, 128, "")
        fake.git(LS_SYMREF, 128, "")
        assert ship.main(["--title", "T"]) == 2
        assert fake.pushes() == []

    def test_remote_default_via_fallback_is_refused(self, fake):
        """Default-Branch `trunk` nur ueber `ls-remote --symref` ermittelbar -> Exit 2."""
        _on_branch(fake, "trunk")
        fake.git(SYMREF, 128, "")
        fake.git(LS_SYMREF, 0, LS_SYMREF_OUT)
        assert ship.main(["--dry-run"]) == 2
        assert fake.pushes() == []

    def test_detached_head_exits_2_even_with_branch_flag(self, fake):
        _on_branch(fake, "HEAD")
        fake.git(SYMREF, 0, "origin/main\n")
        assert ship.main(["--branch", "feat-x"]) == 2
        assert fake.pushes() == []
        assert fake.index(("switch",)) == -1


# --- Suffix bei nur remote belegtem Namen (ersetzt 528 test_name_conflict..., 530 test_conflict...) ---

def test_name_only_on_remote_gets_suffix(fake, capsys):
    _on_branch(fake, "main")
    fake.git(SYMREF, 0, "origin/main\n")
    fake.git(("rev-parse", "--verify", "--quiet"), 1, "")  # lokal nichts belegt
    fake.git(("ls-remote", "--heads", "origin", "feat-x"), 0, "abc123\trefs/heads/feat-x\n")
    assert ship.main(["--dry-run", "--branch", "feat-x"]) == 0
    assert "BRANCH=feat-x-2" in capsys.readouterr().out.splitlines()
    assert ("ls-remote", "--heads", "origin", "feat-x") in fake.git_calls
    assert fake.pushes() == []


# --- Voller Lauf: nie reset/--force, nie Default-Branch pushen (ersetzt 528 test_no_reset_and_no_force) ---

def test_full_run_never_resets_forces_or_pushes_default(fake, capsys, monkeypatch):
    monkeypatch.setattr(ship, "_issue_number", lambda: 824)  # #906: Merge braucht Closes-Vermerk
    _on_branch(fake, "main")
    fake.git(SYMREF, 0, "origin/main\n")
    fake.git(("rev-parse", "--verify", "--quiet"), 1, "")
    fake.git(("ls-remote", "--heads"), 0, "")
    created = []
    fake.gh(("pr", "create"), 0, lambda: created.append(1) or "")
    fake.gh(("pr", "list"), 0, lambda: json.dumps(
        [{"number": 7, "url": "https://example.invalid/pr/7", "isDraft": False,
          "baseRefName": "main"}] if created else []))
    fake.gh(("pr", "view"), 0, json.dumps({
        "statusCheckRollup": [{"__typename": "CheckRun", "name": "tests",
                               "status": "COMPLETED", "conclusion": "SUCCESS"}],
        "mergeStateStatus": "CLEAN", "mergeable": "MERGEABLE",
        "url": "https://example.invalid/pr/7", "isDraft": False, "body": "Closes #824"}))

    rc = ship.main(["--branch", "feat-x", "--merge", "squash", "--title", "T"])
    out = capsys.readouterr().out.splitlines()

    assert rc == 0, out
    assert "MERGED=yes" in out and "BRANCH=feat-x" in out
    assert ("switch", "-c", "feat-x") in fake.git_calls
    assert fake.pushes() == [("push", "-u", "origin", "feat-x")]
    for call in fake.git_calls:
        assert "reset" not in call, call
        assert not any(a == "--force" or a.startswith("--force") for a in call), call
    for call in fake.pushes():
        assert not ({"main", "master", "HEAD", "-f"} & set(call)), call
        assert not any(a.startswith("+") for a in call), call
    assert ("pr", "merge", "7", "--squash") in fake.gh_calls


# --- #1605: --branch gilt auch auf einem abweichenden Feature-Branch ---

def test_branch_flag_wins_over_differing_worktree_branch(fake, capsys):
    _on_branch(fake, "worktree-pochook-105")
    fake.git(SYMREF, 0, "origin/main\n")
    assert ship.main(["--dry-run", "--branch", "pochook-105"]) == 0
    assert "BRANCH=pochook-105" in capsys.readouterr().out.splitlines()


def test_branch_flag_pushes_local_to_named_remote_branch(fake):
    _on_branch(fake, "worktree-pochook-105")
    fake.git(SYMREF, 0, "origin/main\n")
    fake.git(("push",), 0, "")
    fake.gh(("auth",), 0, "")
    ship.main(["--branch", "pochook-105"])
    assert ("push", "-u", "origin", "worktree-pochook-105:refs/heads/pochook-105") in fake.git_calls
