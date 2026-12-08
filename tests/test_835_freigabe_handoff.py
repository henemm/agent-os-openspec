"""#835: Spaete Freigabe ohne Cache-Neuaufbau.

Wirkt eine reine Freigabe (`approved`) in phase3_spec und meldet `workflow.py
context` `CONTEXT_HANDOFF=on`, startet `phase_listener` selbst die frische
Sitzung (`handoff --same --start`) und blockiert die Nachricht
(`decision: block`), damit die alte Sitzung keinen Turn mehr rechnet.

Der echte Listener laeuft als Subprozess in einem tmp-Projekt; `workflow.cmd_context`
und `workflow._cmd_handoff_same` werden im Wrapper ersetzt, sodass weder Autonomie
noch herdr noch eine Kontextmessung noetig sind. Jeder Handoff-Aufruf schreibt eine
Zeile in eine Zaehldatei unter tmp_path.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

WF = "wf-835"


# --- Hilfen ---------------------------------------------------------------


def _env(project: Path) -> dict:
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    env.pop("CLAUDE_CODE_SESSION_ID", None)
    env.pop("OPENSPEC_KLARTEXT", None)
    return env


def _project(tmp_path: Path) -> Path:
    """Main-Repo (.git als Ordner) mit Workflow in phase3_spec, Gates ohne Spec-Datei still."""
    (tmp_path / ".git").mkdir(exist_ok=True)
    wf_dir = tmp_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    state = {
        "name": WF,
        "workflow_type": "feature-fast",
        "current_phase": "phase3_spec",
        "spec_approved": False,
        "created": "2026-12-08T10:00:00.000000",
        "phase_transitions": [],
        "phase_log": [],
        "fix_loop_iterations": 0,
        "test_artifacts": [],
    }
    (wf_dir / f"{WF}.json").write_text(json.dumps(state))
    (tmp_path / "config.yaml").write_text("po_briefing_gate: {enabled: false}\n")
    return tmp_path


def _state(project: Path) -> dict:
    return json.loads((project / ".claude" / "workflows" / f"{WF}.json").read_text())


def _listener(project: Path, prompt: str, *, handoff: str = "on", started: str = "yes",
              context_raises: bool = False, briefing_err: "str | None" = None
              ) -> subprocess.CompletedProcess:
    """Echter Listener mit gestubbter Kontextmessung und gestubbtem Handoff."""
    counter = project / "handoff_calls.txt"
    wrapper = f"""
        import sys
        sys.path.insert(0, {str(HOOKS_DIR)!r})
        import workflow

        def _ctx(args):
            if {context_raises!r}:
                raise RuntimeError("Kontextmessung kaputt")
            print("CONTEXT_TOKENS=200000")
            print("CONTEXT_CUT=on")
            print("CONTEXT_HANDOFF={handoff}")
            print("CONTEXT_STOP=off")

        def _handoff(start=False, *a, **k):
            with open({str(counter)!r}, "a") as fh:
                fh.write("call start=%r\\n" % (start,))
            print("HANDOFF=herdr")
            print("NEXT=/40-tdd-red")
            print("STARTED={started}")

        workflow.cmd_context = _ctx
        workflow._cmd_handoff_same = _handoff
        if {briefing_err!r} is not None:
            workflow._check_po_briefing = lambda wf: {briefing_err!r}

        import phase_listener
        phase_listener.main()
    """
    return subprocess.run(
        [sys.executable, "-c", textwrap.dedent(wrapper)],
        input=json.dumps({"prompt": prompt, "session_id": "sess-835"}),
        capture_output=True, text=True, env=_env(project), cwd=str(project),
    )


def _handoff_calls(project: Path) -> int:
    counter = project / "handoff_calls.txt"
    if not counter.exists():
        return 0
    return len([l for l in counter.read_text().splitlines() if l.strip()])


def _outputs(stdout: str) -> "list[dict]":
    out = []
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def _blocked(run: subprocess.CompletedProcess) -> bool:
    return any(o.get("decision") == "block" for o in _outputs(run.stdout))


def _diag(run: subprocess.CompletedProcess) -> str:
    return f"\nrc={run.returncode}\nstdout={run.stdout!r}\nstderr={run.stderr[-2000:]!r}"


def _assert_approved(project: Path, run: subprocess.CompletedProcess) -> None:
    state = _state(project)
    assert state.get("spec_approved") is True, f"{state}{_diag(run)}"
    assert state.get("current_phase") == "phase4_approved", f"{state}{_diag(run)}"


# --- Tests ----------------------------------------------------------------


def test_ac1_plain_approval_with_handoff_blocks_and_starts_successor(tmp_path):
    """AC-1
    GIVEN phase3_spec, CONTEXT_HANDOFF=on, Nachfolgerin startet (STARTED=yes)
    WHEN  der PO nur `approved` tippt
    THEN  Hook-Ausgabe `decision: block` mit `reason`, Zustand phase4_approved,
          Handoff genau einmal (mit start) aufgerufen.
    """
    project = _project(tmp_path)
    run = _listener(project, "approved", handoff="on", started="yes")
    assert run.returncode == 0, _diag(run)
    _assert_approved(project, run)
    blocks = [o for o in _outputs(run.stdout) if o.get("decision") == "block"]
    assert blocks, "kein decision:block" + _diag(run)
    assert blocks[0].get("reason"), "Block ohne reason" + _diag(run)
    assert _handoff_calls(project) == 1, _diag(run)
    assert "start=True" in (project / "handoff_calls.txt").read_text()


def test_ac2_approval_with_extra_text_no_block_no_handoff(tmp_path):
    """AC-2
    GIVEN dieselbe Lage (phase3_spec, CONTEXT_HANDOFF=on, STARTED=yes)
    WHEN  der PO `approved, aber bitte X aendern` tippt
    THEN  kein Block, kein Handoff (Nachricht geht an die alte Sitzung).
    """
    project = _project(tmp_path)
    run = _listener(project, "approved, aber bitte X ändern", handoff="on", started="yes")
    assert run.returncode == 0, _diag(run)
    assert not _blocked(run), _diag(run)
    assert _handoff_calls(project) == 0, _diag(run)


def test_ac3_handoff_off_no_block_no_handoff(tmp_path):
    """AC-3
    GIVEN phase3_spec, CONTEXT_HANDOFF=off
    WHEN  der PO `approved` tippt
    THEN  Freigabe gilt, kein Block, kein Handoff.
    """
    project = _project(tmp_path)
    run = _listener(project, "approved", handoff="off", started="yes")
    assert run.returncode == 0, _diag(run)
    _assert_approved(project, run)
    assert not _blocked(run), _diag(run)
    assert _handoff_calls(project) == 0, _diag(run)


def test_ac4_successor_start_fails_no_block(tmp_path):
    """AC-4
    GIVEN phase3_spec, CONTEXT_HANDOFF=on
    WHEN  `approved` und der Start der Nachfolgerin scheitert (STARTED=no)
    THEN  kein Block; Freigabe gilt trotzdem (phase4_approved).
    """
    project = _project(tmp_path)
    run = _listener(project, "approved", handoff="on", started="no")
    assert run.returncode == 0, _diag(run)
    _assert_approved(project, run)
    assert not _blocked(run), _diag(run)


def test_ac5_blocking_reason_no_handoff(tmp_path):
    """AC-5
    GIVEN phase3_spec, CONTEXT_HANDOFF=on, aber ein Sperrgrund (Briefing fehlt)
    WHEN  der PO `approved` tippt
    THEN  kein Handoff, kein Block, Phase bleibt phase3_spec (Verhalten wie heute).
    """
    project = _project(tmp_path)
    run = _listener(project, "approved", handoff="on", started="yes",
                    briefing_err="PO-Briefing fehlt")
    assert run.returncode == 0, _diag(run)
    assert not _blocked(run), _diag(run)
    assert _handoff_calls(project) == 0, _diag(run)
    state = _state(project)
    assert state.get("current_phase") == "phase3_spec", f"{state}{_diag(run)}"
    assert not state.get("spec_approved"), f"{state}{_diag(run)}"


def test_ac6_exception_in_new_part_fails_open(tmp_path):
    """AC-6
    GIVEN phase3_spec, die Kontextmessung (cmd_context) wirft eine Ausnahme
    WHEN  der PO `approved` tippt
    THEN  kein Block, kein Handoff, Freigabe gilt (fail-open).
    """
    project = _project(tmp_path)
    run = _listener(project, "approved", context_raises=True, started="yes")
    assert run.returncode == 0, _diag(run)
    _assert_approved(project, run)
    assert not _blocked(run), _diag(run)
    assert _handoff_calls(project) == 0, _diag(run)


def test_phase_listener_timeout_covers_successor_start():
    """F002 (Adversary)
    GIVEN der Freigabe-Hook startet bei CONTEXT_HANDOFF=on die Nachfolgerin (herdr, mehrere
          Befehle mit eigenen Zeitlimits)
    WHEN  Claude Code den Hook nach seinem `timeout` aus hooks/hooks.json abbricht
    THEN  ist dieses Zeitlimit mindestens 30 s, damit der Start nicht mittendrin endet.
    """
    hooks = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    found = [h for group in hooks["hooks"]["UserPromptSubmit"] for h in group["hooks"]
             if h.get("command", "").endswith("/core/hooks/phase_listener.py")]
    assert len(found) == 1, found
    assert found[0].get("timeout", 0) >= 30, found[0]
