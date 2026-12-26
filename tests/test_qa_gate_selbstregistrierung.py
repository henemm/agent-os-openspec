"""#1648: `qa_gate --checklist` registriert das Prüfprotokoll selbst.

Spec: docs/specs/qa-gate-selbstregistrierung-1648.md (AC-1 bis AC-4).
Aufbau wie tests/test_qa_gate_vorabpruefung_1602.py (echte Subprozesse in Sandbox).
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))
from adversary_dialog import MIN_ROUNDS  # noqa: E402

WF = "wf-1648"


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
    (claude / "config.yaml").write_text(
        "qa_gate:\n  test_command: \"echo '3 passed in 0.1s'\"\n")
    return root


def _artifact(root: Path, *, offen: bool = False) -> Path:
    dummy = root / "geprueft.py"
    dummy.write_text("# unveraendert\n")
    digest = hashlib.sha256(dummy.read_bytes()).hexdigest()
    lines = ["# Adversary Dialog — x", "Spec: docs/specs/x.md", "Datum: 2026-12-25 12:00",
             "Iteration: 1 / 3", "", "## Checkliste",
             "- [ ] Offener Punkt — Beweis: fehlt" if offen else "- [x] Punkt — Beweis: t",
             "", "## Dialog"]
    for n in range(1, MIN_ROUNDS + 1):
        lines += [f"### Runde {n}", "**Adversary:** Versuch.", "**Implementierer:** Beweis.", ""]
    lines += ["## Verdict", "**VERIFIED**", "Offene Punkte: 0 / 1", "",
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


def _dialoge(root: Path) -> list:
    state = json.loads((root / ".claude" / "workflows" / f"{WF}.json").read_text())
    return [a for a in state.get("test_artifacts", []) if a.get("type") == "adversary_dialog"]


def test_checklist_registriert_artefakt(project):
    """AC-1."""
    pfad = _artifact(project)
    r = _run(project, "--checklist", str(pfad), "--no-visual", "x")
    assert r.returncode == 0, r.stdout + r.stderr
    eintraege = _dialoge(project)
    assert len(eintraege) == 1
    assert eintraege[0]["path"] == str(pfad)
    assert eintraege[0]["phase"] == "phase6b_adversary"


def test_registrierung_idempotent(project):
    """AC-2."""
    pfad = _artifact(project)
    for _ in range(2):
        r = _run(project, "--checklist", str(pfad), "--no-visual", "x")
        assert r.returncode == 0, r.stdout + r.stderr
    assert len(_dialoge(project)) == 1


def test_ungueltiges_protokoll_nicht_registriert(project):
    """AC-3."""
    r = _run(project, "--checklist", str(_artifact(project, offen=True)), "--no-visual", "x")
    assert r.returncode == 1, r.stdout + r.stderr
    assert _dialoge(project) == []


def test_anleitung_ohne_selbststempel():
    """AC-4: Schritt 8c der Hauptsitzung ohne add-artifact/stamp; Prüfer stempelt selbst."""
    text = (REPO_ROOT / "core" / "commands" / "50-implement.md").read_text()
    m = re.search(r"#### 8c\..*?(?=#### 8d)", text, re.S)
    assert m, "Schritt 8c fehlt"
    abschnitt = m.group(0)
    assert "add-artifact adversary_dialog" not in abschnitt
    assert "adversary_dialog.py stamp" not in abschnitt
    prueferdoc = (REPO_ROOT / "core" / "agents" / "implementation-validator.md").read_text()
    assert "adversary_dialog.py stamp" in prueferdoc
