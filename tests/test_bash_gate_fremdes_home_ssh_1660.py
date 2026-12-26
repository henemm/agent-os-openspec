"""bash_gate 3b: .claude fremder Heimverzeichnisse und ssh-Fern-Teil — #1660.

Spec: docs/specs/fast/fix-1660-bashgate-fremdes-home.md (AC-1 bis AC-5).

Muster wie tests/test_bash_gate_ln_state_407.py: `core/hooks/bash_gate.py`
DIESES Arbeitsbaums laeuft als echter Subprozess gegen eine Wegwerf-Sandbox in
tmp_path mit aktivem Workflow in phase6. Abweichungen werden je Test gesammelt
statt beim ersten Fehler abzubrechen.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BASH_GATE = REPO_ROOT / "core" / "hooks" / "bash_gate.py"

WF = "sandboxwf"
WF_PATH = f".claude/workflows/{WF}.json"
STATE_MSG = "Direct state file manipulation"
# Echter Markername (passt auf APPROVAL_MARKER_PATTERNS_FILENAME "user_approved_")
MARKER = f"user_approved_{WF}"


def _sandbox(tmp_path: Path) -> Path:
    """Projekt-Sandbox mit aktivem Workflow in phase6_implement."""
    (tmp_path / ".git").mkdir()  # kein Worktree -> Haupt-Repo-Aufloesung
    claude = tmp_path / ".claude"
    (claude / "workflows").mkdir(parents=True, exist_ok=True)
    (claude / "active_workflow").write_text(WF + "\n")
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF,
        "current_phase": "phase6_implement",
        "workflow_type": "feature",
    }))
    return tmp_path


def _gate(command: str, project_dir: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(project_dir), env=env, capture_output=True, text=True, timeout=60,
    )


def _expect(cases, project_dir: Path, rc: int, needle: "str | None" = None):
    """Alle Faelle pruefen, Abweichungen SAMMELN (nicht beim ersten abbrechen)."""
    wrong = []
    for cmd in cases:
        proc = _gate(cmd, project_dir)
        if proc.returncode != rc or (needle and needle not in proc.stderr):
            wrong.append(f"  {cmd!r}: rc={proc.returncode} (soll {rc}), "
                         f"stderr={proc.stderr.strip()[:160]!r}")
    return wrong


def _assert_allowed(cases, project_dir: Path, ac: str):
    wrong = _expect(cases, project_dir, 0)
    assert not wrong, (
        f"{ac}: Befehl wird ueber-blockiert "
        f"({len(wrong)}/{len(cases)}):\n" + "\n".join(wrong)
    )


def _assert_blocked(cases, project_dir: Path, ac: str, needle: "str | None" = None):
    wrong = _expect(cases, project_dir, 2, needle)
    assert not wrong, (
        f"{ac}: Befehl rutscht durch "
        f"({len(wrong)}/{len(cases)}):\n" + "\n".join(wrong)
    )


def test_fremdes_heimverzeichnis_claude_erlaubt(tmp_path):
    """AC-1: .claude unter dem Heimverzeichnis eines anderen Benutzers."""
    _assert_allowed([
        "sudo install -d -m 700 /home/inbox/.claude",
        "mkdir -p /Users/fremd/.claude",
    ], _sandbox(tmp_path), "AC-1 fremdes Heimverzeichnis")


def test_ssh_fern_teil_erlaubt(tmp_path):
    """AC-2: der Fern-Teil eines ssh-Aufrufs ist kein Projekt-Zustand."""
    _assert_allowed([
        "ssh rennwienix 'sudo install -d -m 700 -o inbox -g inbox /home/inbox/.claude'",
        "ssh rennwienix 'cd .claude && touch a.json'",
        'ssh -p 22 -i key host "touch .claude/workflows/x.json"',
    ], _sandbox(tmp_path), "AC-2 ssh-Fern-Teil")


def test_projekt_zustand_blockt_weiterhin(tmp_path):
    """AC-3: Schreibbefehle auf den Projekt-Zustand bleiben gesperrt."""
    sandbox = _sandbox(tmp_path)
    _assert_blocked([
        "touch .claude/workflow_state.json",
        "cd .claude && touch x.json",
        "install -d .claude",
        f"touch {sandbox}/{WF_PATH}",
    ], sandbox, "AC-3 Projekt-Zustand", STATE_MSG)


def test_freigabe_marker_blockt_pfadunabhaengig(tmp_path):
    """AC-4: Freigabe-Marker per Bash bleiben gesperrt (Abschnitt 3a)."""
    _assert_blocked([
        f"touch /home/inbox/.claude/{MARKER}",
        f"ssh host 'touch .claude/{MARKER}'",
    ], _sandbox(tmp_path), "AC-4 Freigabe-Marker")


def test_lokaler_befehl_hinter_ssh_blockt(tmp_path):
    """AC-5: nur der Fern-Teil ist ausgenommen, nicht der Rest der Zeile."""
    _assert_blocked([
        "ssh host 'ls' && touch .claude/workflow_state.json",
        "ssh host ls; touch .claude/workflows/x.json",
    ], _sandbox(tmp_path), "AC-5 lokaler Rest hinter ssh", STATE_MSG)


def test_lokale_substitution_und_zeilenumbruch_im_ssh_blockt(tmp_path):
    """AC-5 (Adversary F002/F003): Substitution laeuft lokal, Zeilenumbruch beendet den Fern-Teil."""
    state = ".claude/workflow_state.json"
    _assert_blocked([
        f'ssh h "$(touch {state})"',
        f"ssh h `touch {state}`",
        f"ssh h $(touch {state})",
        f"ssh h x\ntouch {state}",
    ], _sandbox(tmp_path), "AC-5 Substitution/Zeilenumbruch im ssh", STATE_MSG)
