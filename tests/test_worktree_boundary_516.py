"""Worktree-Grenze fuer Artefakt-Pfade (Issue #516) — Tests zu AC-1 bis AC-14 und AC-16.

Spec: docs/specs/fix-516-worktree-grenze.md

Aufbau (echtes `tmp_path`):
- Hauptrepo `<main>` mit `.git`-ORDNER.
- Eigener Worktree `<main>/.claude/worktrees/wt` und fremder Worktree
  `<main>/.claude/worktrees/other`, jeweils mit `.git`-DATEI
  (`gitdir: <main>/.git/worktrees/<n>`, Zielordner existiert).
- Submodul `<main>/vendor/sub` mit `.git`-Datei nach `<main>/.git/modules/sub`.
- Worktree ausserhalb: Geschwister-Ordner `<tmp>/wt-sibling`.

Die neuen Helfer werden bewusst ueber `hook_utils.<name>` im Test angesprochen,
nicht auf Modulebene importiert: vor der Umsetzung scheitert jeder Helfer-Test
einzeln mit AttributeError statt die ganze Datei beim Import zu kippen.

AC-15 (bestehende Tests #509/#1478/Dialog unveraendert gruen) ist der
Regressionslauf, hier keine eigenen Tests.
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

sys.path.insert(0, str(HOOKS_DIR))

import hook_utils  # noqa: E402
import workflow  # noqa: E402

WF = "fix-516-demo"
WF_CREATED = "2026-11-04T10:00:00.000000"
REL_GREEN = f"docs/artifacts/{WF}/green.log"
REL_RED = f"docs/artifacts/{WF}/red.log"

REASON_PATH = ("GREEN-Artefakt fehlt, ist keine regulaere Datei "
               "oder liegt ausserhalb des Projekts")
DIALOG_OUTSIDE_MSG = "Dialog-Artefakt liegt außerhalb von Projekt und Worktree"
BRIEFING_OUTSIDE_MSG = "Briefing liegt ausserhalb des Projekts"

PYTEST_GREEN = (
    "============================= test session starts ==============================\n"
    "platform linux -- Python 3.11.9, pytest-8.2.0, pluggy-1.5.0\n"
    "rootdir: /work/demo\n"
    "collected 3 items\n"
    "\n"
    "tests/test_demo.py::test_alpha PASSED                                    [ 33%]\n"
    "tests/test_demo.py::test_beta PASSED                                     [ 66%]\n"
    "tests/test_demo.py::test_gamma PASSED                                    [100%]\n"
    "\n"
    "============================== 3 passed in 0.12s ===============================\n"
)

RED_CONTENT = (
    "============================= test session starts ==============================\n"
    "collected 2 items\n\n"
    "tests/test_demo.py::test_alpha FAILED                                    [ 50%]\n"
    "tests/test_demo.py::test_beta FAILED                                     [100%]\n\n"
    "FAILED tests/test_demo.py::test_alpha - AssertionError: assert 1 == 2\n"
    "FAILED tests/test_demo.py::test_beta - AssertionError: assert 3 == 4\n"
    "============================== 2 failed in 0.10s ===============================\n"
)


# --- Fixtures / Helpers ----------------------------------------------------

def _write(path: Path, content: str = "x" * 200) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def _make_worktree(main: Path, wt: Path, name: str) -> Path:
    wt.mkdir(parents=True, exist_ok=True)
    (main / ".git" / "worktrees" / name).mkdir(parents=True, exist_ok=True)
    (wt / ".git").write_text(f"gitdir: {main}/.git/worktrees/{name}\n")
    return wt


class Layout:
    def __init__(self, tmp_path: Path, *, create_other: bool = True):
        self.tmp = tmp_path
        self.main = tmp_path / "main"
        (self.main / ".git").mkdir(parents=True)
        self.wt = _make_worktree(self.main, self.main / ".claude" / "worktrees" / "wt", "wt")
        self.other = self.main / ".claude" / "worktrees" / "other"
        if create_other:
            _make_worktree(self.main, self.other, "other")


@pytest.fixture
def lay(tmp_path) -> Layout:
    return Layout(tmp_path)


def _session(monkeypatch, session: Path) -> None:
    """In-Process-Sitzung: cwd und CLAUDE_PROJECT_DIR auf `session`."""
    for k in list(os.environ):
        if k.startswith(("OPENSPEC_", "HERDR_")):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(session))
    monkeypatch.chdir(session)


# --- AC-1 -------------------------------------------------------------------

def test_own_worktree_allowed_relative_and_absolute(lay):
    """AC-1: Datei im eigenen Worktree — relativ aufgeloest und absolut erlaubt."""
    rel = "docs/artifacts/x/own.log"
    f = _write(lay.wt / rel)

    root = hook_utils.resolve_worktree_first(rel, wt=lay.wt, main=lay.main)
    assert Path(root).resolve() == lay.wt.resolve(), root
    assert hook_utils.inside_own_roots(Path(root) / rel, wt=lay.wt, main=lay.main) is True
    assert hook_utils.inside_own_roots(f, wt=lay.wt, main=lay.main) is True
    assert hook_utils.is_foreign_worktree_path(f.resolve(), lay.wt, lay.main) is False


# --- AC-2 -------------------------------------------------------------------

def test_foreign_worktree_rejected_relative_and_absolute(lay):
    """AC-2: Datei im fremden Worktree — relativ per `..` aus wt und absolut abgelehnt."""
    f = _write(lay.other / "docs" / "artifacts" / "x" / "foreign.log")
    rel = os.path.relpath(f, lay.wt)
    assert rel.startswith("..")

    via_rel = lay.wt / rel
    assert via_rel.exists()
    assert hook_utils.is_foreign_worktree_path(via_rel.resolve(), lay.wt, lay.main) is True
    assert hook_utils.inside_own_roots(via_rel, wt=lay.wt, main=lay.main) is False

    assert hook_utils.is_foreign_worktree_path(f.resolve(), lay.wt, lay.main) is True
    assert hook_utils.inside_own_roots(f, wt=lay.wt, main=lay.main) is False


# --- AC-3 -------------------------------------------------------------------

def test_symlink_into_foreign_worktree_rejected(lay):
    """AC-3: Symlink im eigenen Worktree / Hauptrepo auf Datei im fremden Worktree -> falsch."""
    target = _write(lay.other / "docs" / "foreign.log")

    link_wt = lay.wt / "docs" / "link.log"
    link_wt.parent.mkdir(parents=True, exist_ok=True)
    link_wt.symlink_to(target)
    link_main = lay.main / "docs" / "link.log"
    link_main.parent.mkdir(parents=True, exist_ok=True)
    link_main.symlink_to(target)

    assert hook_utils.inside_own_roots(link_wt, wt=lay.wt, main=lay.main) is False
    assert hook_utils.inside_own_roots(link_main, wt=lay.wt, main=lay.main) is False
    assert hook_utils.inside_own_roots(link_main, wt=None, main=lay.main) is False


# --- AC-4 -------------------------------------------------------------------

def test_main_session_every_worktree_is_foreign(lay):
    """AC-4: Hauptrepo-Sitzung (wt None) — Dateien in wt und other sind beide fremd."""
    f_wt = _write(lay.wt / "docs" / "a.log")
    f_other = _write(lay.other / "docs" / "b.log")
    assert hook_utils.is_foreign_worktree_path(f_wt.resolve(), None, lay.main) is True
    assert hook_utils.is_foreign_worktree_path(f_other.resolve(), None, lay.main) is True
    assert hook_utils.inside_own_roots(f_wt, wt=None, main=lay.main) is False
    assert hook_utils.inside_own_roots(f_other, wt=None, main=lay.main) is False


# --- AC-5 -------------------------------------------------------------------

def test_main_repo_file_allowed(lay):
    """AC-5: Datei im Hauptrepo ausserhalb .claude/worktrees/ — in beiden Sitzungsarten erlaubt."""
    f = _write(lay.main / "docs" / "artifacts" / "x" / "main.log")
    assert hook_utils.inside_own_roots(f, wt=lay.wt, main=lay.main) is True
    assert hook_utils.inside_own_roots(f, wt=None, main=lay.main) is True
    assert hook_utils.is_foreign_worktree_path(f.resolve(), lay.wt, lay.main) is False
    assert hook_utils.is_foreign_worktree_path(f.resolve(), None, lay.main) is False


# --- AC-6 -------------------------------------------------------------------

def test_worktree_outside_main_allowed(tmp_path):
    """AC-6: eigener Worktree als Geschwister von main — Datei darin erlaubt."""
    lay = Layout(tmp_path)
    sib = _make_worktree(lay.main, tmp_path / "wt-sibling", "sib")
    f = _write(sib / "docs" / "artifacts" / "x" / "green.log")
    assert hook_utils.inside_own_roots(f, wt=sib, main=lay.main) is True
    assert hook_utils.is_foreign_worktree_path(f.resolve(), sib, lay.main) is False
    root = hook_utils.resolve_worktree_first("docs/artifacts/x/green.log", wt=sib, main=lay.main)
    assert Path(root).resolve() == sib.resolve()


# --- AC-7 -------------------------------------------------------------------

def test_submodule_is_not_a_worktree(lay):
    """AC-7: `.git`-Datei mit gitdir nach .git/modules/ (Submodul) ist kein Worktree."""
    sub = lay.main / "vendor" / "sub"
    sub.mkdir(parents=True)
    (lay.main / ".git" / "modules" / "sub").mkdir(parents=True)
    (sub / ".git").write_text(f"gitdir: {lay.main}/.git/modules/sub\n")
    f = _write(sub / "docs" / "x.log")

    assert hook_utils.is_foreign_worktree_path(f.resolve(), lay.wt, lay.main) is False
    assert hook_utils.is_foreign_worktree_path(f.resolve(), None, lay.main) is False
    assert hook_utils.inside_own_roots(f, wt=lay.wt, main=lay.main) is True
    assert hook_utils.inside_own_roots(f, wt=None, main=lay.main) is True


# --- AC-8 -------------------------------------------------------------------

def test_nonexistent_path_under_foreign_worktree_rejected(tmp_path):
    """AC-8: nicht existierender Pfad unter .claude/worktrees/other (Ordner fehlt) -> fremd (Variante A)."""
    lay = Layout(tmp_path, create_other=False)
    assert not lay.other.exists()
    p = lay.other / "docs" / "artifacts" / "x" / "green.log"

    assert hook_utils.is_foreign_worktree_path(p.resolve(), lay.wt, lay.main) is True
    assert hook_utils.is_foreign_worktree_path(p.resolve(), None, lay.main) is True
    assert hook_utils.inside_own_roots(p, wt=lay.wt, main=lay.main) is False
    assert hook_utils.inside_own_roots(p, wt=None, main=lay.main) is False




# --- AC-10: Briefing ---------------------------------------------------------


# --- AC-11: Dialog-Artefakt -------------------------------------------------


# --- AC-14: Patch-Punkte ------------------------------------------------------


# --- AC-16 --------------------------------------------------------------------

def test_changelog_mentions_516():
    """AC-16: CHANGELOG nennt #516 (#817: ohne Abschnitt 4.31.1; Versionen prueft
    zentral tests/test_readme_version_195.py)."""
    assert_changelog_mentions(516)
