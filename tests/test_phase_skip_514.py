"""Benannter Phase-Skip ueber phase5_tdd_red (Issue #514, Teil 3).
# Nur noch Hilfsmodul fuer andere Tests (#1712): die Tests selbst prueften entfernte Befehle.

Spec: docs/specs/feat-514-reconcile-phase-skip.md (AC-1 bis AC-9, AC-18).

Vertraege, die diese Tests festlegen:
- `workflow.py phase-skip phase5_tdd_red "<Grund>" --evidence <pfad>`:
  nur Phase phase5_tdd_red, nur aus phase4_approved/phase5_tdd_red, nur
  `workflow_type == feature`; Grund nach Trim >= 10 Zeichen; Beleg-Datei im
  Projekt (kein Pfad/Symlink nach aussen) mit `N passed` oder `^OK`-Zeile und
  ohne failed/error/FAILED. Erfolg: Eintrag in `phase_skips`
  ({phase, reason, evidence, evidence_sha256, at}), Phase phase6_implement,
  `phase_log`/`phase_transitions` mit trigger `phase-skip`, `red_test_done`
  bleibt ungesetzt.
- `_validate_transition` akzeptiert fuer phase6+ einen Skip-Eintrag mit
  unveraenderter Beleg-Datei als dritte Alternative zum RED-Nachweis.

Jeder Negativ-Test endet mit einer Positiv-Kontrolle (gueltiger Aufruf gelingt),
damit er nicht vakuum-gruen ist, solange `phase-skip` als unbekannter Befehl
ohnehin mit Exit 1 endet.

Fixture-Hygiene wie tests/test_red_marker_phase_gate_f004.py: alle vorgelagerten
Gates (Kontext, Spec, Freigabe, ADR, PO-Briefing) sind passiert, damit nur der
RED-/Skip-Teil entscheidet. `.claude/active_workflow` liegt nur in tmp_path.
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
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
TDD_RED_CMD = REPO_ROOT / "core" / "commands" / "40-tdd-red.md"
SYNC_SKILLS = REPO_ROOT / "scripts" / "sync_skills.py"

WF_NAME = "feat-514-skip-wf"
SPEC_REL = "docs/specs/feat-514-skip.md"
BRIEFING_REL = "docs/briefings/feat-514-skip-wf.md"
EVIDENCE_REL = "docs/artifacts/feat-514-skip-wf/green.txt"
GOOD_REASON = "Hauptzweig enthaelt die Implementierung bereits, Tests sind gruen"
GREEN_OUTPUT = (
    "============================= test session starts ==============================\n"
    "collected 12 items\n\n"
    "tests/test_x.py ............                                             [100%]\n\n"
    "============================== 12 passed in 0.31s ==============================\n"
)

SPEC_BODY = (
    "# Skip Spec\n\n"
    "## Purpose\n\nEin Feature, dessen Tests im Hauptzweig schon gruen sind.\n\n"
    "## Scope\n\n- Eine Datei im Modul.\n\n"
    "## Definition of Done\n\n- Fertig, wenn X sichtbar ist.\n\n"
    "## Acceptance Criteria\n\n"
    "- **AC-1:** Given ein Nutzer / When er klickt / Then passiert etwas Sichtbares.\n\n"
    "## Test Plan\n\n- pytest tests/\n\n"
    "## Architektur-Entscheidung (ADR)\n\n"
    "- **ADR-Nr.:** keine\n"
    "- **Rationale:** Kleine Aenderung ohne Architektur-Relevanz.\n"
)

BRIEFING_BODY = (
    "# PO-Briefing: feat-514-skip-wf\n\n"
    "## Was gebaut wird\n\nEine kleine, klar umrissene Aenderung an der Oberflaeche.\n\n"
    "## Definition of Done\n\nFertig, wenn das beschriebene Verhalten sichtbar eintritt.\n\n"
    "## Wie geprüft wird\n\nEin Test prueft genau dieses Verhalten.\n\n"
    "## Kritische Anmerkungen\n\n- Keine offenen Punkte erkennbar.\n"
)


# --- Helpers ---------------------------------------------------------------

def _workflow_mod():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _project(root: Path, *, phase: str = "phase4_approved",
             workflow_type: str = "feature", evidence: "str | None" = GREEN_OUTPUT,
             **fields) -> Path:
    """Hauptrepo (.git als Verzeichnis) mit einem freigegebenen Workflow."""
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / "_home").mkdir()
    (proj / SPEC_REL).parent.mkdir(parents=True, exist_ok=True)
    (proj / SPEC_REL).write_text(SPEC_BODY)
    (proj / BRIEFING_REL).parent.mkdir(parents=True, exist_ok=True)
    (proj / BRIEFING_REL).write_text(BRIEFING_BODY)
    if evidence is not None:
        (proj / EVIDENCE_REL).parent.mkdir(parents=True, exist_ok=True)
        (proj / EVIDENCE_REL).write_text(evidence)
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    data = {
        "name": WF_NAME,
        "workflow_type": workflow_type,
        "current_phase": phase,
        "issue_number": "514",
        "context_file": "docs/context.md",
        "spec_file": SPEC_REL,
        "spec_approved": True,
        "affected_files": ["src/app.py"],
        "test_artifacts": [],
        "red_test_done": False,
        "ui_test_red_done": False,
        "phase_transitions": [],
        "phase_log": [],
        "po_briefing": {"file": BRIEFING_REL, "created": "2026-01-01T00:00:00"},
    }
    data.update(fields)
    (wf_dir / f"{WF_NAME}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(WF_NAME)
    return proj


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env["HOME"] = str(proj / "_home")
    bindir = proj / "_bin"
    bindir.mkdir(exist_ok=True)
    py = bindir / "python3"
    if not py.exists():
        py.symlink_to(sys.executable)
    env["PATH"] = str(bindir)  # kein echtes git/gh
    return env


def _cli(proj: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                          capture_output=True, text=True, env=_env(proj),
                          cwd=str(proj), timeout=60)


def _state_path(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF_NAME}.json"


def _state(proj: Path) -> dict:
    return json.loads(_state_path(proj).read_text())


def _skip(proj: Path, reason: "str | None" = GOOD_REASON,
          evidence: "str | None" = EVIDENCE_REL, phase: str = "phase5_tdd_red"):
    args = ["phase-skip", phase]
    if reason is not None:
        args.append(reason)
    if evidence is not None:
        args += ["--evidence", evidence]
    return _cli(proj, *args)


def _assert_rejected(proj: Path, res: subprocess.CompletedProcess, before: str, label: str):
    assert res.returncode == 1, f"{label}: Exit 1 erwartet, war {res.returncode}. " \
                                f"stdout={res.stdout!r} stderr={res.stderr!r}"
    assert (res.stderr + res.stdout).strip(), f"{label}: Meldung erwartet"
    assert _state_path(proj).read_text() == before, f"{label}: State wurde veraendert"


def _assert_valid_skip_works(root: Path):
    """Positiv-Kontrolle: derselbe Aufbau mit gueltigen Angaben gelingt."""
    proj = _project(root / "control")
    res = _skip(proj)
    assert res.returncode == 0, f"Kontrolle: gueltiger Skip muss gelingen. " \
                                f"stdout={res.stdout!r} stderr={res.stderr!r}"
    assert _state(proj)["current_phase"] == "phase6_implement"


# --- AC-1 -------------------------------------------------------------------



# --- AC-2 -------------------------------------------------------------------



# --- AC-3 -------------------------------------------------------------------



# --- AC-4 -------------------------------------------------------------------



# --- AC-5 -------------------------------------------------------------------



# --- AC-6 -------------------------------------------------------------------



# --- AC-7 -------------------------------------------------------------------




# --- AC-9 -------------------------------------------------------------------



# --- AC-18 ------------------------------------------------------------------

