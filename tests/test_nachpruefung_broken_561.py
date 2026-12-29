"""Tests fuer Issue #561: fachlicher Befund nach Phase 8 nimmt den BROKEN-Pfad.

Spec: docs/specs/fix-561-nachpruefung-broken.md (AC-1 bis AC-9).
Ruecksprung vor Phase 8 verwirft den Deploy-Zustand, `deploy-status --note`
schreibt `deploy_note`, `/70-deploy` und `/60-validate` beschreiben den Pfad.
Funktionen werden erst im Testkoerper importiert, die CLI laeuft als Subprozess.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
DEPLOY_CMD = REPO_ROOT / "core" / "commands" / "70-deploy.md"
VALIDATE_CMD = REPO_ROOT / "core" / "commands" / "60-validate.md"

WF = "fix-561-nachpruefung-broken"
DEPLOY_CFG = ("herdr:\n  enabled: true\n"
              "deploy:\n  command: \"echo deploy\"\n  verify: \"echo verify\"\n")
DEPLOY_FIELDS = ("deploy_status", "deploy_at", "deploy_note")


def _wf_data(phase: str = "phase8_complete", **fields) -> dict:
    data = {"name": WF, "workflow_type": "bugfix", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _failed_data(**fields) -> dict:
    return _wf_data(deploy_status="failed", deploy_at="2026-11-10T10:00:00+00:00",
                    deploy_note="AC-3 verletzt", **fields)


def _wfmod():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _project(root: Path, data: dict, config: str = DEPLOY_CFG) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    (proj / "_home").mkdir()
    (proj / "config.yaml").write_text(config)
    (wf_dir / f"{data['name']}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(data["name"])
    return proj


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    return env


def _cli(proj: Path, *args: str):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_env(proj), cwd=str(proj), timeout=30)


def _state(proj: Path) -> dict:
    return json.loads((proj / ".claude" / "workflows" / f"{WF}.json").read_text())


# --- AC-1 -------------------------------------------------------------------


# --- AC-2 -------------------------------------------------------------------


# --- AC-3 -------------------------------------------------------------------


# --- AC-4 -------------------------------------------------------------------


# --- AC-5 -------------------------------------------------------------------


# --- AC-6 -------------------------------------------------------------------


# --- AC-7 -------------------------------------------------------------------


# --- AC-8 -------------------------------------------------------------------

# --- AC-9 -------------------------------------------------------------------

def test_skills_in_sync_with_commands():
    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], capture_output=True, text=True, cwd=str(REPO_ROOT),
                         timeout=60)
    # #823: Sync-Check ohne Wortprüfung.
    assert res.returncode == 0, res.stdout + res.stderr
