"""`step_override`: Ausweg im Footer-Gate (Issue #514, Teil 5).

Spec: docs/specs/feat-514-reconcile-phase-skip.md (AC-14 bis AC-17).

Vertraege, die diese Tests festlegen:
- `next_step()` beachtet am Anfang `step_override` ({step, phase}), aber nur,
  wenn `phase == current_phase` und `step` ein Workflow-Befehl ist; sonst gilt
  der Normalschritt. `expected_footer_command` und footer_gate.py folgen
  automatisch (eine Quelle, #234).
- `record_transition` entfernt `step_override` bei jedem Phasenwechsel.
- `step_override`, `phase_skips`, `reconcile_result` sind per `set-field`
  gesperrt (gesetzt nur von `reconcile --apply` bzw. `phase-skip`).

AC-15 enthaelt eine Positiv-Kontrolle (gueltiger Override greift), damit der
Test nicht vakuum-gruen ist, solange `next_step` den Override noch ignoriert.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
FOOTER_GATE = HOOKS_DIR / "footer_gate.py"

WF_NAME = "feat-514-override-wf"
PROMPT_ID = "51451451-2222-3333-4444-555555555555"
VALID_OVERRIDE = {"step": "/50-implement", "phase": "phase5_tdd_red"}


# --- Helpers ---------------------------------------------------------------

def _workflow_mod():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _data(phase: str = "phase5_tdd_red", **fields) -> dict:
    data = {"name": WF_NAME, "workflow_type": "feature", "current_phase": phase,
            "issue_number": "514"}
    data.update(fields)
    return data


def _project(root: Path, **fields) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / "_home").mkdir()
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    data = _data(**fields)
    data.setdefault("phase_transitions", [])
    data.setdefault("phase_log", [])
    (wf_dir / f"{WF_NAME}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(WF_NAME)
    return proj


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env["HOME"] = str(proj / "_home")
    bindir = proj / "_bin"
    bindir.mkdir(exist_ok=True)
    py = bindir / "python3"
    if not py.exists():
        py.symlink_to(sys.executable)
    env["PATH"] = str(bindir)
    return env


def _cli(proj: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_env(proj), cwd=str(proj), timeout=60)


def _state_file(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF_NAME}.json"


def _message(command: str) -> str:
    return (
        "Phase 5 (TDD RED): die Tests sind im Hauptzweig schon gruen.\n\n"
        f"❗ Du: `{command}` — der naechste Pflicht-Schritt\n"
        "⚙ /40-tdd-red · agent-os-openspec 4.31.0"
    )


def _footer_gate(proj: Path, message: str) -> subprocess.CompletedProcess:
    payload = json.dumps({
        "session_id": "sess-514", "hook_event_name": "Stop", "cwd": str(proj),
        "last_assistant_message": message, "prompt_id": PROMPT_ID,
    })
    env = dict(os.environ)
    env.pop("OPENSPEC_FRAMEWORK", None)
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env["HOME"] = str(proj / "_home")
    return subprocess.run([sys.executable, str(FOOTER_GATE)], input=payload,
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)


# --- AC-14 ------------------------------------------------------------------

def test_footer_gate_uses_step_override(tmp_path):
    wf = _workflow_mod()
    data = _data(step_override=dict(VALID_OVERRIDE))
    assert wf.next_step(data) == "/50-implement"
    assert wf.expected_footer_command(data) == "/50-implement #514"

    # Footer-Gate (Stop-Hook): Override-Befehl wird akzeptiert ...
    proj = _project(tmp_path / "ok", step_override=dict(VALID_OVERRIDE))
    res = _footer_gate(proj, _message("/50-implement #514"))
    assert res.returncode == 0, f"stderr={res.stderr!r}"

    # ... der Normalschritt dagegen blockiert
    proj = _project(tmp_path / "normal", step_override=dict(VALID_OVERRIDE))
    res = _footer_gate(proj, _message("/40-tdd-red #514"))
    assert res.returncode == 2, f"Exit 2 erwartet, war {res.returncode}. stderr={res.stderr!r}"
    assert "/50-implement" in res.stderr


# --- AC-15 ------------------------------------------------------------------

def test_step_override_ignored_when_phase_or_command_invalid():
    wf = _workflow_mod()
    # Positiv-Kontrolle: gueltiger Override greift
    assert wf.next_step(_data(step_override=dict(VALID_OVERRIDE))) == "/50-implement"

    # falsche Phase -> Normalschritt
    wrong_phase = {"step": "/50-implement", "phase": "phase4_approved"}
    assert wf.next_step(_data(step_override=wrong_phase)) == "/40-tdd-red"
    assert wf.expected_footer_command(_data(step_override=wrong_phase)) == "/40-tdd-red #514"

    # kein Workflow-Befehl -> Normalschritt
    for bad_step in ("/hack-the-gate", "rm -rf /", "", None, 42,
                     "/50-implement; echo x"):
        ov = {"step": bad_step, "phase": "phase5_tdd_red"}
        assert wf.next_step(_data(step_override=ov)) == "/40-tdd-red", bad_step

    # kaputte Override-Formen -> Normalschritt, keine Ausnahme
    for broken in ("/50-implement", ["/50-implement"], {"step": "/50-implement"}, 7):
        assert wf.next_step(_data(step_override=broken)) == "/40-tdd-red", broken


# --- AC-16 ------------------------------------------------------------------

def test_step_override_expires_on_transition(tmp_path):
    wf = _workflow_mod()
    for target, trigger in (("phase6_implement", "command"),
                            ("phase6_implement", "phase-skip"),
                            ("phase6_implement", "phase_listener"),
                            ("phase4_approved", "auto")):
        data = _data(step_override=dict(VALID_OVERRIDE), phase_transitions=[],
                     phase_log=[])
        wf.record_transition(data, target, trigger)
        assert "step_override" not in data, (target, trigger)

    # CLI-Weg `workflow.py phase` (Ruecksprung, ohne Vorwaerts-Gates)
    proj = _project(tmp_path, step_override=dict(VALID_OVERRIDE))
    res = _cli(proj, "phase", "phase4_approved")
    assert res.returncode == 0, res.stdout + res.stderr
    state = json.loads(_state_file(proj).read_text())
    assert state["current_phase"] == "phase4_approved"
    assert "step_override" not in state, state


# --- AC-17 ------------------------------------------------------------------

def test_protected_fields_reject_set_field(tmp_path):
    proj = _project(tmp_path)
    values = {
        "step_override": json.dumps(VALID_OVERRIDE),
        "phase_skips": json.dumps([{"phase": "phase5_tdd_red", "reason": "x" * 20}]),
        "reconcile_result": json.dumps({"spec_in_main": "ja"}),
    }
    for field, value in values.items():
        before = _state_file(proj).read_text()
        res = _cli(proj, "set-field", field, value)
        assert res.returncode == 1, f"{field}: Exit 1 erwartet, war {res.returncode}"
        assert _state_file(proj).read_text() == before, f"{field}: State geaendert"
        assert field not in json.loads(_state_file(proj).read_text())
