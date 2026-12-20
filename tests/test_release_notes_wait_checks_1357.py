"""Veroeffentlichung haengt nicht mehr: harte Zeitgrenzen (Issue #1357).

`release_notes.wait_checks` darf die Frist auch dann nicht sprengen, wenn
`gh api` haengt oder dauernd fehlschlaegt; der Testjob in `ci.yml` hat eine
Job-Zeitgrenze und pytest eine Zeitgrenze je Test. Haengende Faelle laufen in
einem eigenen Prozess mit harter Obergrenze, damit dieser Test selbst nie haengt.
"""

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
CI_YML = REPO_ROOT / ".github" / "workflows" / "ci.yml"
sys.path.insert(0, str(SCRIPTS))

import release_notes  # noqa: E402

# Obergrenze fuer den Kindprozess: danach gilt der Aufruf als haengend.
# conftest (#860) skaliert sie mit OPENSPEC_TEST_TIMEOUT_FACTOR (Standard 4).
HARD_LIMIT_S = 10
# Toleranz ueber timeout_s hinaus (Prozessstart, Python-Import, Poll-Takt).
TOLERANCE_S = 5


# --- Helfer --------------------------------------------------------------------

def _fake_gh(tmp_path: Path, body: str) -> Path:
    """Legt ein Fake-`gh` in einem eigenen bin-Ordner an und liefert den Ordner."""
    bindir = tmp_path / "bin"
    bindir.mkdir(exist_ok=True)
    gh = bindir / "gh"
    gh.write_text("#!/bin/sh\n" + body + "\n")
    gh.chmod(0o755)
    return bindir


def _run_wait(bindir: Path, timeout_s: int, interval_s: int):
    """Ruft wait_checks in eigenem Prozess; liefert (Ergebnis, Laufzeit).

    Ergebnis None heisst: Kindprozess nach HARD_LIMIT_S abgeschossen (haengt).
    """
    code = ("import sys; sys.path.insert(0, %r); import release_notes; "
            "print(release_notes.wait_checks('abc123', %d, %d))"
            % (str(SCRIPTS), timeout_s, interval_s))
    env = dict(os.environ)
    env["PATH"] = str(bindir) + os.pathsep + env.get("PATH", "")
    env["GITHUB_REPOSITORY"] = "owner/repo"
    start = time.monotonic()
    proc = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, env=env,
                            start_new_session=True)
    try:
        out, _err = proc.communicate(timeout=HARD_LIMIT_S)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        proc.communicate()
        return None, time.monotonic() - start
    return out.strip(), time.monotonic() - start


def _runs(*runs):
    return json.dumps({"check_runs": [dict(name=n, status=s, conclusion=c)
                                      for n, s, c in runs]})


class _Res:
    def __init__(self, stdout: str, returncode: int = 0):
        self.stdout = stdout
        self.stderr = ""
        self.returncode = returncode


def _patch_gh(monkeypatch, answers):
    """Ersetzt subprocess.run/time.sleep in release_notes; liefert die Aufrufliste."""
    calls = {"run": [], "sleep": []}
    answers = list(answers)

    def fake_run(cmd, **kwargs):
        calls["run"].append((cmd, kwargs))
        return _Res(answers.pop(0) if len(answers) > 1 else answers[0])

    monkeypatch.setattr(release_notes.subprocess, "run", fake_run)
    monkeypatch.setattr(release_notes.time, "sleep", lambda s: calls["sleep"].append(s))
    return calls


def _ci():
    return yaml.safe_load(CI_YML.read_text())


def _test_job():
    return _ci()["jobs"]["tests"]


def _step_runs(job):
    return [str(step.get("run", "")) for step in job.get("steps", [])]


# --- AC-1: haengender gh-Aufruf ------------------------------------------------

def test_ac1_haengendes_gh_liefert_timeout_innerhalb_frist(tmp_path):
    bindir = _fake_gh(tmp_path, "exec sleep 60")
    result, elapsed = _run_wait(bindir, timeout_s=3, interval_s=1)
    assert result is not None, f"wait_checks haengt (> {HARD_LIMIT_S} s)"
    assert result == "timeout"
    assert elapsed < 3 + TOLERANCE_S, f"Frist gesprengt: {elapsed:.1f} s"


def test_ac1_gh_aufruf_bekommt_timeout_argument(monkeypatch):
    calls = _patch_gh(monkeypatch, [_runs(("tests", "completed", "success"))])
    assert release_notes.wait_checks("abc", timeout_s=40, interval_s=1) == "green"
    _cmd, kwargs = calls["run"][0]
    assert kwargs.get("timeout") is not None, "gh-Aufruf ohne timeout="
    assert 0 < kwargs["timeout"] <= 40


# --- AC-2: Frist gewinnt auch im Fehlerfall -------------------------------------

def test_ac2_dauerfehler_mit_langem_schlaf_frist_gewinnt(tmp_path):
    bindir = _fake_gh(tmp_path, "exit 1")
    result, elapsed = _run_wait(bindir, timeout_s=2, interval_s=30)
    assert result is not None, f"wait_checks schlaeft ueber die Frist (> {HARD_LIMIT_S} s)"
    assert result == "timeout"
    assert elapsed < 2 + TOLERANCE_S, f"Schlaf nicht gekuerzt: {elapsed:.1f} s"


def test_ac2_schlaf_auf_restzeit_gekuerzt(monkeypatch):
    calls = _patch_gh(monkeypatch, [_runs(("tests", "in_progress", None))])
    clock = {"t": 1000.0}
    monkeypatch.setattr(release_notes.time, "monotonic", lambda: clock["t"])

    def fake_sleep(s):
        calls["sleep"].append(s)
        clock["t"] += s

    monkeypatch.setattr(release_notes.time, "sleep", fake_sleep)
    assert release_notes.wait_checks("abc", timeout_s=10, interval_s=30) == "timeout"
    assert calls["sleep"], "kein Schlaf vor Fristende"
    assert all(s <= 10 for s in calls["sleep"]), f"Schlaf nicht gekuerzt: {calls['sleep']}"


def test_ac2_fuenf_fehler_vor_fristende_bleibt_unknown(tmp_path):
    bindir = _fake_gh(tmp_path, "exit 1")
    result, _elapsed = _run_wait(bindir, timeout_s=60, interval_s=0)
    assert result == "unknown"


# --- AC-4: CLI-Meldung auf stderr ----------------------------------------------

def test_ac4_cli_timeout_meldung(monkeypatch, capsys):
    monkeypatch.setattr(release_notes, "wait_checks", lambda *a, **k: "timeout")
    assert release_notes.main(["wait-checks", "--sha", "abc", "--timeout", "7",
                               "--interval", "1"]) == 0
    out, err = capsys.readouterr()
    assert "CHECKS=timeout" in out.splitlines()
    assert "Pflicht-Checks nach 7 s nicht fertig, Abbruch" in err


def test_ac4_cli_unknown_meldung(monkeypatch, capsys):
    monkeypatch.setattr(release_notes, "wait_checks", lambda *a, **k: "unknown")
    assert release_notes.main(["wait-checks", "--sha", "abc", "--timeout", "7",
                               "--interval", "1"]) == 0
    out, err = capsys.readouterr()
    assert "CHECKS=unknown" in out.splitlines()
    assert "Abfrage der Checks mehrfach fehlgeschlagen" in err


def test_ac4_cli_green_ohne_meldung(monkeypatch, capsys):
    monkeypatch.setattr(release_notes, "wait_checks", lambda *a, **k: "green")
    release_notes.main(["wait-checks", "--sha", "abc"])
    out, err = capsys.readouterr()
    assert out.splitlines() == ["CHECKS=green"]
    assert err == ""


def test_ac4_ci_installiert_pytest_timeout():
    runs = _step_runs(_test_job())
    assert any("pip install" in r and "pytest-timeout" in r for r in runs), \
        "pytest-timeout wird im Testjob nicht installiert"


# --- AC-3: Zeitgrenzen im Testjob ----------------------------------------------

def test_ac3_testjob_hat_timeout_minutes():
    minutes = _test_job().get("timeout-minutes")
    assert minutes is not None, "Testjob ohne timeout-minutes"
    assert int(minutes) <= 30


def test_ac3_jeder_pytest_aufruf_hat_timeout_je_test():
    pytest_runs = [r for r in _step_runs(_test_job()) if "pytest " in r and "pip install" not in r]
    assert pytest_runs, "kein pytest-Aufruf im Testjob gefunden"
    for r in pytest_runs:
        assert "--timeout=300" in r, f"pytest-Aufruf ohne --timeout=300: {r}"
        assert "-n auto" in r, f"Suite nicht mehr parallel: {r}"


# --- AC-5: normaler Ablauf unveraendert ----------------------------------------

def test_ac5_gruen(monkeypatch):
    calls = _patch_gh(monkeypatch, [_runs(("tests", "completed", "success"),
                                          ("lint", "completed", "skipped"))])
    assert release_notes.wait_checks("abc", timeout_s=60, interval_s=1) == "green"
    assert len(calls["run"]) == 1
    assert calls["sleep"] == []


def test_ac5_rot(monkeypatch):
    calls = _patch_gh(monkeypatch, [_runs(("tests", "completed", "failure"))])
    assert release_notes.wait_checks("abc", timeout_s=60, interval_s=1) == "red"
    assert len(calls["run"]) == 1


def test_ac5_pending_dann_gruen(monkeypatch):
    calls = _patch_gh(monkeypatch, [_runs(("tests", "in_progress", None)),
                                    _runs(("tests", "in_progress", None)),
                                    _runs(("tests", "completed", "success"))])
    assert release_notes.wait_checks("abc", timeout_s=60, interval_s=1) == "green"
    assert len(calls["run"]) == 3
    assert len(calls["sleep"]) == 2
    cmd = calls["run"][0][0]
    assert cmd[:2] == ["gh", "api"] and "commits/abc/check-runs" in cmd[2]
