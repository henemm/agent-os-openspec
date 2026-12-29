"""TDD RED — Issue #345 (Scheibe 1, Spec v2.0): `qa_gate.py --run` fuehrt den in
der Projekt-Config hinterlegten Testbefehl (`qa_gate.test_command`) selbst aus,
wertet den echten Exit-Code ("rot gewinnt") und legt die Artefaktdatei am
festen Pfad plus den gesperrten Stempel `qa_run_stamp` ab. Im `--run`-Modus
nimmt die Kommandozeile keinen Befehl und kein `--out` an.

Spec: docs/specs/feat-345-qa-gate-selbst-ausfuehren.md (AC-1 bis AC-13).

Alle Tests laufen von aussen ueber echte Prozesse: `core/hooks/qa_gate.py`,
`workflow.py` und `bash_gate.py` DIESES Arbeitsbaums als Subprozess gegen eine
Wegwerf-Sandbox in tmp_path (Muster: test_bash_gate_erkennung_299.py,
test_adversary_evidence_gate_253.py). Der Testbefehl steht in der
Sandbox-`.claude/config.yaml`: config_loader nimmt sie ungeprueft, eine
Root-`config.yaml` dagegen nur mit Plugin-Block (#372). Das `.claude/` dieses
Repos wird nie beruehrt, kein Netz, keine Wartezeit ueber wenige Sekunden.
"""

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

WF = "wf-345"
STAMP = "qa_run_stamp"
FIXED_OUT = f"docs/artifacts/{WF}/test-run-output.txt"
GREEN_CMD = "echo '3 passed in 0.1s'"
UNREADABLE = "Exit 0, Ausgabe nicht auswertbar"


# --- Sandbox + Aufrufe ------------------------------------------------------

def _env(root: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if k not in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK",
                        "CLAUDE_TOOL_INPUT", "PYTHONPATH")
           and not k.startswith("GIT_")}
    env["CLAUDE_PROJECT_DIR"] = str(root)
    return env


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Haupt-Repo-Sandbox (kein Worktree) mit aktivem Workflow in phase6."""
    root = tmp_path / "proj"
    (root / ".git").mkdir(parents=True)
    claude = root / ".claude"
    (claude / "workflows").mkdir(parents=True)
    (claude / "active_workflow").write_text(WF + "\n")
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF, "workflow_type": "feature", "current_phase": "phase6_implement",
        "adversary_verdict": None, "test_artifacts": [], "phase_log": [],
    }, indent=2))
    return root


def _configure(root: Path, cmd: "str | None", **extra) -> None:
    """Sandbox-Config mit `qa_gate.test_command` (JSON-Quoting ist gueltiges YAML)."""
    lines = ["qa_gate:"]
    if cmd is not None:
        lines.append(f"  test_command: {json.dumps(cmd)}")
    for key, value in extra.items():
        lines.append(f"  {key}: {json.dumps(value)}")
    (root / ".claude" / "config.yaml").write_text("\n".join(lines) + "\n")


def _hook(root: Path, script: str, args: list, timeout: int = 60, extra_env=None):
    env = _env(root)
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / script), *args],
        capture_output=True, text=True, cwd=str(root), env=env,
        stdin=subprocess.DEVNULL, timeout=timeout,
    )


def _qa_run(root: Path, cmd: str, *extra: str):
    """Befehl in die Sandbox-Config schreiben, dann `qa_gate.py --run` ohne Befehlstext."""
    _configure(root, cmd)
    return _hook(root, "qa_gate.py", ["--run", *extra])


def _state_path(root: Path) -> Path:
    return root / ".claude" / "workflows" / f"{WF}.json"


def _state(root: Path) -> dict:
    return json.loads(_state_path(root).read_text())


def _verdict(root: Path) -> str:
    return _state(root).get("adversary_verdict") or ""


def _stamp(root: Path) -> dict:
    state = _state(root)
    assert STAMP in state, f"kein {STAMP} im Workflow-State: {sorted(state)}"
    return state[STAMP]


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _out(r: subprocess.CompletedProcess) -> str:
    return r.stdout + r.stderr


# --- AC-1 bis AC-5: Urteilsregel "rot gewinnt" ------------------------------


# --- AC-6: Timeout beendet die ganze Prozessgruppe --------------------------

def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


# --- AC-7 / AC-8: Artefakt und Stempel --------------------------------------


# --- AC-9: Stempel per set-field gesperrt -----------------------------------


# --- AC-10 / AC-11: Fehlbedienung wird vor jeder Ausfuehrung abgewiesen ------

_REJECTED_ARGS = [
    ["--run", "echo x > .claude/workflows/a.json"],  # Befehlstext als Argument
    ["--run", "--out", f".claude/workflows/{WF}.json"],  # frei gewaehlter Ausgabepfad
    ["--run", "--bogus"],  # unbekannte Option
    ["--run", "--timeout", "0"],  # nicht positive Sekundenzahl
    ["--run", "--timeout", "abc"],  # nicht ganzzahlig
]


# --- AC-12: Datei-Modus unveraendert, vermerkt source "file" ----------------


# --- AC-13: beide qa_gate-Aufrufe passieren bash_gate -----------------------
# Der Byte-Vergleich von bash_gate.py mit origin/main ist mit #407 entfallen:
# er sicherte nur den Scope von #345 und brach bei jeder spaeteren Aenderung.

def _bash_gate(root: Path, command: str):
    payload = json.dumps({"command": command})
    return _hook(root, "bash_gate.py", [], extra_env={"CLAUDE_TOOL_INPUT": payload})


def test_qa_gate_calls_pass_bash_gate(project):
    """AC-13: Datei-Modus und `--run` passieren bash_gate (Exit 0)."""
    for command in (
        f"python3 .claude/hooks/qa_gate.py docs/artifacts/{WF}/test-output.txt",
        "python3 .claude/hooks/qa_gate.py --run",
        f"python3 .claude/hooks/qa_gate.py --run --infra "
        f"--checklist docs/artifacts/{WF}/checklist.md --no-visual \"Infra-Ticket\"",
    ):
        r = _bash_gate(project, command)
        assert r.returncode == 0, f"bash_gate blockt {command!r}: {_out(r)}"


# --- Gegenpruefung v2: F002 / F001 / F003 ------------------------------------


def test_fifo_artifact_path_does_not_hang(project):
    """F007: FIFO ohne Leser am Artefaktpfad -> kein Haengen, Exit != 0, nichts ausgefuehrt."""
    marker = project / "ran.marker"
    _configure(project, f"touch {marker}; {GREEN_CMD}")
    out = project / FIXED_OUT
    out.parent.mkdir(parents=True)
    os.mkfifo(out)
    before = _state_path(project).read_bytes()
    try:
        r = _hook(project, "qa_gate.py", ["--run"], timeout=20)
    except subprocess.TimeoutExpired:
        pytest.fail("qa_gate.py --run haengt an FIFO am Artefaktpfad")
    assert r.returncode != 0, _out(r)
    assert not marker.exists(), "Testbefehl lief trotz FIFO"
    assert _state_path(project).read_bytes() == before, "State trotz FIFO veraendert"
