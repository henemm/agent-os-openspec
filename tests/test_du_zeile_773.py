"""Keine „❗ Du: /NN-…“-Zeile, wenn die Sitzung den Schritt selbst ausfuehrt (#773).

Spec: docs/specs/fast/fix-773-du-zeile.md (AC-1 bis AC-4).

Vertrag: `workflow.end_state(data, auto_mode=True)` liefert fuer offene Phasen
(vor 8) mit Slash-Schritt (ausser `/00-intake`) Art `waiting` mit
„⏳ Läuft noch: Claude führt /NN-… selbst aus. Du musst nichts tun, ich melde mich.“
Freigabe-Schritt (`approved`) und `/00-intake` bleiben ❗; `/00-intake` ist seit #1072
eine Frage ohne Befehl. Ohne `auto_mode` bleibt alles wie bisher. `render_plan(..., queue={"auto_mode": True})` zeigt
dieselbe Schlusszeile.

workflow.py wird erst im Testkoerper importiert.
"""

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

WF = "fix-773-du-zeile-demo"
WAIT_PREFIX = "⏳ Läuft noch: Claude führt "
WAIT_TAIL = " selbst aus. Du musst nichts tun, ich melde mich."

# Phasen vor 8 mit Slash-Schritt (ausser /00-intake) und dem erwarteten Befehl
SLASH_PHASES = {
    "phase1_context": "/10-context",
    "phase2_analyse": "/20-analyse",
    "phase3_spec": "/30-write-spec",   # ohne spec_file: Spec schreiben
    "phase4_approved": "/40-tdd-red",
    "phase5_tdd_red": "/40-tdd-red",
    "phase6_implement": "/50-implement",
    "phase6b_adversary": "/50-implement",
    "phase7_validate": "/60-validate",
}


def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _data(phase: str, wtype: str = "feature", **fields) -> dict:
    data = {"name": WF, "workflow_type": wtype, "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


# --- AC-1 -------------------------------------------------------------------

def test_auto_mode_open_slash_step_is_waiting():
    wf = _wf()
    for phase, step in SLASH_PHASES.items():
        es = wf.end_state(_data(phase), auto_mode=True)
        assert es["kind"] == "waiting", (phase, es)
        assert "Du:" not in es["line"], (phase, es)
        assert es["line"].startswith(WAIT_PREFIX + step), (phase, es)
        assert es["line"].endswith(WAIT_TAIL), (phase, es)


# --- AC-2 -------------------------------------------------------------------

def test_manual_mode_unchanged_you():
    wf = _wf()
    for phase, step in SLASH_PHASES.items():
        for kwargs in ({}, {"auto_mode": False}):
            es = wf.end_state(_data(phase), **kwargs)
            assert es["kind"] == "you", (phase, kwargs, es)
            assert es["line"].startswith(f"❗ Du: {step}"), (phase, kwargs, es)
            assert (es.get("cmd") or "").startswith(step), (phase, kwargs, es)


# --- AC-3 -------------------------------------------------------------------

def test_auto_mode_approval_and_intake_stay_you():
    wf = _wf()
    # Freigabe-Schritt: phase3_spec mit fertiger Spec, registriertes Briefing ohne gruene
    # Ampel (#1487: ohne Briefing schreibt es Claude, dann ⏳ statt ❗)
    approval = wf.end_state(_data("phase3_spec", spec_file="docs/specs/x.md",
                                  po_briefing={"file": "docs/briefings/x.md", "ampel": "red"}),
                            auto_mode=True)
    assert approval["kind"] == "you", approval
    assert approval["line"].startswith("❗ Du: "), approval
    assert "approved" in approval["line"], approval

    intake = wf.end_state(_data("phase0_idle"), auto_mode=True)
    assert intake["kind"] == "you", intake
    # #1072: Frage ohne Befehl (die Nummer 773 stammt aus dem Workflow-Namen)
    assert intake["line"] == ("❗ Du: Soll ich #773 jetzt angehen? — "
                              "die Aufgabe muss zuerst eingeordnet werden"), intake
    assert intake["cmd"] is None, intake


# --- AC-4 -------------------------------------------------------------------

def test_render_plan_auto_mode_tail_is_waiting():
    wf = _wf()
    for phase, step in SLASH_PHASES.items():
        data = _data(phase)
        out = wf.render_plan(data, queue={"auto_mode": True})
        tail = out.splitlines()[-1]
        assert tail.startswith(WAIT_PREFIX + step), (phase, out)
        assert tail.endswith(WAIT_TAIL), (phase, out)
        assert "Du:" not in tail, (phase, out)
        assert tail == wf.end_state(data, auto_mode=True)["line"], (phase, out)
