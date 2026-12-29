"""Vermerk `handoff_same` wird bei jedem Phasenwechsel verworfen (Issue #700).

Spec: docs/specs/fix-700-handoff-same-reset.md (AC-1 bis AC-5).

Fehlerbild: `handoff --same --start` meldete nach einem Ruecksprung
phase6_implement -> phase6b_adversary -> phase6_implement `STARTED=already`, weil der
Vermerk `handoff_same = {phase, next, at}` aus dem ersten Besuch der Phase noch im
State stand. Erwartung: `record_transition` (einziger Wechselpfad, #111) und
`cmd_complete` entfernen den Vermerk wie `waiting_on` (#550).

Kein Netz: Fake-herdr und Fake-`claude` aus den Helfern von #694/#696; workflow.py laeuft
als Subprozess aus einer Hook-Kopie im tmp-Projekt (cwd = tmp-Projekt).
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import HOOKS_DIR, REPO_ROOT, WF, _kv, _parse  # noqa: E402
from test_handoff_tab_694 import _fake  # noqa: E402
from test_feat_696_handoff_same import (  # noqa: E402
    NEXT, STATE_RED_DONE, _app, _app_env, _full_env, _same, _set_state, _state, _state_file,
    _wf_project,
)
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

NEXT_PHASE6 = "/50-implement #547"
AT = "2026-11-26T09:00:00Z"

# Felder, mit denen die Vorwaertswechsel bis phase6b_adversary nicht vom Gate geblockt
# werden: Kontext, freigegebene Spec (Datei fehlt -> ADR-/Briefing-Gate lenient), RED fertig.
GATE_OK = {"context_file": "docs/context/feat-547-x.md",
           "spec_file": "docs/specs/feat-547-x.md", "spec_approved": True,
           "red_test_done": True}


def _wf(proj: Path, *args: str, env: dict):
    return subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"),
                           *args], capture_output=True, text=True, env=env, cwd=str(proj),
                          timeout=60)


def _phase(proj: Path, target: str, env: dict) -> None:
    res = _wf(proj, "phase", target, env=env)
    assert res.returncode == 0, (target, res.stdout, res.stderr)
    assert _state(proj)["current_phase"] == target, _state(proj)


# --- AC-1 -------------------------------------------------------------------


# --- AC-2 -------------------------------------------------------------------


# --- AC-3 -------------------------------------------------------------------

def test_second_start_without_phase_change_stays_already(tmp_path):
    """AC-3: ohne Phasenwechsel zweimal starten -> zweites Mal already, nur ein Start."""
    app = _app(tmp_path / "p")
    proj = app.proj
    env = _app_env(app)
    first = _same(proj, "--start", env=env)
    lines, _ = _parse(first.stdout)
    assert _kv(lines, "STARTED") == "yes", (first.stdout, first.stderr)
    assert _kv(lines, "NEXT") == NEXT, first.stdout
    note = _state(proj).get("handoff_same")
    assert isinstance(note, dict) and note.get("phase") == "phase5_tdd_red", _state(proj)

    second = _same(proj, "--start", env=env)
    assert second.returncode == 0, (second.stdout, second.stderr)
    assert _kv(_parse(second.stdout)[0], "STARTED") == "already", second.stdout
    assert len(app.starts()) == 1, app.calls()
    assert _state(proj).get("handoff_same") == note


# --- AC-4 -------------------------------------------------------------------


# --- AC-5 -------------------------------------------------------------------

def test_changelog_and_version_consistent():
    """AC-5: CHANGELOG nennt #700 (#817: Versionen prueft zentral
    tests/test_readme_version_195.py)."""
    assert_changelog_mentions(700)
