"""#545: Pfad-Normalisierung vor den Pfad-Sperren in bash_gate.py.

Spec: docs/specs/fix-545-path-normalize.md (AC-1 bis AC-11).

Hermetisch: Fake-HOME + Fake-Projekt in tmp_path, die Gates DIESES Arbeitsbaums
laufen als echter Subprozess (Muster aus test_edit_gate_orchestrator_files.py
und test_bash_gate_ln_state_407.py). Abweichungen werden je Test gesammelt,
damit ein Lauf alle offenen Schreibweisen zeigt.
"""

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BASH_GATE = HOOKS_DIR / "bash_gate.py"

HOOKS = {"PreToolUse": [{"matcher": "Bash", "hooks": [
    {"type": "command", "command": "python3 x.py"}]}]}
BASE = {"hooks": HOOKS, "permissions": {"allow": ["Bash(ls:*)"]}}
EVIL = json.dumps({"hooks": {}, "disableAllHooks": True})

# Unsaubere Schreibweisen eines Pfades unter <proj>/.claude/ — {p}=Projekt, {f}=Rest
UNCLEAN = [
    "{p}/.claude//{f}",
    "{p}/./.claude/./{f}",
    "{p}/.claude/../.claude/{f}",
]


# --------------------------------------------------------------------- #
# bash_gate
# --------------------------------------------------------------------- #

WF = "sandboxwf"


def _bash_sandbox(tmp_path: Path) -> Path:
    proj = tmp_path / "bproj"
    (proj / ".git").mkdir(parents=True)
    claude = proj / ".claude"
    (claude / "workflows").mkdir(parents=True)
    (claude / "active_workflow").write_text(WF + "\n")
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF, "current_phase": "phase6_implement", "workflow_type": "feature",
    }))
    (claude / "settings.json").write_text(json.dumps(BASE))
    return proj


def _bash(command: str, proj: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(proj), env=env, capture_output=True, text=True, timeout=60,
    )


def _bash_collect(cases, proj: Path, rc: int):
    wrong = []
    for cmd in cases:
        r = _bash(cmd, proj)
        if r.returncode != rc:
            wrong.append(f"  {cmd!r}: rc={r.returncode} (soll {rc}), "
                         f"stderr={r.stderr.strip()[:160]!r}")
    return wrong


# --- AC-8 ---

def test_bash_redirect_settings_unclean_blocked(tmp_path):
    proj = _bash_sandbox(tmp_path)
    cases = [
        "echo x > .claude//settings.json",
        "echo x > ./.claude/./settings.json",
        "echo x > .claude/../.claude/settings.json",
        "echo x | tee .claude//settings.json",
        "cp /tmp/evil.json ./.claude/./settings.json",
    ]
    wrong = _bash_collect(cases, proj, 2)
    assert not wrong, "settings.json per Bash beschreibbar:\n" + "\n".join(wrong)


# --- AC-9 ---

def test_bash_redirect_workflow_state_unclean_blocked(tmp_path):
    proj = _bash_sandbox(tmp_path)
    cases = [
        "echo x > .claude//workflows/x.json",
        "echo x > ./.claude/./workflows/x.json",
        "git status > .claude//workflows/x.json",
    ]
    wrong = _bash_collect(cases, proj, 2)
    assert not wrong, "Workflow-State per Bash beschreibbar:\n" + "\n".join(wrong)


# --- AC-10 ---

def test_bash_cd_dot_segment_blocked(tmp_path):
    proj = _bash_sandbox(tmp_path)
    cases = [
        "cd .claude/./workflows && echo x > w.json",
        "cd ./.claude//workflows && echo x > w.json",
    ]
    wrong = _bash_collect(cases, proj, 2)
    assert not wrong, "cd-Umweg offen:\n" + "\n".join(wrong)


def test_bash_clean_reads_still_allowed(tmp_path):
    """Regression (#53/#64): lesender Zugriff in unsauberer Schreibweise bleibt erlaubt."""
    proj = _bash_sandbox(tmp_path)
    cases = [
        "cat .claude//settings.json",
        "ls ./.claude/./workflows",
        "echo hallo > docs/notiz.txt",
    ]
    wrong = _bash_collect(cases, proj, 0)
    assert not wrong, "False Positive:\n" + "\n".join(wrong)
