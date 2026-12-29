"""Regressionstest fuer Issue #155 (bash_gate misst den Commit-Inhalt im
Hauptrepo statt im Worktree).

`bash_gate.main()` ermittelt die vorgemerkten Dateien mit
`git diff --cached --name-only` und `cwd=_root`, wobei `_root =
find_project_root()` einen Git-Worktree bewusst auf den HAUPTREPO-Root
aufloest. Fuer geteilten Zustand (`.claude/workflows/*.json`) ist das richtig,
fuer eine Messung am ARBEITSBAUM falsch: der Commit passiert im Worktree, im
Hauptrepo ist nichts vorgemerkt → die Liste ist leer.

Uebrig ist die Folge fuer `required_staged_files`: es prueft gegen dieselbe leere
Liste; auch der Fallback (`git diff --name-only -- <datei>`) laeuft im falschen
Baum → das Gate blockt nie. (Die E2E-Scope-Erkennung 5d entfiel mit #1712.)

Gleiche Fehlerklasse wie #96 (LoC-Gate) und #144 (Spec-/Briefing-Pfade).

Kein Mock-Theater: echte Git-Repos, echter `git worktree add`, echter Commit-
Versuch. Der Hook laeuft als SUBPROZESS mit `cwd=worktree` — nur so wird das
tatsaechliche `cwd=`-Verhalten geprueft. Ein Direktaufruf waere
vor UND nach dem Fix identisch, weil der Defekt darin liegt, was in die
Pruefung hineingereicht wird.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BASH_GATE = HOOKS_DIR / "bash_gate.py"

WF_NAME = "fix-155"


def _git(args: list, cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True,
                   capture_output=True, text=True)


@pytest.fixture
def repo_and_worktree(tmp_path):
    """Echtes Hauptrepo mit daran gelinktem, echtem Git-Worktree.

    Der Workflow-State liegt — wie in Produktion — ausschliesslich im
    Hauptrepo; der Worktree traegt nur seine `active_workflow`-Identitaet
    (resolve_active_workflow ignoriert in Worktrees bewusst die Env-Var, #58).
    """
    main = tmp_path / "main_repo"
    main.mkdir()
    _git(["init", "-b", "main"], main)
    _git(["config", "user.email", "test@example.invalid"], main)
    _git(["config", "user.name", "Test"], main)
    _git(["config", "commit.gpgsign", "false"], main)

    (main / "src").mkdir()
    (main / "src" / "app.py").write_text("BASE = 0\n")
    (main / "docs").mkdir()
    (main / "docs" / "readme.md").write_text("# doc\n")
    (main / "CHANGELOG.md").write_text("# Changelog\n")
    _git(["add", "-A"], main)
    _git(["commit", "-m", "init"], main)

    worktree = tmp_path / "worktrees" / WF_NAME
    _git(["worktree", "add", str(worktree), "-b", WF_NAME], main)

    # Workflow-State im Hauptrepo. `workflow_type: feature-fast` laesst das
    # Adversary-Gate (5c) passieren, damit die Scope-Erkennung (5d) ueberhaupt
    # erreicht wird — 5c blockt sonst vorher und der Hook endet mit Exit 2.
    wf_dir = main / ".claude" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / f"{WF_NAME}.json").write_text(json.dumps({
        "name": WF_NAME,
        "current_phase": "phase6_implement",
        "workflow_type": "feature-fast",
    }))
    (worktree / ".claude").mkdir(parents=True, exist_ok=True)
    (worktree / ".claude" / "active_workflow").write_text(WF_NAME)

    return main, worktree


def _run_gate(cwd: Path, command: str = "git commit -m 'x'"):
    """Ruft bash_gate.py als Hook auf. Gibt (returncode, stderr) zurueck."""
    env = dict(os.environ)
    # Die Sitzungs-Env zeigt auf das ECHTE Repo — sie wuerde `_root` dorthin
    # umbiegen und den Test am Testobjekt vorbeilaufen lassen.
    for var in ("CLAUDE_PROJECT_DIR", "CLAUDE_TOOL_INPUT",
                "OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    payload = json.dumps({"tool_input": {"command": command}})
    proc = subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(cwd), input=payload, capture_output=True, text=True, timeout=60,
    )
    return proc.returncode, proc.stderr


class TestRequiredStagedFilesInWorktree:
    """Zweite Haelfte von #155: dieselbe Wurzel macht `required_staged_files`
    wirkungslos."""

    @staticmethod
    def _write_config(main: Path) -> None:
        (main / "config.yaml").write_text(
            "pre_commit:\n  required_staged_files:\n    - CHANGELOG.md\n"
        )

    def test_unstaged_required_file_blocks_in_worktree(self, repo_and_worktree):
        """Die Pflichtdatei ist im Worktree geaendert, aber nicht vorgemerkt →
        das Gate muss blocken. Vor dem Fix sah der Fallback-`git diff` den
        sauberen Hauptrepo-Baum und liess still durch."""
        main, worktree = repo_and_worktree
        self._write_config(main)
        (worktree / "CHANGELOG.md").write_text("# Changelog\n- neu\n")
        (worktree / "src" / "app.py").write_text("BASE = 4\n")
        _git(["add", "src/app.py"], worktree)

        rc, stderr = _run_gate(worktree)

        assert rc == 2, (
            "Ungestagte Pflichtdatei muss blocken — das Gate hat den "
            f"Hauptrepo-Baum geprueft. rc={rc}, stderr={stderr!r}"
        )
        assert "CHANGELOG.md" in stderr

    def test_staged_required_file_passes_in_worktree(self, repo_and_worktree):
        """Gegenprobe: ist die Pflichtdatei vorgemerkt, darf nichts blocken."""
        main, worktree = repo_and_worktree
        self._write_config(main)
        (worktree / "CHANGELOG.md").write_text("# Changelog\n- neu\n")
        _git(["add", "CHANGELOG.md"], worktree)

        rc, stderr = _run_gate(worktree)

        assert rc == 0, (
            f"Vorgemerkte Pflichtdatei darf nicht blocken. stderr={stderr!r}"
        )


