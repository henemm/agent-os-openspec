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
CHANGELOG = REPO_ROOT / "CHANGELOG.md"
PLUGIN_JSON = REPO_ROOT / ".claude-plugin" / "plugin.json"

sys.path.insert(0, str(HOOKS_DIR))

import hook_utils  # noqa: E402
import adversary_dialog  # noqa: E402
import tdd_enforcement  # noqa: E402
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


# --- AC-9: workflow.py auto-green (Subprozess wie #509) --------------------

def _artifact(path: str, *, phase: str = "phase6_implement") -> dict:
    return {"type": "test_output", "path": path, "description": "pytest run",
            "phase": phase, "created": datetime.now().isoformat()}


class GreenSetup:
    def __init__(self, lay: Layout, session: Path, home: Path):
        self.lay = lay
        self.session = session
        self.home = home

    @property
    def state_path(self) -> Path:
        return self.lay.main / ".claude" / "workflows" / f"{WF}.json"

    def state(self) -> dict:
        return json.loads(self.state_path.read_text())

    def env(self) -> dict:
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("HERDR_", "OPENSPEC_", "CLAUDE_"))}
        env["CLAUDE_PROJECT_DIR"] = str(self.session)
        env["HOME"] = str(self.home)
        return env


def _green_setup(base: Path, art_path: str, *, main_session: bool = False) -> GreenSetup:
    lay = Layout(base)
    main = lay.main
    (main / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (main / "openspec.yaml").write_text("autonomy:\n  mode: auto\n")
    home = base / "_home"
    home.mkdir()
    for w in (lay.wt, lay.other):
        (w / ".claude").mkdir(exist_ok=True)
        (w / ".claude" / "active_workflow").write_text(WF)
    if main_session:
        (main / ".claude" / "active_workflow").write_text(WF)
    s = GreenSetup(lay, main if main_session else lay.wt, home)
    s.state_path.write_text(json.dumps({
        "name": WF, "workflow_type": "bugfix", "current_phase": "phase6_implement",
        "created": WF_CREATED, "spec_file": "docs/specs/demo.md", "spec_approved": True,
        "red_test_done": True,
        "test_artifacts": [_artifact(REL_RED, phase="phase5_tdd_red"), _artifact(art_path)],
        "phase_transitions": [], "phase_log": [], "approvals": [],
    }))
    return s


def _run_auto_green(s: GreenSetup):
    res = subprocess.run([sys.executable, str(WORKFLOW_PY), "auto-green"], capture_output=True,
                         text=True, env=s.env(), cwd=str(s.session), timeout=30)
    assert res.returncode == 0, (res.returncode, res.stdout, res.stderr)
    m = re.search(r"^AUTO_GREEN=(\w+)\s*$", res.stdout, re.M)
    assert m, f"Zeile AUTO_GREEN=... fehlt: stdout={res.stdout!r} stderr={res.stderr!r}"
    r = re.search(r"^REASON=(.*)$", res.stdout, re.M)
    assert r, res.stdout
    return m.group(1), r.group(1), res


def _assert_human_path(s: GreenSetup, label: str) -> None:
    before = s.state_path.read_bytes()
    verdict, reason, res = _run_auto_green(s)
    assert verdict == "human", (label, reason, res.stdout, res.stderr)
    assert REASON_PATH in reason, (label, reason)
    assert s.state_path.read_bytes() == before, f"{label}: State muss byte-identisch bleiben"


def test_green_artifact_in_foreign_worktree_gives_human(tmp_path):
    """AC-9: GREEN-Log nur im fremden Worktree — relativ (..), absolut, Hauptrepo-Sitzung -> human."""
    # a) Worktree-Sitzung, relativ per `..` in den fremden Worktree
    base_a = tmp_path / "a"
    base_a.mkdir()
    wt_a = base_a / "main" / ".claude" / "worktrees" / "wt"
    other_a = base_a / "main" / ".claude" / "worktrees" / "other"
    rel_a = os.path.relpath(other_a / REL_GREEN, wt_a)
    s = _green_setup(base_a, rel_a)
    _write(s.lay.other / REL_GREEN, PYTEST_GREEN)
    assert (s.lay.wt / rel_a).exists()
    _assert_human_path(s, "relativ ..")

    # b) Worktree-Sitzung, absoluter Pfad in den fremden Worktree
    base_b = tmp_path / "b"
    base_b.mkdir()
    abs_b = base_b / "main" / ".claude" / "worktrees" / "other" / REL_GREEN
    s = _green_setup(base_b, str(abs_b))
    _write(abs_b, PYTEST_GREEN)
    _assert_human_path(s, "absolut")

    # c) Hauptrepo-Sitzung, relativer Pfad in einen Worktree (dort jeder Worktree fremd)
    base_c = tmp_path / "c"
    base_c.mkdir()
    rel_c = f".claude/worktrees/other/{REL_GREEN}"
    s = _green_setup(base_c, rel_c, main_session=True)
    _write(s.lay.main / rel_c, PYTEST_GREEN)
    _assert_human_path(s, "Hauptrepo-Sitzung relativ")


# --- AC-10: Briefing ---------------------------------------------------------

def test_briefing_in_foreign_worktree_rejected(lay, monkeypatch):
    """AC-10: Briefing im fremden Worktree abgelehnt; eigener Worktree und Hauptrepo akzeptiert."""
    foreign = _write(lay.other / "docs" / "briefings" / "x.md", "# Briefing\n")
    own = _write(lay.wt / "docs" / "briefings" / "own.md", "# Briefing\n")
    in_main = _write(lay.main / "docs" / "briefings" / "main.md", "# Briefing\n")

    # Worktree-Sitzung
    _session(monkeypatch, lay.wt)
    rel_foreign = os.path.relpath(foreign, lay.wt)
    assert workflow._briefing_path_inside_project(rel_foreign) is None
    assert workflow._briefing_path_inside_project("docs/briefings/own.md") is not None
    assert workflow._briefing_path_inside_project("docs/briefings/main.md") is not None

    # Hauptrepo-Sitzung: Pfad in einen Worktree ist fremd
    _session(monkeypatch, lay.main)
    assert workflow._briefing_path_inside_project(".claude/worktrees/other/docs/briefings/x.md") is None
    assert workflow._briefing_path_inside_project(".claude/worktrees/wt/docs/briefings/own.md") is None
    assert workflow._briefing_path_inside_project("docs/briefings/main.md") is not None
    assert own.exists() and in_main.exists()

    # set-briefing (Subprozess) aus der Hauptrepo-Sitzung mit absolutem Pfad im Worktree
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "CLAUDE_"))}
    env["CLAUDE_PROJECT_DIR"] = str(lay.main)
    env["HOME"] = str(lay.tmp / "_home")
    (lay.tmp / "_home").mkdir(exist_ok=True)
    for path in (foreign, os.path.relpath(foreign, lay.main)):
        res = subprocess.run([sys.executable, str(WORKFLOW_PY), "set-briefing", str(path)],
                             capture_output=True, text=True, env=env, cwd=str(lay.main),
                             timeout=30)
        assert res.returncode != 0, (path, res.stdout, res.stderr)
        assert BRIEFING_OUTSIDE_MSG in res.stderr, (path, res.stderr)


# --- AC-11: Dialog-Artefakt -------------------------------------------------

def test_dialog_artifact_in_foreign_worktree_rejected(lay, monkeypatch):
    """AC-11: Dialog-Artefakt im fremden Worktree gilt als ausserhalb; eigene/Hauptrepo nicht."""
    foreign = _write(lay.other / "docs" / "artifacts" / WF / "adversary-dialog.md", "# Dialog\n")
    own = _write(lay.wt / "docs" / "artifacts" / WF / "own-dialog.md", "# Dialog\n")
    in_main = _write(lay.main / "docs" / "artifacts" / WF / "main-dialog.md", "# Dialog\n")

    _session(monkeypatch, lay.wt)
    assert adversary_dialog._outside_roots(foreign) is True
    assert adversary_dialog._outside_roots(own) is False
    assert adversary_dialog._outside_roots(in_main) is False

    for raw in (str(foreign), os.path.relpath(foreign, lay.wt)):
        wf = {"name": WF, "test_artifacts": [
            {"type": "adversary_dialog", "path": raw, "description": "Dialog"}]}
        msg = adversary_dialog.check_dialog_evidence(wf)
        assert msg is not None and DIALOG_OUTSIDE_MSG in msg, (raw, msg)

    # Hauptrepo-Sitzung: jeder Worktree fremd
    _session(monkeypatch, lay.main)
    assert adversary_dialog._outside_roots(foreign) is True
    assert adversary_dialog._outside_roots(in_main) is False


# --- AC-12 / AC-13: RED-Artefakt (tdd_enforcement) ---------------------------

def _red_entry(path: str) -> dict:
    return {"type": "test_output", "path": path,
            "description": "2 Tests FAILED wie erwartet vor der Umsetzung"}


def test_red_artifact_in_foreign_worktree_rejected(lay, monkeypatch):
    """AC-12: RED-Artefakt im fremden Worktree (relativ .. und absolut) abgelehnt."""
    rel_own = f"docs/artifacts/{WF}/red.log"
    _write(lay.wt / rel_own, RED_CONTENT)
    foreign = _write(lay.other / f"docs/artifacts/{WF}/red.log", RED_CONTENT)
    monkeypatch.setattr(hook_utils, "_find_worktree_root", lambda: lay.wt)

    # Gegenprobe: derselbe Inhalt im eigenen Worktree ist gueltig.
    assert tdd_enforcement._validate_artifact(_red_entry(rel_own), lay.main) is None

    rel_foreign = os.path.relpath(foreign, lay.wt)
    assert (lay.wt / rel_foreign).exists()
    assert tdd_enforcement._validate_artifact(_red_entry(rel_foreign), lay.main) is not None
    assert tdd_enforcement._validate_artifact(_red_entry(str(foreign)), lay.main) is not None


def test_red_artifact_absolute_tmp_still_accepted(lay, monkeypatch):
    """AC-13: absolutes RED-Log ausserhalb von Worktree und Hauptrepo bleibt akzeptiert."""
    outside = _write(lay.tmp / "tmp-outside" / "x.log", RED_CONTENT)
    assert not outside.resolve().is_relative_to(lay.main.resolve())
    monkeypatch.setattr(hook_utils, "_find_worktree_root", lambda: lay.wt)
    assert tdd_enforcement._validate_artifact(_red_entry(str(outside)), lay.main) is None
    monkeypatch.setattr(hook_utils, "_find_worktree_root", lambda: None)
    assert tdd_enforcement._validate_artifact(_red_entry(str(outside)), lay.main) is None


# --- AC-14: Patch-Punkte ------------------------------------------------------

def test_patch_points_still_effective(lay, monkeypatch):
    """AC-14: Patch von hook_utils._find_worktree_root / workflow._worktree_root_if_any wirkt
    auf die Helfer (Default-Argumente) und auf alle drei Gates."""
    rel = f"docs/artifacts/{WF}/green.log"
    own = _write(lay.wt / rel, PYTEST_GREEN)
    foreign = _write(lay.other / rel, PYTEST_GREEN)
    red_own = _write(lay.wt / f"docs/artifacts/{WF}/red.log", RED_CONTENT)
    red_foreign = _write(lay.other / f"docs/artifacts/{WF}/red.log", RED_CONTENT)

    # Sitzung steht im Hauptrepo; nur der Patch macht wt zum eigenen Worktree.
    _session(monkeypatch, lay.main)
    monkeypatch.setattr(hook_utils, "_find_worktree_root", lambda: lay.wt)
    monkeypatch.setattr(workflow, "_worktree_root_if_any", lambda: lay.wt)

    # Helfer mit Default-Argumenten
    assert Path(hook_utils.resolve_worktree_first(rel)).resolve() == lay.wt.resolve()
    assert hook_utils.inside_own_roots(own) is True
    assert hook_utils.inside_own_roots(foreign) is False

    # Gate 1: workflow
    got = workflow._green_artifact_file(rel)
    assert got is not None and Path(got) == own.resolve()
    assert workflow._green_artifact_file(str(foreign)) is None
    assert workflow._green_artifact_file(str(own)) is not None

    # Gate 2: adversary_dialog
    assert adversary_dialog._outside_roots(own) is False
    assert adversary_dialog._outside_roots(foreign) is True

    # Gate 3: tdd_enforcement
    assert tdd_enforcement._validate_artifact(_red_entry(str(red_own)), lay.main) is None
    assert tdd_enforcement._validate_artifact(_red_entry(str(red_foreign)), lay.main) is not None


# --- AC-16 --------------------------------------------------------------------

def test_version_and_changelog_mention_516():
    """AC-16: plugin.json auf 4.31.1, oberster Versionsabschnitt im CHANGELOG nennt #516."""
    data = json.loads(PLUGIN_JSON.read_text())
    # Seit 4.32.0 (#578) nicht mehr auf 4.31.1 festgenagelt: spaetere Versionen erlaubt,
    # der Abschnitt 4.31.1 muss #516 weiter nennen.
    version = data.get("version")
    assert version and tuple(map(int, version.split("."))) >= (4, 31, 1), version

    text = CHANGELOG.read_text()
    headers = list(re.finditer(r"^## \[(\d+\.\d+\.\d+)\][^\n]*$", text, re.M))
    assert headers, "kein Versionsabschnitt im CHANGELOG"
    idx = next((i for i, h in enumerate(headers) if h.group(1) == "4.31.1"), None)
    assert idx is not None, "kein Abschnitt 4.31.1 im CHANGELOG"
    first = headers[idx]
    end = headers[idx + 1].start() if len(headers) > idx + 1 else len(text)
    section = text[first.end():end]
    assert "#516" in section, "Abschnitt 4.31.1 nennt #516 nicht"
