"""Übergabe startet nie eine zweite Nachfolgerin (Issue #815).

Spec: docs/specs/fast/fix-815-doppelte-nachfolge.md (AC-1 bis AC-4).

`workflow._handoff_same_start` wird im Prozess aufgerufen; `herdr_bridge.start_session`
ist gemockt (zaehlt Aufrufe), die eigene Pane kommt aus `_handoff_own_pane`, der
Workflow-State liegt in tmp_path. Kein Netz, kein herdr.

Nachstellung fix-808: Pane w65:p1 hat uebergeben (steht in `handed_over_panes`), der
Phasenwechsel hat den Vermerk `handoff_same` verworfen, ein zweites
`handoff --same --start` startete w67:p1.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))
import herdr_bridge  # noqa: E402
import workflow  # noqa: E402

NAME = "fix-808-dev-folgelaeufe"
NEXT = "/50-implement #808"
OLD = "w65:p1"      # hat bereits uebergeben
SUCC = "w66:p1"     # gestartete Nachfolgerin
NEW = "w67:p1"      # zweite Nachfolgerin (darf nie entstehen)


@pytest.fixture
def env(tmp_path, monkeypatch):
    path = tmp_path / f"{NAME}.json"
    calls: list = []

    def fake_start(prompt, cwd, label, **kw):
        calls.append(label)
        info = kw.get("info")
        if isinstance(info, dict):
            info["pane"] = NEW
        return True, ""

    monkeypatch.setattr(workflow, "_workflow_file", lambda name: path)
    monkeypatch.setattr(workflow, "_worktree_toplevel", lambda: str(tmp_path))
    monkeypatch.setattr(herdr_bridge, "start_session", fake_start)

    def setup(pane, **state):
        data = {"current_phase": "phase5_tdd_red", "issue_number": 808, **state}
        path.write_text(json.dumps(data))
        monkeypatch.setattr(workflow, "_handoff_own_pane", lambda: pane)
        return data

    return setup, calls, path


def test_handed_over_pane_after_phase_change_gets_already(env):
    """AC-1: Pane in handed_over_panes, Vermerk durch Phasenwechsel verworfen -> already."""
    setup, calls, _ = env
    data = setup(OLD, handed_over_panes=[OLD])
    started, reason = workflow._handoff_same_start(NAME, data, NEXT, "prompt")
    assert (started, reason) == ("already", ""), (started, reason)
    assert calls == [], ("zweite Nachfolgerin gestartet", calls)


def test_first_handoff_starts(env):
    """AC-2: Pane nicht in handed_over_panes, kein Vermerk -> Start (yes)."""
    setup, calls, path = env
    data = setup(OLD, handed_over_panes=["w1:p1"])
    started, _ = workflow._handoff_same_start(NAME, data, NEXT, "prompt")
    assert started == "yes"
    assert len(calls) == 1, calls
    assert OLD in json.loads(path.read_text())["handed_over_panes"]


def test_successor_may_hand_over_again(env):
    """AC-3: Nachfolgerin (Pane = to) mit passendem Vermerk darf starten (#774)."""
    setup, calls, _ = env
    note = {"phase": "phase5_tdd_red", "next": NEXT, "at": "2026-12-08T10:00:00Z",
            "pane": OLD, "to": SUCC}
    data = setup(SUCC, handoff_same=note, handed_over_panes=[OLD])
    started, _ = workflow._handoff_same_start(NAME, data, NEXT, "prompt")
    assert started == "yes"
    assert len(calls) == 1, calls


def test_without_pane_unchanged(env):
    """AC-4: ohne Herdr-Pane (Cloud/Terminal) -> Start wird aufgerufen wie bisher."""
    setup, calls, _ = env
    data = setup(None, handed_over_panes=[OLD])
    started, _ = workflow._handoff_same_start(NAME, data, NEXT, "prompt")
    assert started == "yes"
    assert len(calls) == 1, calls
