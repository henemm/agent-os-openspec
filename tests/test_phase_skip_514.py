"""Benannter Phase-Skip ueber phase5_tdd_red (Issue #514, Teil 3).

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
- edit_gate/tdd_enforcement bleiben unveraendert (AC-8 ist Regressionsschutz
  und darf schon vor der Implementierung gruen sein).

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
EDIT_GATE = HOOKS_DIR / "edit_gate.py"
TDD_ENFORCEMENT = HOOKS_DIR / "tdd_enforcement.py"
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

def test_phase_skip_without_reason_rejected(tmp_path):
    for i, reason in enumerate((None, "", "   \t  ")):
        proj = _project(tmp_path / f"r{i}")
        before = _state_path(proj).read_text()
        res = _skip(proj, reason=reason)
        _assert_rejected(proj, res, before, f"Grund={reason!r}")
        assert "phase_skips" not in _state(proj)
    _assert_valid_skip_works(tmp_path)


# --- AC-2 -------------------------------------------------------------------

def test_phase_skip_short_reason_rejected(tmp_path):
    for i, reason in enumerate(("gruen", "  123456789  ")):
        proj = _project(tmp_path / f"r{i}")
        before = _state_path(proj).read_text()
        res = _skip(proj, reason=reason)
        _assert_rejected(proj, res, before, f"Grund={reason!r}")
    _assert_valid_skip_works(tmp_path)


# --- AC-3 -------------------------------------------------------------------

def test_phase_skip_evidence_missing_or_outside_rejected(tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text(GREEN_OUTPUT)

    # --evidence fehlt
    proj = _project(tmp_path / "a")
    before = _state_path(proj).read_text()
    _assert_rejected(proj, _skip(proj, evidence=None), before, "ohne --evidence")

    # Datei existiert nicht
    proj = _project(tmp_path / "b")
    before = _state_path(proj).read_text()
    _assert_rejected(proj, _skip(proj, evidence="docs/artifacts/gibt-es-nicht.txt"),
                     before, "fehlende Datei")

    # absoluter Pfad ausserhalb des Projekts
    proj = _project(tmp_path / "c")
    before = _state_path(proj).read_text()
    _assert_rejected(proj, _skip(proj, evidence=str(outside)), before, "absolut aussen")

    # relativer Pfad, der nach aussen fuehrt
    proj = _project(tmp_path / "d")
    before = _state_path(proj).read_text()
    _assert_rejected(proj, _skip(proj, evidence="../../outside.txt"), before, "../ nach aussen")

    # Symlink im Projekt, der nach aussen zeigt
    proj = _project(tmp_path / "e")
    link = proj / "docs" / "artifacts" / "link.txt"
    link.symlink_to(outside)
    before = _state_path(proj).read_text()
    _assert_rejected(proj, _skip(proj, evidence="docs/artifacts/link.txt"),
                     before, "Symlink nach aussen")

    _assert_valid_skip_works(tmp_path)


# --- AC-4 -------------------------------------------------------------------

def test_phase_skip_evidence_content_checked(tmp_path):
    bad_contents = {
        "ohne-passed": "Tests liefen irgendwie durch, alles bestens.\n",
        "passed-und-failed": "========= 11 passed, 1 failed in 0.4s =========\n",
        "passed-und-error": "12 passed in 0.2s\nerror: collection hiccup\n",
        "FAILED-zeile": "FAILED tests/test_x.py::test_a - AssertionError\n12 passed\n",
        "Error-gross": "12 passed\nImportError: no module named foo\n",
    }
    for label, content in bad_contents.items():
        proj = _project(tmp_path / label, evidence=content)
        before = _state_path(proj).read_text()
        _assert_rejected(proj, _skip(proj), before, label)

    # Positiv-Kontrolle: unittest-Stil mit OK-Zeile wird akzeptiert
    proj = _project(tmp_path / "ok-zeile",
                    evidence="....\n------\nRan 4 tests in 0.01s\n\nOK\n")
    res = _skip(proj)
    assert res.returncode == 0, f"OK-Zeile muss reichen: {res.stdout!r} {res.stderr!r}"
    assert _state(proj)["current_phase"] == "phase6_implement"


# --- AC-5 -------------------------------------------------------------------

def test_phase_skip_records_entry_and_moves_to_phase6(tmp_path):
    proj = _project(tmp_path)
    res = _skip(proj)
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    state = _state(proj)
    assert state["current_phase"] == "phase6_implement"
    skips = state.get("phase_skips")
    assert isinstance(skips, list) and len(skips) == 1, skips
    entry = skips[0]
    assert set(entry) >= {"phase", "reason", "evidence", "evidence_sha256", "at"}, entry
    assert entry["phase"] == "phase5_tdd_red"
    assert entry["reason"] == GOOD_REASON
    assert Path(entry["evidence"]).name == "green.txt"
    expected_sha = hashlib.sha256((proj / EVIDENCE_REL).read_bytes()).hexdigest()
    assert entry["evidence_sha256"] == expected_sha
    assert entry["at"]
    assert not state.get("red_test_done"), "Skip darf red_test_done nicht setzen"
    assert not state.get("ui_test_red_done")
    transitions = [t for t in state.get("phase_transitions", [])
                   if t.get("to") == "phase6_implement"]
    assert transitions and transitions[-1].get("trigger") == "phase-skip", \
        state.get("phase_transitions")
    assert any(e.get("phase") == "phase6_implement" for e in state.get("phase_log", []))


# --- AC-6 -------------------------------------------------------------------

def test_phase_skip_restricted_to_phase5_feature(tmp_path):
    # andere Phase als Argument
    for i, target in enumerate(("phase3_spec", "phase6b_adversary", "phase7_validate")):
        proj = _project(tmp_path / f"arg{i}")
        before = _state_path(proj).read_text()
        _assert_rejected(proj, _skip(proj, phase=target), before, f"Ziel {target}")

    # Workflow in einer Phase ausser phase4_approved / phase5_tdd_red
    for phase in ("phase3_spec", "phase6_implement", "phase7_validate"):
        proj = _project(tmp_path / f"in-{phase}", phase=phase)
        before = _state_path(proj).read_text()
        _assert_rejected(proj, _skip(proj), before, f"aus {phase}")

    # Fast Track
    proj = _project(tmp_path / "fast", workflow_type="feature-fast")
    before = _state_path(proj).read_text()
    _assert_rejected(proj, _skip(proj), before, "feature-fast")

    # Kontrolle: aus phase5_tdd_red ist der Skip zulaessig
    proj = _project(tmp_path / "from5", phase="phase5_tdd_red")
    res = _skip(proj)
    assert res.returncode == 0, f"aus phase5_tdd_red: {res.stdout!r} {res.stderr!r}"
    assert _state(proj)["current_phase"] == "phase6_implement"


# --- AC-7 -------------------------------------------------------------------

def test_validate_transition_accepts_skip_with_intact_evidence(tmp_path, monkeypatch):
    proj = _project(tmp_path)
    res = _skip(proj)
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    state = _state(proj)

    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", WF_NAME)
    monkeypatch.chdir(proj)
    wf = _workflow_mod()
    import adversary_dialog as ad  # noqa: PLC0415
    # Adversary-Nachweis ist hier nicht Gegenstand: nur der RED-/Skip-Teil zaehlt.
    monkeypatch.setattr(ad, "coverage_gate_enabled", lambda *a, **k: False)
    monkeypatch.setattr(ad, "check_dialog_evidence", lambda *a, **k: None)

    to_phase6 = dict(state, current_phase="phase5_tdd_red")
    to_phase7 = dict(state, current_phase="phase6b_adversary",
                     adversary_verdict="VERIFIED")
    assert not to_phase6.get("red_test_done") and not to_phase6.get("test_artifacts")

    assert wf._validate_transition(dict(to_phase6), "phase6_implement") is None
    assert wf._validate_transition(dict(to_phase7), "phase7_validate") is None

    # Beleg veraendert -> anderer sha256 -> blockiert
    (proj / EVIDENCE_REL).write_text(GREEN_OUTPUT + "\n# nachtraeglich geaendert\n")
    err6 = wf._validate_transition(dict(to_phase6), "phase6_implement")
    err7 = wf._validate_transition(dict(to_phase7), "phase7_validate")
    assert err6 and "RED" in err6, err6
    assert err7 and "RED" in err7, err7

    # Beleg geloescht -> blockiert
    (proj / EVIDENCE_REL).unlink()
    err6 = wf._validate_transition(dict(to_phase6), "phase6_implement")
    assert err6 and "RED" in err6, err6


# --- AC-8 (Regressionsschutz, darf vor der Implementierung gruen sein) -------

def _gate_run(script: Path, proj: Path, file_path: Path) -> subprocess.CompletedProcess:
    payload = json.dumps({"tool_name": "Edit", "tool_input": {"file_path": str(file_path)},
                          "cwd": str(proj)})
    env = dict(os.environ)
    env.pop("OPENSPEC_FRAMEWORK", None)
    env.update({"CLAUDE_PROJECT_DIR": str(proj), "OPENSPEC_ACTIVE_WORKFLOW": WF_NAME,
                "HOME": str(proj / "_home")})
    return subprocess.run([sys.executable, str(script)], input=payload,
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)


def test_code_edit_after_skip_still_needs_red(tmp_path):
    sha = hashlib.sha256(GREEN_OUTPUT.encode()).hexdigest()
    skip_entry = {"phase": "phase5_tdd_red", "reason": GOOD_REASON,
                  "evidence": EVIDENCE_REL, "evidence_sha256": sha,
                  "at": "2026-12-02T10:00:00"}
    proj = _project(tmp_path / "skip", phase="phase6_implement", phase_skips=[skip_entry])
    target = proj / "src" / "app.py"
    target.parent.mkdir(parents=True, exist_ok=True)

    for script in (EDIT_GATE, TDD_ENFORCEMENT):
        res = _gate_run(script, proj, target)
        assert res.returncode == 2, (
            f"{script.name}: Code-Edit nach Skip ohne RED muss blockiert sein, "
            f"war {res.returncode}. stderr={res.stderr!r}")
        assert "RED" in res.stderr, res.stderr

    # Kontrolle: mit echtem RED-Marker laesst edit_gate denselben Edit zu —
    # die Blockade oben kommt also vom RED-Check, nicht von etwas anderem.
    ctrl = _project(tmp_path / "ctrl", phase="phase6_implement", red_test_done=True)
    (ctrl / "src").mkdir(parents=True, exist_ok=True)
    res = _gate_run(EDIT_GATE, ctrl, ctrl / "src" / "app.py")
    assert res.returncode == 0, f"Kontrolle edit_gate: stderr={res.stderr!r}"


# --- AC-9 -------------------------------------------------------------------

def test_execution_log_contains_phase_skips(tmp_path):
    proj = _project(tmp_path)
    res = _skip(proj)
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    res = _cli(proj, "write-log")
    assert res.returncode == 0, res.stderr
    logs = list((proj / ".claude" / "workflows" / "_log").glob(f"*_{WF_NAME}.yaml"))
    assert len(logs) == 1, logs
    text = logs[0].read_text()
    lines = text.splitlines()
    assert "phase_skips:" in lines, text
    block = text.split("phase_skips:", 1)[1]
    assert "phase5_tdd_red" in block
    assert GOOD_REASON in block
    assert "green.txt" in block


# --- AC-18 ------------------------------------------------------------------

def test_tdd_red_command_documents_precheck():
    text = TDD_RED_CMD.read_text()
    cmd = "workflow.py phase-skip phase5_tdd_red"
    assert cmd in text, "Vorpruefung mit phase-skip fehlt in 40-tdd-red.md"
    assert "schon grün" in text.lower() or "schon gruen" in text.lower()
    # Vorpruefung steht vor dem Testlauf/Registrieren des RED-Belegs
    assert text.index(cmd) < text.index("test-red-output.txt")
    assert text.index(cmd) < text.index("mark-red")
    res = subprocess.run([sys.executable, str(SYNC_SKILLS), "--check"],
                         capture_output=True, text=True, cwd=str(REPO_ROOT), timeout=60)
    assert res.returncode == 0, res.stdout + res.stderr
