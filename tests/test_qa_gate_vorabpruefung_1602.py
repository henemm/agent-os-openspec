"""#1602: `qa_gate.py --run` prueft Checkliste und Screenshot VOR dem Testlauf.

Spec: docs/specs/fast/qa-gate-vorabpruefung.md (AC-1 bis AC-5). Der Testbefehl
legt eine Marker-Datei an; bei fehlerhaftem Protokoll darf sie nicht entstehen.
Aufbau wie tests/test_qa_gate_run_345.py (echte Subprozesse in einer Sandbox).
"""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))
from adversary_dialog import MIN_ROUNDS  # noqa: E402

WF = "wf-1602"
MARKER = "lauf-marker.txt"


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    (root / ".git").mkdir(parents=True)
    claude = root / ".claude"
    (claude / "workflows").mkdir(parents=True)
    (claude / "active_workflow").write_text(WF + "\n")
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF, "workflow_type": "feature", "current_phase": "phase6_implement",
        "adversary_verdict": None, "test_artifacts": [], "phase_log": [],
    }, indent=2))
    cmd = f"touch {MARKER}; echo '3 passed in 0.1s'"
    (claude / "config.yaml").write_text(
        f"qa_gate:\n  test_command: {json.dumps(cmd)}\n")
    return root


def _artifact(root: Path, *, offen: bool = False, verdict: str = "**VERIFIED**") -> Path:
    dummy = root / "geprueft.py"
    dummy.write_text("# unveraendert\n")
    digest = hashlib.sha256(dummy.read_bytes()).hexdigest()
    lines = ["# Adversary Dialog — x", "Spec: docs/specs/x.md", "Datum: 2026-12-25 12:00",
             "Iteration: 1 / 3", "", "## Checkliste",
             "- [ ] Offener Punkt — Beweis: fehlt" if offen else "- [x] Punkt — Beweis: t",
             "", "## Dialog"]
    for n in range(1, MIN_ROUNDS + 1):
        lines += [f"### Runde {n}", "**Adversary:** Versuch.", "**Implementierer:** Beweis.", ""]
    lines += ["## Verdict", verdict, "Offene Punkte: 0 / 1", "",
              "## Geprüfte Dateien", "", f"- sha256:{digest}  {dummy}", ""]
    path = root / "dialog.md"
    path.write_text("\n".join(lines))
    return path


def _run(root: Path, *extra: str):
    env = {k: v for k, v in os.environ.items()
           if k not in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK",
                        "CLAUDE_TOOL_INPUT", "PYTHONPATH") and not k.startswith("GIT_")}
    env["CLAUDE_PROJECT_DIR"] = str(root)
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "qa_gate.py"), "--run", *extra],
        capture_output=True, text=True, cwd=str(root), env=env,
        stdin=subprocess.DEVNULL, timeout=60)


def _verdict(root: Path):
    state = json.loads((root / ".claude" / "workflows" / f"{WF}.json").read_text())
    return state.get("adversary_verdict")


def test_offener_punkt_bricht_vor_testlauf_ab(project):
    """AC-1 + AC-5."""
    r = _run(project, "--checklist", str(_artifact(project, offen=True)), "--no-visual", "x")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "CHECKLIST FAILED" in r.stdout
    assert not (project / MARKER).exists(), "Testbefehl darf nicht gestartet sein"
    assert not _verdict(project), "Vorabprüfung ändert das Verdict nicht"


def test_fehlendes_verdict_bricht_vor_testlauf_ab(project):
    """AC-2: Verdict ohne Fettschrift ist kein erkanntes Verdict."""
    r = _run(project, "--checklist", str(_artifact(project, verdict="VERIFIED")),
             "--no-visual", "x")
    assert r.returncode == 1, r.stdout + r.stderr
    assert "CHECKLIST FAILED" in r.stdout
    assert not (project / MARKER).exists()


@pytest.mark.parametrize("inhalt", [None, b"klein"])
def test_screenshot_fehlt_oder_zu_klein_bricht_vor_testlauf_ab(project, inhalt):
    """AC-3."""
    shot = project / "shot.png"
    if inhalt is not None:
        shot.write_bytes(inhalt)
    r = _run(project, "--screenshot", str(shot))
    assert r.returncode == 1, r.stdout + r.stderr
    assert "Screenshot" in r.stdout
    assert not (project / MARKER).exists()


def test_gueltiges_protokoll_startet_testlauf(project):
    """AC-4."""
    r = _run(project, "--checklist", str(_artifact(project)), "--no-visual", "x")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (project / MARKER).exists()
    assert (_verdict(project) or "").startswith("VERIFIED")
