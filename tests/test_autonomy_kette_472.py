"""CLI-Tests fuer `workflow.py approvals` (Issue #472; die Befehlstext-Tests
der Phasenbefehle entfielen mit #1711).

Vertrag:
- `workflow.py approvals [--auto]`: erste Zeile `APPROVALS=<n>`, danach je
  Eintrag `- <gate> | <by> | <at> | <reason>`; ohne aktiven Workflow
  `APPROVALS=0`. Exit immer 0.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS = REPO_ROOT / "core" / "commands"
SKILLS = REPO_ROOT / "skills"
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"

# --- CLI: workflow.py approvals ----------------------------------------------------

def _project(tmp_path: Path) -> Path:
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    return proj


def _cli(args, proj: Path):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                          capture_output=True, text=True, env=env,
                          cwd=str(proj), timeout=60)


def _write_wf(proj: Path, name: str, approvals):
    data = {"name": name, "workflow_type": "feature",
            "current_phase": "phase7_validate", "phase_transitions": [],
            "phase_log": [], "spec_approved": True, "approvals": approvals}
    (proj / ".claude" / "workflows" / f"{name}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(name)


ENTRIES = [
    {"gate": "spec", "by": "auto", "mode": "auto", "at": "2026-10-28T10:00:00",
     "reason": "Ampel gruen im PO-Briefing", "evidence": {}},
    {"gate": "green", "by": "user", "mode": "auto", "at": "2026-10-28T11:00:00",
     "reason": "go", "evidence": None},
]


def test_cli_approvals_lists_entries(tmp_path):
    proj = _project(tmp_path)
    _write_wf(proj, "feat-1", ENTRIES)
    r = _cli(["approvals"], proj)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "APPROVALS=2"
    assert "- spec | auto | 2026-10-28T10:00:00 | Ampel gruen im PO-Briefing" in lines
    assert "- green | user | 2026-10-28T11:00:00 | go" in lines


def test_cli_approvals_auto_filter(tmp_path):
    proj = _project(tmp_path)
    _write_wf(proj, "feat-1", ENTRIES)
    r = _cli(["approvals", "--auto"], proj)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "APPROVALS=1"
    assert any(l.startswith("- spec | auto |") for l in lines)
    assert not any("| user |" in l for l in lines)


def test_cli_approvals_empty(tmp_path):
    proj = _project(tmp_path)
    _write_wf(proj, "feat-1", [])
    r = _cli(["approvals"], proj)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[0] == "APPROVALS=0"
    assert not any(l.startswith("- ") for l in r.stdout.splitlines())


def test_cli_approvals_without_field_or_garbage(tmp_path):
    proj = _project(tmp_path)
    _write_wf(proj, "feat-1", ["kaputt", {"gate": "spec", "by": "auto",
                                          "at": "x", "reason": "a\nb"}])
    r = _cli(["approvals"], proj)
    assert r.returncode == 0, r.stderr
    lines = r.stdout.splitlines()
    assert lines[0] == "APPROVALS=1"
    assert "- spec | auto | x | a b" in lines


def test_cli_approvals_no_active_workflow(tmp_path):
    proj = _project(tmp_path)
    r = _cli(["approvals"], proj)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines()[0] == "APPROVALS=0"
