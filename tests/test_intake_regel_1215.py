"""Intake-Regel für die Workflow-Wahl (#1215).

Spec: docs/specs/fast/intake-regel-1215.md (AC-1 bis AC-5).

Festgelegte CLI:
- `workflow.py intake-rule [--risiko keins|daten|sicherheit|kunden]
  [--umfang winzig|normal|gross]` (Defaults keins/normal) gibt
  `INTAKE_WORKFLOW=direct|fast|full` und `KRITERIUM=<Satz>` aus, Exit 0.
  Regel: keins+winzig -> direct; Risiko UND gross -> full; sonst fast.
- `start <name> --type feature` ohne `--begruendung` schreibt einen Hinweis
  (enthält „Risiko UND umfangreich“) auf stderr und legt trotzdem an.

Alle Testdaten sind erfunden; Start-Tests laufen in einem isolierten Git-Projekt.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
INTAKE_MD = REPO_ROOT / "core" / "commands" / "00-intake.md"
BEDIENUNG_MD = REPO_ROOT / "docs" / "bedienung.md"

WF = "beispiel-vorhaben"
REGEL = "Risiko UND umfangreich"
ZWEIFEL = "im Zweifel Fast Track"

_SCRUBBED = {"CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT",
             "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK", "PYTHONPATH"}


def _base_env() -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in _SCRUBBED and not k.startswith(("GIT_", "HERDR_", "STUB_"))}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _git(args: list, cwd: Path) -> str:
    res = subprocess.run(
        ["git", "-c", "user.email=t@t.invalid", "-c", "user.name=Test",
         "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
        cwd=str(cwd), capture_output=True, text=True, env=_base_env(),
    )
    assert res.returncode == 0, f"git {args} failed: {res.stderr}"
    return res.stdout.strip()


def _repo(tmp_path: Path) -> Path:
    proj = tmp_path / "proj"
    proj.mkdir(parents=True)
    _git(["init", "-q"], proj)
    (proj / ".gitignore").write_text(".claude/\n_home/\n_bin/\n")
    (proj / "README.md").write_text("x\n")
    _git(["add", "-A"], proj)
    _git(["commit", "-q", "-m", "init"], proj)
    head = _git(["rev-parse", "HEAD"], proj)
    _git(["update-ref", "refs/remotes/origin/main", head], proj)
    _git(["symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main"], proj)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    return proj


def _cli_env(proj: Path) -> dict:
    """Hermetisch: kein gh/herdr im PATH, keine Registrierung am Issue."""
    env = _base_env()
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["OPENSPEC_ISSUE_CLAIM"] = "0"
    bindir = proj / "_bin"
    bindir.mkdir(exist_ok=True)
    for tool, target in (("python3", sys.executable), ("git", shutil.which("git"))):
        link = bindir / tool
        if target and not link.exists():
            link.symlink_to(target)
    env["PATH"] = str(bindir)
    return env


def _cli(proj: Path, *args: str):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_cli_env(proj), cwd=str(proj), timeout=60)


def _intake(tmp_path, *args):
    proj = _repo(tmp_path)
    res = _cli(proj, "intake-rule", *args)
    assert res.returncode == 0, f"intake-rule exit {res.returncode}: {res.stderr}"
    lines = res.stdout.splitlines()
    wf = [ln for ln in lines if ln.startswith("INTAKE_WORKFLOW=")]
    krit = [ln for ln in lines if ln.startswith("KRITERIUM=")]
    assert len(wf) == 1, f"keine INTAKE_WORKFLOW-Zeile: {res.stdout!r}"
    assert len(krit) == 1 and krit[0].split("=", 1)[1].strip(), \
        f"keine KRITERIUM-Zeile mit Satz: {res.stdout!r}"
    return wf[0].split("=", 1)[1].strip()


# --- AC-1 ---------------------------------------------------------------------


# --- AC-2 ---------------------------------------------------------------------


# --- AC-3 ---------------------------------------------------------------------


# --- AC-4 ---------------------------------------------------------------------


# --- AC-5 ---------------------------------------------------------------------

@pytest.mark.parametrize("doc", [BEDIENUNG_MD], ids=["bedienung"])
def test_ac5_doku_nennt_regel(doc):
    """AC-5: die Anleitung nennt die Regel und „im Zweifel Fast Track“."""
    text = doc.read_text(encoding="utf-8")
    assert REGEL in text, f"{doc.name}: „{REGEL}“ fehlt"
    assert ZWEIFEL in text, f"{doc.name}: „{ZWEIFEL}“ fehlt"
