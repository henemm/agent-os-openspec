"""Rückbau #1712, Teil 4g: Register und Bridge lesen keinen Workflow-State mehr.

- Register: Altfelder `workflow`, `phase`, `issue_claim_workflow` verschwinden beim
  nächsten Schreiben; ein geclaimtes Issue bleibt stehen, auch wenn ein Altfeld
  `workflow` danebensteht.
- Bridge: ein Workflow-State mit `handed_over_panes` belegt eine Übergabe NICHT mehr;
  Startumgebung und Auftrag (`handoff.pane`) belegen sie weiter.
"""

import importlib
import json
import sys
from pathlib import Path

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS))


def _guard():
    return importlib.import_module("session_singleton_guard")


def _bridge():
    return importlib.import_module("herdr_bridge")


def test_register_altfelder_verschwinden_claim_bleibt(tmp_path, monkeypatch):
    ssg = _guard()
    monkeypatch.setattr(ssg, "_context_fields", lambda cwd: {"worktree": "wt-1"})
    entry = {"session_id": "s1", "workflow": "login-neu", "phase": "phase6_implement",
             "issue": "77", "issue_source": "claim", "issue_claim_workflow": "login-neu"}
    ssg._apply_context_fields(entry, str(tmp_path))
    assert entry.get("issue") == "77"
    assert entry.get("issue_source") == "claim"
    assert entry.get("worktree") == "wt-1"
    for alt in ("workflow", "phase", "issue_claim_workflow"):
        assert alt not in entry, (alt, entry)


def test_register_kontextfelder_ohne_workflow(tmp_path, monkeypatch):
    ssg = _guard()
    wf = tmp_path / ".claude" / "workflows"
    wf.mkdir(parents=True)
    (wf / "login-neu.json").write_text(json.dumps(
        {"name": "login-neu", "current_phase": "phase1_context", "issue_number": "77"}))
    (tmp_path / ".claude" / "active_workflow").write_text("login-neu")
    monkeypatch.setattr(ssg, "find_project_root", lambda: tmp_path, raising=False)
    fields = ssg._context_fields(str(tmp_path))
    assert not {"workflow", "phase", "issue"} & set(fields), fields


def _bridge_in(tmp_path, monkeypatch):
    hb = _bridge()
    hu = importlib.import_module("hook_utils")
    monkeypatch.setattr(hu, "find_project_root", lambda: tmp_path)
    monkeypatch.delenv(hb.HANDOFF_ENV, raising=False)
    return hb


def test_bridge_workflow_state_belegt_nicht_mehr(tmp_path, monkeypatch):
    hb = _bridge_in(tmp_path, monkeypatch)
    wf = tmp_path / ".claude" / "workflows"
    wf.mkdir(parents=True)
    (wf / "x.json").write_text(json.dumps({"name": "x", "handed_over_panes": ["t9"]}))
    (tmp_path / ".claude" / "active_workflow").write_text("x")
    assert hb._hc_marker_for("t9") is False


def test_bridge_auftrag_und_env_belegen_weiter(tmp_path, monkeypatch):
    hb = _bridge_in(tmp_path, monkeypatch)
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "auftrag.json").write_text(json.dumps({"handoff": {"pane": "t7"}}))
    assert hb._hc_marker_for("t7") is True
    assert hb._hc_marker_for("t8") is False
    monkeypatch.setenv(hb.HANDOFF_ENV, "t8")
    assert hb._hc_marker_for("t8") is True
