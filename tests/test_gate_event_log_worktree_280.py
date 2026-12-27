"""Regressionstest fuer Issue #280, Befund 2 (#265): Gate-Event-Log
respektiert die Worktree-Wurzel.

`log_gate_event()` loeste ihren Schreibort ueber `find_project_root()` auf —
eine Funktion, die jede Worktree-Sitzung bewusst auf den Haupt-Ordner abbildet
(richtig fuer geteilten Zustand, falsch fuer eine reine Beobachtung). Folgen:
(1) Blockaden einer Worktree-Sitzung landen im Log des Haupt-Ordners;
(2) zwei Testdateien, die den Guard in-process aufrufen, haengen bei jedem
Testlauf reale Zeilen an das echte `.claude/gate-events.jsonl` an.

Aufbau analog zu tests/test_loc_gate_worktree_root_96.py: echtes Haupt-Repo,
echter `git worktree add`, `monkeypatch.chdir()` statt injizierter Root. Die
Blockade laeuft ueber die echte Produktionsfunktion `hook_utils.block()`.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import hook_utils  # noqa: E402

LOG_REL = Path(".claude") / "gate-events.jsonl"


def _git(args: list, cwd: Path) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True,
                   capture_output=True, text=True)


def _lines(path: Path) -> list:
    if not path.exists():
        return []
    return [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


@pytest.fixture
def repo_and_worktree(tmp_path, monkeypatch):
    """Echtes Hauptrepo mit einem daran gelinkten, echten Git-Worktree."""
    # Root-Aufloesung darf nur ueber die cwd laufen, nicht ueber die Umgebung
    # der aufrufenden Sitzung.
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.delenv("CLAUDE_TOOL_INPUT", raising=False)

    main = tmp_path / "main_repo"
    main.mkdir()
    _git(["init", "-b", "main"], main)
    _git(["config", "user.email", "test@example.invalid"], main)
    _git(["config", "user.name", "Test"], main)
    _git(["config", "commit.gpgsign", "false"], main)
    (main / "README.md").write_text("base\n")
    _git(["add", "-A"], main)
    _git(["commit", "-m", "init"], main)

    worktree = tmp_path / "worktrees" / "fix-280"
    _git(["worktree", "add", str(worktree), "-b", "fix-280"], main)
    return main, worktree


def _real_block(reason: str) -> int:
    """Echte Gate-Blockade ueber hook_utils.block() — Exit-2-Pfad."""
    with contextlib.redirect_stderr(io.StringIO()):
        with pytest.raises(SystemExit) as exc:
            hook_utils.block(reason, hook="test_280_gate", tool="Edit",
                             command_excerpt="src/app.py")
    return int(exc.value.code or 0)


def test_worktree_session_logs_to_worktree_not_main_repo(repo_and_worktree, monkeypatch):
    """AC-1: Blockade aus dem Worktree landet im Worktree-Log, nicht im Haupt-Repo."""
    main, worktree = repo_and_worktree
    monkeypatch.chdir(worktree)

    assert _real_block("BLOCKED: AC-1 worktree probe") == 2

    wt_lines = _lines(worktree / LOG_REL)
    main_lines = _lines(main / LOG_REL)
    # #741: zusaetzlich genau eine Kopie im Haupt-Repo-Log (ueberlebt den Worktree)
    assert len(main_lines) == 1, (
        f"Worktree-Blockade gehoert seit #741 auch ins Haupt-Repo-Log: {main_lines!r}"
    )
    assert len(wt_lines) == 1, (
        f"Genau eine Event-Zeile im Worktree-Log erwartet, gefunden: {wt_lines!r}"
    )
    assert json.loads(wt_lines[0])["hook"] == "test_280_gate"


def test_main_repo_session_unchanged(repo_and_worktree, monkeypatch):
    """AC-2: Sitzung im Haupt-Repo loggt weiterhin ins Haupt-Repo."""
    main, worktree = repo_and_worktree
    monkeypatch.chdir(main)

    assert _real_block("BLOCKED: AC-2 main probe") == 2

    main_lines = _lines(main / LOG_REL)
    assert len(main_lines) == 1, (
        f"Haupt-Repo-Sitzung muss ins Haupt-Repo-Log schreiben: {main_lines!r}"
    )
    event = json.loads(main_lines[0])
    assert event["hook"] == "test_280_gate"
    assert event["reason"] == "BLOCKED: AC-2 main probe"
    assert _lines(worktree / LOG_REL) == [], "Worktree-Log darf unberuehrt bleiben"


def test_worktree_blockage_is_still_logged_not_silently_dropped(
    repo_and_worktree, monkeypatch
):
    """AC-3: Gegenprobe gegen Fail-Open — genau eine Zeile, nicht null, und
    zwar am Schreibort der Sitzung."""
    main, worktree = repo_and_worktree
    monkeypatch.chdir(worktree)

    assert _real_block("BLOCKED: AC-3 fail-open probe") == 2

    wt_lines = _lines(worktree / LOG_REL)
    main_lines = _lines(main / LOG_REL)
    assert len(wt_lines) == 1 and len(main_lines) == 1, (
        "Die Blockade muss genau einmal je Log stehen (#741), nicht verschluckt "
        f"(Worktree: {wt_lines!r}, Haupt-Repo: {main_lines!r})"
    )
    assert len(wt_lines) == 1, (
        f"Das eine Event gehoert ins Worktree-Log, gefunden: {wt_lines!r}"
    )
    assert json.loads(wt_lines[0])["reason"] == "BLOCKED: AC-3 fail-open probe"


LEAKY_SUITES = ["tests/test_sync_main_169.py", "tests/test_session_singleton_guard.py"]


def _clone_with_worktree_state(dest: Path) -> Path:
    """Lokaler Klon dieses Repos; Hooks und die geprueften Testdateien kommen
    im aktuellen Stand des Arbeitsbaums hinein (auch ungesichert)."""
    _git(["clone", "--local", "--no-hardlinks", "--quiet", str(REPO_ROOT), str(dest)], REPO_ROOT)
    shutil.copytree(REPO_ROOT / "core", dest / "core", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))
    for rel in [*LEAKY_SUITES, "tests/conftest.py"]:
        shutil.copy2(REPO_ROOT / rel, dest / rel)
    return dest


def test_previously_leaky_suites_do_not_touch_the_real_log(tmp_path):
    """AC-4 (#280), abgeschirmt in #605: die beiden vormals leckenden
    Testdateien laufen in einem lokalen Klon und hinterlassen 0 Zeilen im
    Gate-Log des Repos, in dem sie laufen. Das echte Log, in das andere
    Sitzungen schreiben, wird nicht beobachtet."""
    clone = tmp_path / "klon"
    try:
        _clone_with_worktree_state(clone)
        log = clone / LOG_REL
        before = len(_lines(log))

        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT")
               and not k.startswith("OPENSPEC_")}
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *LEAKY_SUITES],
            cwd=str(clone), env=env, capture_output=True, text=True, timeout=600,
        )

        after = len(_lines(log))
        new_lines = _lines(log)[before:]
    finally:  # #1665: Klon (rund 190 MB) nicht bis zur pytest-Aufraeumung liegen lassen
        shutil.rmtree(clone, ignore_errors=True)
    assert proc.returncode == 0, (
        "Die beiden Testdateien muessen selbst gruen laufen:\n"
        + proc.stdout[-3000:] + proc.stderr[-2000:]
    )
    assert after == before, (
        "Testlauf hat Zeilen an das Gate-Event-Log des Repos angehaengt, in dem "
        f"er lief (vorher {before}, nachher {after}):\n" + "\n".join(new_lines)
    )


# --- #295: fremdes Projekt (CLAUDE_PROJECT_DIR) bei CWD im Worktree ---

def test_foreign_project_dir_does_not_log_into_cwd_worktree(
    repo_and_worktree, tmp_path, monkeypatch
):
    """Jeder Test mit tmp_path-Projekt, der aus einem Worktree laeuft, schrieb
    bisher ins echte Worktree-Log (#295). Das Log gehoert zum Projekt."""
    main, worktree = repo_and_worktree
    other = tmp_path / "other_project"
    other.mkdir()
    monkeypatch.chdir(worktree)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(other))

    assert _real_block("BLOCKED: #295 probe") == 2

    assert _lines(worktree / LOG_REL) == []
    assert _lines(main / LOG_REL) == []
    assert len(_lines(other / LOG_REL)) == 1


def test_project_dir_main_repo_with_cwd_in_its_worktree_logs_to_worktree(
    repo_and_worktree, monkeypatch
):
    """#280 bleibt: Sitzung im Haupt-Ordner gestartet, Arbeit im eigenen Worktree."""
    main, worktree = repo_and_worktree
    monkeypatch.chdir(worktree)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(main))

    assert _real_block("BLOCKED: #280 probe") == 2

    assert len(_lines(worktree / LOG_REL)) == 1
    assert len(_lines(main / LOG_REL)) == 1  # #741: Kopie im Haupt-Repo-Log


def test_project_dir_subfolder_of_main_logs_to_worktree(repo_and_worktree, monkeypatch):
    """Pruefrunde 1 (F7): CLAUDE_PROJECT_DIR auf einen Unterordner des Haupt-Repos."""
    main, worktree = repo_and_worktree
    (main / "sub").mkdir()
    monkeypatch.chdir(worktree)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(main / "sub"))

    assert _real_block("BLOCKED: F7 probe") == 2

    assert len(_lines(worktree / LOG_REL)) == 1
    assert _lines(main / "sub" / LOG_REL) == []
