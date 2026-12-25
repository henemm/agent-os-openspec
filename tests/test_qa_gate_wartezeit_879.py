"""TDD RED — Issue #879: Wartezeit auf Rechnersperren zaehlt nicht als BROKEN.

Spec: docs/specs/fast/qa-gate-wartezeit-879.md (AC-1 bis AC-5). Echte Subprozesse
gegen eine Wegwerf-Sandbox (Muster: test_qa_gate_run_345.py).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_qa_gate_run_345 import (  # noqa: E402,F401
    STAMP, _configure, _hook, _out, _state, _verdict, project,
)

GREEN = "echo '3 passed in 0.1s'"


def _run(root, cmd, **cfg):
    _configure(root, cmd, **cfg)
    return _hook(root, "qa_gate.py", ["--run"], timeout=60)


def test_ac1_wartezeit_zaehlt_nicht_gegen_run_timeout(project):
    cmd = 'sleep 3; touch "$QA_GATE_START_FILE"; ' + GREEN
    r = _run(project, cmd, start_signal=True, run_timeout=2, wait_timeout=30)
    assert r.returncode == 0, _out(r)
    assert _verdict(project).startswith("VERIFIED:"), _out(r)


def test_ac2_ende_vor_start_ist_nicht_gelaufen(project):
    r = _run(project, "exit 1", start_signal=True, run_timeout=5, wait_timeout=30)
    assert r.returncode == 3, _out(r)
    assert "NICHT GELAUFEN" in _out(r)
    assert not _verdict(project)
    assert STAMP not in _state(project)


def test_ac3_haenger_nach_start_bleibt_broken(project):
    cmd = 'touch "$QA_GATE_START_FILE"; sleep 30'
    r = _run(project, cmd, start_signal=True, run_timeout=1, wait_timeout=30)
    assert r.returncode == 1, _out(r)
    assert _verdict(project).startswith("ABORTED:Timeout"), _out(r)


def test_ac3_exit_fehler_nach_start_bleibt_broken(project):
    cmd = 'touch "$QA_GATE_START_FILE"; echo "1 failed"; exit 1'
    r = _run(project, cmd, start_signal=True, run_timeout=5, wait_timeout=30)
    assert r.returncode == 1, _out(r)
    assert _verdict(project).startswith("BROKEN:"), _out(r)


def test_ac4_wartegrenze_ist_nicht_gelaufen_mit_klarer_meldung(project):
    r = _run(project, "sleep 30", start_signal=True, run_timeout=5, wait_timeout=1)
    assert r.returncode == 3, _out(r)
    assert "NICHT GELAUFEN" in _out(r) and "wait_timeout" in _out(r)
    assert not _verdict(project)


def test_ac5_ohne_optin_wie_bisher(project):
    cmd = 'test -z "${QA_GATE_START_FILE:-}" && sleep 3; ' + GREEN
    r = _run(project, cmd, run_timeout=1)
    assert r.returncode == 1, _out(r)
    assert _verdict(project).startswith("ABORTED:Timeout"), _out(r)
