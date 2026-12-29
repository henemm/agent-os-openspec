"""Tests für spec: Resolve Execution Context Consolidation.

Deckt Test-Plan-Punkte 1-4 und 9 aus
docs/specs/resolve-execution-context-consolidation.md ab.

Kernaussage: `workflow.py` löst den aktiven Workflow-Namen NICHT mehr über eigene
duplizierte Logik auf, sondern delegiert an `hook_utils.resolve_active_workflow()`.
Dadurch verschwindet der Live-Bug (Issue #13): worktree-lokale
`.claude/active_workflow`-Datei zeigt auf Workflow A, aber die (veraltete)
`OPENSPEC_ACTIVE_WORKFLOW`-Env-Var zeigt auf Workflow B → früher FATAL, jetzt
wird Workflow A verwendet.

Diese Tests laufen in-process und mocken die Auflösungs-Kontext-Funktionen
(`find_project_root`, `_find_worktree_root`, `_worktree_root_if_any`), damit sie
hermetisch vom echten Worktree-Zustand der Testsession sind.
"""

import json
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import hook_utils  # noqa: E402


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _write_workflow(root: Path, name: str) -> None:
    """Lege eine gültige workflows/<name>.json unter root/.claude/ ab."""
    wf_dir = root / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / f"{name}.json").write_text(
        json.dumps(
            {
                "name": name,
                "workflow_type": "feature",
                "current_phase": "phase1_context",
            }
        )
    )


def _bind_context(monkeypatch, tmp_path: Path, worktree: "Path | None") -> None:
    """Verankere alle Auflösungs-Kontext-Funktionen deterministisch auf tmp_path.

    Seit #1712 (Teil 4f) liest workflow.py keinen Workflow mehr; geprueft wird nur
    noch `hook_utils.resolve_active_workflow()`.
    """
    monkeypatch.setattr(hook_utils, "find_project_root", lambda: tmp_path)
    monkeypatch.setattr(hook_utils, "_find_worktree_root", lambda: worktree)


# --------------------------------------------------------------------------
# Test 1: Live-Bug-Regression (Issue #13)
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# Test 2: Env als dritte Priorität (kein Worktree)
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# Test 3: Kein Workflow auflösbar → FATAL + sys.exit(1)
# --------------------------------------------------------------------------


# --------------------------------------------------------------------------
# Test 4: read_active_workflow_fast() non-fatal → None
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Test 9: Regressionsfreiheit — Konsumenten-Signatur bleibt stabil (AC-6)
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Fix #58: Worktree ignoriert die eingefrorene OPENSPEC_ACTIVE_WORKFLOW-Env-Var
#
# Kernaussage: In einer Worktree-Session ist die bei Session-Start eingefrorene
# Env-Var KEINE gültige Auflösungsquelle mehr. Da alle Workflow-JSONs im geteilten
# Hauptrepo liegen, würde ein fremder Workflow-Name aus einer parallelen Session
# sonst die schwache "Datei existiert irgendwo"-Prüfung bestehen und die eigene
# Session kapern (Issue #58). Worktree-lokale Quellen (Datei > settings) bleiben
# maßgeblich; der Main-Repo-Zweig bleibt unverändert (Env dort weiterhin Prio 3).
# --------------------------------------------------------------------------

def test_5_worktree_ignores_foreign_env(monkeypatch, tmp_path):
    """AC-1/EB-1: Worktree, Env→fremder existierender Workflow, keine Datei/Settings → none."""
    _write_workflow(tmp_path, "foreign-wf")  # existiert im geteilten Hauptrepo
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", "foreign-wf")
    _bind_context(monkeypatch, tmp_path, worktree=tmp_path)

    name, source = hook_utils.resolve_active_workflow()

    assert (name, source) == ("", "none")


def test_6_worktree_file_beats_env(monkeypatch, tmp_path):
    """AC-2/EB-2: Worktree-Datei (A) gewinnt gegen existierende Env (B)."""
    _write_workflow(tmp_path, "workflow-a")
    _write_workflow(tmp_path, "workflow-b")
    (tmp_path / ".claude" / "active_workflow").write_text("workflow-a")
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", "workflow-b")
    _bind_context(monkeypatch, tmp_path, worktree=tmp_path)

    name, source = hook_utils.resolve_active_workflow()

    assert (name, source) == ("workflow-a", "file")


def test_7_worktree_settings_beats_env(monkeypatch, tmp_path):
    """AC-3/EB-3: Worktree-settings.local.json (C) gewinnt gegen existierende Env (B)."""
    _write_workflow(tmp_path, "workflow-c")
    _write_workflow(tmp_path, "workflow-b")
    claude_dir = tmp_path / ".claude"
    claude_dir.mkdir(parents=True, exist_ok=True)
    (claude_dir / "settings.local.json").write_text(
        json.dumps({"env": {"OPENSPEC_ACTIVE_WORKFLOW": "workflow-c"}})
    )
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", "workflow-b")
    _bind_context(monkeypatch, tmp_path, worktree=tmp_path)

    name, source = hook_utils.resolve_active_workflow()

    assert (name, source) == ("workflow-c", "settings")


def test_8_mainrepo_env_still_resolves(monkeypatch, tmp_path):
    """AC-4/EB-4: Main-Repo (kein Worktree) — Env bleibt gültige Prio-3-Quelle (Regression)."""
    _write_workflow(tmp_path, "workflow-env")
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", "workflow-env")
    _bind_context(monkeypatch, tmp_path, worktree=None)

    name, source = hook_utils.resolve_active_workflow()

    assert (name, source) == ("workflow-env", "env")
