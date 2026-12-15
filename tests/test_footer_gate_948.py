"""Footer-Gate: „✅ Erledigt“ vor Phase 8 beanstanden (Issue #948).

Spec: docs/specs/fast/footer-erledigt-vor-phase8.md (AC-1 bis AC-5).

Eine Antwort darf die Fusszeile „✅ Erledigt …“ nur tragen, wenn der Workflow
in `phase8_complete` steht oder archiviert ist. Vorher gilt die Zeile aus
`workflow.end_state` (FOOTER von `workflow.py endstate`). Der Stop-Hook
`core/hooks/footer_gate.py` blockt dann per Exit 2 und nennt diese Zeile.
Alle Ausweichfaelle bleiben fail-open (Exit 0), wie bei der „❗ Du“-Pruefung.

Nur erfundene Daten: Workflow `fix-948-beispiel`.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
COMMANDS_DIR = REPO_ROOT / "core" / "commands"
sys.path.insert(0, str(HOOKS_DIR))

import workflow  # noqa: E402

FOOTER_GATE = HOOKS_DIR / "footer_gate.py"

WF_NAME = "fix-948-beispiel"
PROMPT_ID = "99999999-8888-7777-6666-555555555555"
DONE_LINE = ("✅ Erledigt: #948 ist fertig. Du kannst /clear ausführen und das "
             "nächste Issue starten.")


# --- Helpers ---------------------------------------------------------------

def _wf_data(phase: str) -> dict:
    return {"name": WF_NAME, "workflow_type": "feature", "current_phase": phase}


def _project(tmp_path: Path, *, phase: str = "phase6_implement",
             corrupt: bool = False, active: bool = True,
             archived: bool = False) -> Path:
    """Main-Repo (.git als Verzeichnis) mit einem erfundenen Workflow."""
    (tmp_path / ".git").mkdir(exist_ok=True)
    wf_dir = tmp_path / ".claude" / "workflows"
    if archived:
        wf_dir = wf_dir / "_archive"
    wf_dir.mkdir(parents=True, exist_ok=True)
    wf_file = wf_dir / f"{WF_NAME}.json"
    if corrupt:
        wf_file.write_text('{"name": "fix-948-beispiel", "current_phase"')
    else:
        wf_file.write_text(json.dumps(_wf_data(phase)))
    if active:
        (tmp_path / ".claude" / "active_workflow").write_text(WF_NAME)
    return tmp_path


def _message(footer: str = DONE_LINE) -> str:
    """Abschlussnachricht mit Fusszeile und nachfolgender ⚙-Zeile."""
    return (
        "Phase abgeschlossen.\n\n"
        "**Gesichert auf der Platte:** Testdatei liegt im Repo.\n\n"
        f"{footer}\n"
        "⚙ /50-implement · agent-os-openspec 0.0.0"
    )


def _run_hook(project: Path, message: "str | None" = None, *,
              prompt_id: "str | None" = PROMPT_ID,
              active_env: "str | None" = WF_NAME,
              raw_payload: "str | None" = None) -> subprocess.CompletedProcess:
    """Startet footer_gate.py als Subprozess, so wie Claude Code es tut."""
    if raw_payload is None:
        payload = {
            "session_id": "sess-948",
            "hook_event_name": "Stop",
            "cwd": str(project),
            "last_assistant_message": message,
        }
        if prompt_id is not None:
            payload["prompt_id"] = prompt_id
        raw_payload = json.dumps(payload)
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env.pop("OPENSPEC_FRAMEWORK", None)
    if active_env:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = active_env
    else:
        env.pop("OPENSPEC_ACTIVE_WORKFLOW", None)
    return subprocess.run(
        [sys.executable, str(FOOTER_GATE)],
        input=raw_payload, capture_output=True, text=True, env=env,
        cwd=str(project),
    )


# --- AC-1: ✅ vor Phase 8 blockiert ----------------------------------------

@pytest.mark.parametrize("phase", ["phase3_spec", "phase6_implement",
                                   "phase7_validate"])
def test_done_line_before_phase8_blocks_with_endstate_line(tmp_path, phase):
    """AC-1: ✅ Erledigt in Phase 3/6/7 -> Exit 2, Meldung nennt end_state-Zeile."""
    project = _project(tmp_path, phase=phase)
    result = _run_hook(project, _message())
    assert result.returncode == 2, (
        f"AC-1: ✅ Erledigt in {phase} muss blocken (Exit 2), war "
        f"{result.returncode}. stderr={result.stderr!r}"
    )
    expected = workflow.end_state(_wf_data(phase))["line"]
    assert expected in result.stderr, (
        f"AC-1: Meldung muss die end_state-Zeile {expected!r} nennen. "
        f"stderr={result.stderr!r}"
    )


def test_correct_du_line_plus_done_line_still_blocks(tmp_path):
    """AC-1 (F001): korrekte ❗ Du-Zeile verhindert die ✅-Pruefung nicht."""
    project = _project(tmp_path, phase="phase6_implement")
    message = ("Phase abgeschlossen.\n\n❗ Du: `/50-implement #1` — weiter\n"
               f"{DONE_LINE}\n")
    result = _run_hook(project, message)
    assert result.returncode == 2, f"stderr={result.stderr!r}"
    expected = workflow.end_state(_wf_data("phase6_implement"))["line"]
    assert expected in result.stderr


def test_done_line_with_variation_selector_blocks(tmp_path):
    """AC-1 (F002): „✅\ufe0f Erledigt" (mit Variation Selector) blockt ebenso."""
    project = _project(tmp_path, phase="phase6_implement")
    result = _run_hook(project, _message(DONE_LINE.replace("✅", "✅\ufe0f", 1)))
    assert result.returncode == 2, f"stderr={result.stderr!r}"


# --- AC-2: Phase 8, archiviert, kein Workflow -> still ----------------------

def test_done_line_in_phase8_exits_zero(tmp_path):
    """AC-2: phase8_complete -> Exit 0."""
    project = _project(tmp_path, phase="phase8_complete")
    result = _run_hook(project, _message())
    assert result.returncode == 0, f"stderr={result.stderr!r}"
    assert result.stderr == "", f"Hook muss still bleiben: {result.stderr!r}"


def test_done_line_archived_workflow_exits_zero(tmp_path):
    """AC-2: archivierter Workflow -> Exit 0."""
    project = _project(tmp_path, phase="phase8_complete", archived=True)
    result = _run_hook(project, _message())
    assert result.returncode == 0, f"stderr={result.stderr!r}"


def test_done_line_without_workflow_exits_zero(tmp_path):
    """AC-2: kein aktiver Workflow -> Exit 0."""
    project = _project(tmp_path, phase="phase6_implement", active=False)
    result = _run_hook(project, _message(), active_env=None)
    assert result.returncode == 0, f"stderr={result.stderr!r}"


# --- AC-3: Schleifenschutz --------------------------------------------------

def test_second_run_same_turn_exits_zero(tmp_path):
    """AC-3: gleiche prompt_id -> erster Lauf Exit 2, zweiter Exit 0."""
    project = _project(tmp_path, phase="phase6_implement")
    first = _run_hook(project, _message())
    assert first.returncode == 2, (
        f"AC-3: erster Lauf muss blocken, war {first.returncode}. "
        f"stderr={first.stderr!r}"
    )
    second = _run_hook(project, _message())
    assert second.returncode == 0, (
        f"AC-3: zweiter Lauf desselben Turns muss durchlassen, war "
        f"{second.returncode}"
    )


def test_second_run_without_prompt_id_exits_zero(tmp_path):
    """AC-3: ohne prompt_id greift das Zeitfenster, auch bei geaendertem Text."""
    project = _project(tmp_path, phase="phase6_implement")
    first = _run_hook(project, _message(), prompt_id=None)
    assert first.returncode == 2, (
        f"AC-3: erster Lauf muss blocken, war {first.returncode}. "
        f"stderr={first.stderr!r}"
    )
    second = _run_hook(project, _message() + "\n\nNachtrag.", prompt_id=None)
    assert second.returncode == 0, (
        f"AC-3: zweiter Lauf im Zeitfenster muss durchlassen, war "
        f"{second.returncode}"
    )


# --- AC-4: fail-open --------------------------------------------------------

def test_done_line_corrupt_state_exits_zero(tmp_path):
    """AC-4: kaputter Workflow-State -> Exit 0, kein Traceback."""
    project = _project(tmp_path, corrupt=True)
    result = _run_hook(project, _message())
    assert result.returncode == 0, f"stderr={result.stderr!r}"
    assert "Traceback" not in result.stderr


def test_done_line_missing_workflow_file_exits_zero(tmp_path):
    """AC-4: active_workflow zeigt auf eine fehlende Datei -> Exit 0."""
    project = _project(tmp_path, phase="phase6_implement")
    (project / ".claude" / "workflows" / f"{WF_NAME}.json").unlink()
    result = _run_hook(project, _message())
    assert result.returncode == 0, f"stderr={result.stderr!r}"


def test_malformed_payload_exits_zero(tmp_path):
    """AC-4: unlesbare Eingabe -> Exit 0."""
    project = _project(tmp_path, phase="phase6_implement")
    result = _run_hook(project, raw_payload="{ kein gueltiges JSON ✅ Erledigt")
    assert result.returncode == 0, f"stderr={result.stderr!r}"
    assert "Traceback" not in result.stderr


# --- Was sich nicht aendern darf: ❗ Du bleibt wortgleich -------------------

def test_du_line_message_unchanged(tmp_path):
    """Regression: die ❗ Du-Pruefung meldet wie bisher."""
    project = _project(tmp_path, phase="phase6_implement")
    result = _run_hook(project, _message("❗ Du: `/40-tdd-red #948` — weiter"))
    assert result.returncode == 2, f"stderr={result.stderr!r}"
    assert ("FUSSZEILE FALSCH: Fußzeile nennt `/40-tdd-red`, korrekt ist "
            "`/50-implement`.") in result.stderr


# --- AC-5: Handoff-Anweisungen der Phasen-Skills ----------------------------

HANDOFF_SENTENCE = "nie ✅"
SKILLS = ["00-intake", "10-context", "20-analyse", "30-write-spec",
          "40-tdd-red", "50-implement"]


@pytest.mark.parametrize("skill", SKILLS)
def test_handoff_instruction_names_endstate_line(skill):
    """AC-5: jede `handoff`-Anweisung nennt die endstate-Zeile, nie ✅."""
    text = (COMMANDS_DIR / f"{skill}.md").read_text(encoding="utf-8")
    lines = [ln for ln in text.splitlines()
             if re.search(r"`handoff`", ln)]
    assert lines, f"AC-5: {skill}.md hat keine `handoff`-Anweisung"
    missing = [ln for ln in lines if HANDOFF_SENTENCE not in ln]
    assert not missing, (
        f"AC-5: {skill}.md: Handoff-Zeile ohne Satz {HANDOFF_SENTENCE!r}: "
        f"{missing[0][:160]!r}"
    )


# --- AC-1 (Restfehler): Hook nennt dieselbe Zeile wie `workflow.py endstate` --

def _endstate_footer(project: Path, env_extra: dict) -> str:
    """FOOTER= aus `workflow.py endstate` als Subprozess im selben Projekt."""
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env.pop("OPENSPEC_FRAMEWORK", None)
    env.update(env_extra)
    res = subprocess.run(
        [sys.executable, str(HOOKS_DIR / "workflow.py"), "endstate"],
        capture_output=True, text=True, env=env, cwd=str(project),
    )
    lines = [ln[len("FOOTER="):] for ln in res.stdout.splitlines()
             if ln.startswith("FOOTER=")]
    assert lines, f"endstate ohne FOOTER: out={res.stdout!r} err={res.stderr!r}"
    return lines[0]


@pytest.mark.parametrize("phase", ["phase3_spec", "phase6_implement",
                                   "phase7_validate"])
def test_done_line_before_phase8_blocks_with_endstate_line_auto(
        tmp_path, monkeypatch, phase):
    """AC-1: im Auto-Modus nennt die Meldung wörtlich die endstate-Zeile (⏳)."""
    monkeypatch.setenv("OPENSPEC_AUTONOMY", "auto")
    project = _project(tmp_path, phase=phase)
    expected = _endstate_footer(project, {"OPENSPEC_AUTONOMY": "auto"})
    result = _run_hook(project, _message())
    assert result.returncode == 2, f"stderr={result.stderr!r}"
    assert expected in result.stderr, (
        f"AC-1: Meldung muss {expected!r} nennen. stderr={result.stderr!r}"
    )
