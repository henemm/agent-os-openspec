"""bash_gate-Erkennung (#299 Teil A): Testhelfer plus hook_utils.is_pure_git_command (AC-14).

Die Wirkungstests gegen Commit-Gate, State-Integrity und Rebase-Pflicht entfielen
mit dem Rueckbau der Sperren (#1712). Die Helfer (_gate, _sandbox, _git, _configure)
nutzen weitere Testdateien.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BASH_GATE = HOOKS_DIR / "bash_gate.py"
sys.path.insert(0, str(HOOKS_DIR))

import hook_utils  # noqa: E402

WF = "sandboxwf"


def _write_workflow(root: Path, workflow_type: str = "feature", phase: str = "phase6_implement") -> None:
    claude = root / ".claude"
    (claude / "workflows").mkdir(parents=True, exist_ok=True)
    (claude / "active_workflow").write_text(WF + "\n")
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF,
        "current_phase": phase,
        "workflow_type": workflow_type,
    }))


def _sandbox(tmp_path: Path, workflow_type: str = "feature") -> Path:
    """Projekt-Sandbox mit aktivem Workflow in phase6_implement ohne Verdict."""
    (tmp_path / ".git").mkdir()  # kein Worktree -> Haupt-Repo-Aufloesung
    _write_workflow(tmp_path, workflow_type=workflow_type)
    return tmp_path


def _gate(command: str, project_dir: Path, cwd: "Path | None" = None) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(cwd or project_dir), env=env, capture_output=True, text=True, timeout=60,
    )


def _git(args, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    # LC_ALL=C: Kontrollen pruefen englische Git-Meldungen; deutsche Git-Sprache darf sie nicht kippen (#787).
    env = {**os.environ, "LC_ALL": "C", "LANG": "C"}
    proc = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=60, env=env)
    if check:
        assert proc.returncode == 0, f"git {args} in {cwd}: {proc.stderr}"
    return proc


def _configure(repo: Path) -> None:
    _git(["config", "user.email", "test@example.invalid"], repo)
    _git(["config", "user.name", "Test"], repo)
    _git(["config", "commit.gpgsign", "false"], repo)


def test_git_status_mit_umleitung_ist_rein_git_und_trenner_bleiben():
    """AC-14: Unit-Pruefung von hook_utils.is_pure_git_command."""
    soll = {
        "git status 2>&1": True,
        "git status &>/dev/null": True,
        "git log >> out.txt": True,
        "git status 2>&1 && touch x": False,
        "git status & touch x": False,
        "git status | cat": False,
        "git status && touch x": False,
    }
    wrong = [f"  is_pure_git_command({c!r}) = {hook_utils.is_pure_git_command(c)} (soll {s})"
             for c, s in soll.items() if hook_utils.is_pure_git_command(c) is not s]
    assert not wrong, "AC-14: Umleitung/Trenner falsch eingeordnet:\n" + "\n".join(wrong)
