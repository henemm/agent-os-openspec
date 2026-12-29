"""#1586: Fortsetzung nach dem Leeren setzt in der Arbeitskopie des Workflows fort."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

import workflow  # noqa: E402

WT = "/x/proj/.claude/worktrees/issue-9"


def _patch(monkeypatch, wt):
    monkeypatch.setattr(workflow, "read_active_workflow_fast", lambda: ("wf9", {"issue": 9}))
    monkeypatch.setattr(workflow, "expected_footer_command", lambda d: "/50-implement")
    monkeypatch.setattr(workflow, "workflow_issue_number", lambda d: 9)
    monkeypatch.setattr(workflow, "_handoff_same_auftrag", lambda: None)
    monkeypatch.setattr(workflow, "_clear_worktree_path", lambda: wt)


def test_prompt_nennt_worktree_pfad_als_erster_schritt(monkeypatch):
    _patch(monkeypatch, WT)
    text = workflow.handoff_clear_prompt()
    assert "EnterWorktree" in text and WT in text
    assert text.index(WT) < text.index("Lies den Stand am Issue #9")
    assert text.index("1. ") < text.index(WT) < text.index("2. ")


def test_ohne_worktree_unveraendert(monkeypatch):
    _patch(monkeypatch, None)
    text = workflow.handoff_clear_prompt()
    assert "EnterWorktree" not in text
    assert "1. Lies den Stand am Issue #9" in text
    assert "waiting --clear" not in text and "workflow.py resume" not in text
