#!/usr/bin/env python3
"""Hook-Report (#740): Zeichen der Hook-Einblendung je Prompt, erster und Folge-Prompt.

Misst das echte Verhalten des UserPromptSubmit-Hooks `core/hooks/phase_listener.py`
(Statusvermerk) je Phase in einem isolierten Beispiel-Projekt (fester Beispiel-
Workflow, eigenes HOME, kein Bezug auf den echten State, ohne Auftragssatz).

    python3 scripts/hook_report.py          # Tabelle
    python3 scripts/hook_report.py --json   # JSON (gleich measure())
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LISTENER = REPO_ROOT / "core" / "hooks" / "phase_listener.py"

SAMPLE_WORKFLOW = "feat-740-texte-kuerzen"
SAMPLE_ISSUE = 740
SAMPLE_SESSION = "hook-report"
PHASES = ("phase1_context", "phase2_analyse", "phase3_spec", "phase4_approved",
          "phase5_tdd_red", "phase6_implement", "phase6b_adversary", "phase7_validate")


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_", "HERDR_"))
           and k not in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "CLAUDE_PLUGIN_ROOT",
                         "CLAUDE_CODE_REMOTE")}
    env.update({"CLAUDE_PROJECT_DIR": str(proj), "HOME": str(proj / "_home"),
                "OPENSPEC_ACTIVE_WORKFLOW": SAMPLE_WORKFLOW})
    return env


def _prompt(proj: Path) -> str:
    """Einblendung eines Prompts (reiner Text oder `additionalContext`)."""
    payload = {"prompt": "Wie ist der Stand?", "cwd": str(proj), "session_id": SAMPLE_SESSION}
    res = subprocess.run([sys.executable, str(LISTENER)], input=json.dumps(payload),
                         capture_output=True, text=True, env=_env(proj), cwd=str(proj),
                         timeout=60)
    out = res.stdout.strip()
    if out.startswith("{"):
        try:
            data = json.loads(out)
            return str((data.get("hookSpecificOutput") or {}).get("additionalContext") or "")
        except ValueError:
            pass
    return out


def _sample_project(root: Path, phase: str) -> Path:
    proj = root / phase
    (proj / ".git").mkdir(parents=True)
    (proj / "_home").mkdir()
    wf_dir = proj / ".claude" / "workflows"
    wf_dir.mkdir(parents=True)
    data = {"name": SAMPLE_WORKFLOW, "workflow_type": "feature", "current_phase": phase,
            "issue": SAMPLE_ISSUE}
    (wf_dir / f"{SAMPLE_WORKFLOW}.json").write_text(json.dumps(data))
    return proj


def measure() -> "list[dict]":
    """Je Phase `{"hook", "phase", "first", "follow"}` in Zeichen (ohne Auftragssatz)."""
    rows = []
    with tempfile.TemporaryDirectory(prefix="hook-report-") as tmp:
        for phase in PHASES:
            proj = _sample_project(Path(tmp), phase)
            first = _prompt(proj).strip()
            follow = _prompt(proj).strip()
            rows.append({"hook": "phase_listener", "phase": phase,
                         "first": len(first), "follow": len(follow)})
    return rows


def format_table(rows: "list[dict]") -> str:
    head = f"{'Hook':<16} {'Phase':<18} {'erster':>7} {'Folge':>7}"
    lines = [head, "-" * len(head)]
    lines += [f"{r['hook']:<16} {r['phase']:<18} {r['first']:>7} {r['follow']:>7}"
              for r in rows]
    return "\n".join(lines)


def main(argv: "list[str]") -> int:
    rows = measure()
    print(json.dumps(rows) if "--json" in argv else format_table(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
