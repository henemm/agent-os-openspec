"""#605: Testsuite-Tempo — Ersatz fuer die entfernten Doppellaeufe.

Frueher starteten einzelne Tests andere Testdateien als Unterprozess noch
einmal („bestehende Tests bleiben gruen“). Diese Dateien laufen im Gesamtlauf
ohnehin. Damit keine davon unbemerkt aus dem Gesamtlauf verschwindet, prueft
dieser Test in EINEM `pytest --collect-only`-Lauf, dass jede Datei existiert
und pytest aus ihr Tests einsammelt (AC-2).
"""
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Zieldateien der entfernten Doppellaeufe (AC-1).
PRUEFLISTE = [
    # test_config_edit_schutz_473.py (AC-12 / AC-16)
    "tests/test_bash_gate_config_lock_418.py",
    "tests/test_bash_gate_state_integrity_410.py",
    "tests/test_edit_gate_ac_check.py",
    "tests/test_edit_gate_framework_source_115.py",
    "tests/test_edit_gate_framework_workflow_322.py",
    "tests/test_edit_gate_no_workflow_override_232.py",
    "tests/test_edit_gate_orchestrator_files.py",
    "tests/test_edit_gate_outside_repo_80.py",
    "tests/test_edit_gate_settings_plugins_543.py",
    "tests/test_edit_gate_spec_freeze_230.py",
    # ... und alle weiteren Dateien der frueheren Auswahl `-k edit_gate`
    "tests/test_adversary_coverage_gate_259.py",
    "tests/test_autonomy_global_481.py",
    "tests/test_bug_typ_entfernt_333.py",
    "tests/test_evidence_gate_447.py",
    "tests/test_gate_event_excerpt_328.py",
    "tests/test_proof_lock_448.py",
    "tests/test_selfexplaining_gates.py",
    "tests/test_spec_freeze_continuation_440.py",
    "tests/test_state_reader_source_416.py",
    # test_phase_listener_followlines_311.py (AC-12)
    "tests/test_phase_listener_go_discussion_170.py",
    "tests/test_phase_listener_restrictions_277.py",
    "tests/test_phase_listener_keyword_guard.py",
    "tests/test_phase_listener_dropped_approval_90.py",
    # test_bash_gate_erkennung_299.py (AC-20)
    "tests/test_git_invocation_detection.py",
    "tests/test_bash_gate_false_positives.py",
    "tests/test_bash_gate_freetext_fixes_64_75.py",
    "tests/test_bash_gate_worktree_commit_155.py",
    # test_allowlist_haertung_437.py (AC-5)
    "tests/test_always_allowed_worktree_409.py",
    # test_release_tested_proof_633.py (AC-7, Waechter aus #93)
    "tests/test_release_check_93.py",
]


def _probleme(dateien: list) -> list:
    """Liefert je Datei einen Befund, wenn sie fehlt oder pytest aus ihr
    keinen Test einsammelt. Ein einziger Unterprozess fuer alle Dateien."""
    probleme = [f"{d}: Datei fehlt" for d in dateien if not (REPO_ROOT / d).is_file()]
    vorhanden = [d for d in dateien if (REPO_ROOT / d).is_file()]
    if not vorhanden:
        return probleme
    env = {k: v for k, v in os.environ.items() if not k.startswith("OPENSPEC_")}
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q",
         "-p", "no:cacheprovider", *vorhanden],
        cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=300,
    )
    ids = [ln.split("::", 1)[0] for ln in proc.stdout.splitlines() if "::" in ln]
    for d in vorhanden:
        if d not in ids:
            probleme.append(f"{d}: nicht eingesammelt (rc={proc.returncode})")
    if proc.returncode != 0 and not probleme:
        probleme.append(f"Einsammeln rot (rc={proc.returncode}):\n{proc.stdout[-2000:]}")
    return probleme


def test_frueher_doppelt_gestartete_dateien_werden_eingesammelt():
    """AC-2: jede Zieldatei existiert und liefert beim Einsammeln Tests."""
    probleme = _probleme(PRUEFLISTE)
    assert not probleme, "Fehlt im Gesamtlauf:\n" + "\n".join(probleme)


def test_pruefung_erkennt_fehlende_datei():
    """AC-2: die Pruefung schlaegt an, wenn eine Datei der Liste fehlt."""
    probleme = _probleme(["tests/test_gibt_es_nicht_605.py", PRUEFLISTE[0]])
    assert probleme == ["tests/test_gibt_es_nicht_605.py: Datei fehlt"]
