"""Selbst-Leeren nicht wegen einer Freigabe ohne Briefing blockieren (#1487), AC-1 bis AC-5.

Spec: docs/specs/fast/fix-1487-selbst-clear-autark.md

Im Auto-Modus steht ein Workflow nach dem Schreiben der Spec in `phase3_spec`, das PO-Briefing
ist noch nicht registriert. Dann schreibt Claude das Briefing (#470), der PO ist nicht dran:
Endzustand `waiting` statt `you`, Label `openspec.turn` nicht `du`, und der Stop-Hook von
`herdr_kontext.py` leert den Kontext an der Phasengrenze.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).resolve().parent
HOOKS_DIR = TESTS_DIR.parent / "core" / "hooks"
for _p in (TESTS_DIR, HOOKS_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import workflow  # noqa: E402

SPEC = "docs/specs/fast/fix-1487-x.md"
WAITING_1487 = "⏳ Läuft noch: Claude schreibt das PO-Briefing"


def _phase3(**extra) -> dict:
    data = {"name": "fix-1487-x", "workflow_type": "feature-fast",
            "current_phase": "phase3_spec", "spec_file": SPEC,
            "phase_transitions": [], "phase_log": []}
    data.update(extra)
    return data


# --- AC-1 --------------------------------------------------------------------------

def test_ac1_auto_mode_without_briefing_is_waiting_not_you():
    data = _phase3()
    assert workflow.next_step(data) == workflow.APPROVAL_STEP, "Vorbedingung: Freigabeschritt"
    state = workflow.end_state(data, auto_mode=True)
    assert state["kind"] == "waiting", state
    assert state["line"].startswith(WAITING_1487), state["line"]
    assert state["line"] == workflow.END_WAITING.format("Claude schreibt das PO-Briefing")


# --- AC-4 --------------------------------------------------------------------------

@pytest.mark.parametrize("ampel", ["yellow", "red"])
def test_ac4_auto_mode_with_registered_non_green_briefing_stays_you(ampel):
    data = _phase3(po_briefing={"file": "docs/briefings/fix-1487-x.md", "ampel": ampel,
                                "briefing_sha256": "0" * 64})
    assert workflow.awaiting_human_approval(data) is True, "Vorbedingung: echte Wartestelle"
    state = workflow.end_state(data, auto_mode=True)
    assert state["kind"] == "you", state
    assert "approved" in state["line"], state["line"]


# --- AC-5 --------------------------------------------------------------------------

def test_ac5_manual_mode_without_briefing_stays_you():
    state = workflow.end_state(_phase3(), auto_mode=False)
    assert state["kind"] == "you", state
    assert "approved" in state["line"], state["line"]


# --- AC-3 --------------------------------------------------------------------------

def _clear_caches():
    import config_loader  # noqa: PLC0415
    import hook_utils  # noqa: PLC0415
    for mod in (config_loader, hook_utils, workflow):
        for obj in list(vars(mod).values()):
            clear = getattr(obj, "cache_clear", None)
            if callable(clear):
                clear()


def test_ac3_app_turn_is_not_du_in_auto_mode_without_briefing(tmp_path, monkeypatch):
    proj = tmp_path / "proj"
    (proj / ".claude").mkdir(parents=True)
    (proj / "_home").mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.setenv("HOME", str(proj / "_home"))
    monkeypatch.setenv("OPENSPEC_AUTONOMY", "auto")
    import herdr_bridge  # noqa: PLC0415
    _clear_caches()
    try:
        assert workflow._auto_mode_flag() is True, "Vorbedingung: Auto-Modus"
        report = herdr_bridge.build_report(_phase3())
        assert report is not None
        turn = herdr_bridge._app_turn(report["tokens"])
    finally:
        monkeypatch.undo()
        _clear_caches()
    assert turn != "du", report["tokens"]


# --- AC-2 --------------------------------------------------------------------------

STAND = "Auftrag: X\nErledigt: Spec\nOffen: Briefing\nNaechster Schritt: Briefing schreiben"


def _phase3_welt(tmp_path):
    from test_feat_696_handoff_same import _set_state  # noqa: PLC0415
    from test_herdr_kontext_1178 import SID, _wf_welt  # noqa: PLC0415
    welt, proj, env = _wf_welt(tmp_path)
    _set_state(proj, current_phase="phase3_spec", spec_file=SPEC,
               workflow_type="feature-fast", red_test_done=False)
    welt.usage(SID)
    hooks = proj / ".claude" / "hooks"
    res = subprocess.run([sys.executable, str(hooks / "herdr_kontext.py"), "stand"],
                         input=STAND, capture_output=True, text=True, env=env, cwd=str(proj),
                         timeout=60)
    assert res.returncode == 0, res.stderr
    assert welt.stand_pfad().exists(), "Vorbedingung: gesicherter Stand"
    return welt, proj, env


def _stop(welt, proj, env, message):
    from test_herdr_kontext_1178 import stop_payload  # noqa: PLC0415
    hooks = proj / ".claude" / "hooks"
    return subprocess.run([sys.executable, str(hooks / "herdr_kontext.py"), "stop"],
                          input=json.dumps(stop_payload(welt, message=message)),
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)


def test_ac2_stop_hook_clears_in_auto_mode_without_briefing(tmp_path):
    from test_herdr_kontext_1178 import CLEAR_KEYS, ENTER_KEYS, _block  # noqa: PLC0415
    welt, proj, env = _phase3_welt(tmp_path)
    res = _stop(welt, proj, env, "Spec geschrieben.\n\n⏳ Läuft noch: Claude schreibt das Briefing")
    assert res.returncode == 0, res.stderr
    assert _block(res) is None, res.stdout
    assert "Sitzung wartet auf den PO" not in welt.log_text(), welt.log_text()
    args = welt.hc_args()
    assert CLEAR_KEYS in args and args.count(ENTER_KEYS) == 1, (args, welt.log_text())


def test_ac2_du_line_still_holds_the_clear(tmp_path):
    """Was sich nicht aendern darf: eine „❗ Du:“-Zeile haelt das Leeren weiter auf."""
    welt, proj, env = _phase3_welt(tmp_path)
    res = _stop(welt, proj, env, "Spec fertig.\n\n❗ Du: approved — Freigabe der Spec")
    assert res.returncode == 0, res.stderr
    assert welt.tasten() == [], welt.hc_args()
    assert "Sitzung wartet auf den PO" in welt.log_text(), welt.log_text()
