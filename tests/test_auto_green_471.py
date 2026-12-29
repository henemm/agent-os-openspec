"""Automatische GREEN-Freigabe im Auto-Modus (Issue #471) — Tests zu AC-1 bis AC-21.

Spec: docs/specs/feat-471-auto-green.md

Festgelegte Vertraege (die Spec nennt sie nur sinngemaess):
- `workflow.py auto-green`: stdout enthaelt eine Zeile `AUTO_GREEN=done|human` und eine
  Zeile `REASON=...`, Exit immer 0; bei `human` bleibt die State-Datei byte-identisch.
- Bei `done`: `green_approved=True`, genau ein neuer `approvals`-Eintrag
  (gate="green", by="auto", mode="auto", `at` ISO-Zeitstempel,
  `evidence == {"artifact": <Pfad des juengsten test_output-Artefakts, wie registriert>}`),
  Phase bleibt `phase6_implement`, keine Marker-/Lock-Datei.
- `post_implementation_gate.py` ruft im Auto-Modus `workflow.autonomy_mode()` (lazy Import);
  bei Ausnahme gilt `manual`.
- Bewertet wird das juengste `test_output`-Artefakt der Phase `phase6_implement` mit
  `qa_gate.validate_test_output(filepath, trusted=False)` (Alters- und Groessenpruefung aktiv);
  bei Symlink/ausserhalb des Projekts/keiner regulaeren Datei wird `validate_test_output` gar
  nicht aufgerufen. Zusaetzlich gilt eine FAILED/ERROR-Zeile (Zeilenanfang oder pytest-Ergebnis
  einer Testzeile) als rot, auch bei einer "0 failed"-Summary.

Fehlende Funktionen erscheinen pro Test als FAIL (Imports erst im Testkoerper bzw. Subprozess).
"""

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
LISTENER_PY = HOOKS_DIR / "phase_listener.py"

WF = "feat-471-demo"
WF_CREATED = "2026-10-28T10:00:00.000000"
REL_GREEN = "logs/green-test.log"
REL_RED = "logs/red-test.log"

PYTEST_GREEN = (
    "============================= test session starts ==============================\n"
    "platform linux -- Python 3.11.9, pytest-8.2.0, pluggy-1.5.0\n"
    "rootdir: /work/demo\n"
    "collected 3 items\n"
    "\n"
    "tests/test_demo.py::test_alpha PASSED                                    [ 33%]\n"
    "tests/test_demo.py::test_beta PASSED                                     [ 66%]\n"
    "tests/test_demo.py::test_gamma PASSED                                    [100%]\n"
    "\n"
    "============================== 3 passed in 0.12s ===============================\n"
)

PYTEST_RED = (
    "============================= test session starts ==============================\n"
    "platform linux -- Python 3.11.9, pytest-8.2.0, pluggy-1.5.0\n"
    "rootdir: /work/demo\n"
    "collected 3 items\n"
    "\n"
    "tests/test_demo.py::test_alpha PASSED                                    [ 33%]\n"
    "tests/test_demo.py::test_beta FAILED                                     [ 66%]\n"
    "tests/test_demo.py::test_gamma PASSED                                    [100%]\n"
    "\n"
    "=================================== FAILURES ===================================\n"
    "___________________________________ test_beta __________________________________\n"
    "\n"
    "    def test_beta():\n"
    ">       assert compute() == 2\n"
    "E       assert 1 == 2\n"
    "\n"
    "tests/test_demo.py:9: AssertionError\n"
    "=========================== short test summary info ============================\n"
    "FAILED tests/test_demo.py::test_beta - assert 1 == 2\n"
    "========================= 1 failed, 2 passed in 0.15s ==========================\n"
)


# --- Helpers ---------------------------------------------------------------

def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    return env


def _wf_path(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF}.json"


def _state(proj: Path) -> dict:
    return json.loads(_wf_path(proj).read_text())


def _write_state(proj: Path, **fields) -> None:
    data = _state(proj)
    data.update(fields)
    _wf_path(proj).write_text(json.dumps(data))


def _artifact(path: str, *, type_: str = "test_output", phase: str = "phase6_implement") -> dict:
    return {"type": type_, "path": path, "description": "pytest run", "phase": phase,
            "created": datetime.now().isoformat()}


def _project(tmp_path: Path, *, mode: "str | None" = "auto", phase: str = "phase6_implement",
             red_done: bool = True, green_content: "str | None" = PYTEST_GREEN,
             artifacts: "list | None" = None, green_approved: bool = False) -> Path:
    """Temp-Projekt im Happy-Path-Zustand (Auto-Modus, phase6, RED belegt, GREEN-Artefakt)."""
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / "_home").mkdir()
    if mode is not None:
        (proj / "openspec.yaml").write_text(f"autonomy:\n  mode: {mode}\n")
    (proj / "logs").mkdir()
    if green_content is not None:
        (proj / REL_GREEN).write_text(green_content)
    if artifacts is None:
        artifacts = [_artifact(REL_RED, phase="phase5_tdd_red"), _artifact(REL_GREEN)]
    _wf_path(proj).write_text(json.dumps({
        "name": WF, "workflow_type": "feature", "current_phase": phase,
        "created": WF_CREATED, "spec_file": "docs/specs/demo.md", "spec_approved": True,
        "red_test_done": red_done, "green_approved": green_approved,
        "test_artifacts": artifacts, "phase_transitions": [], "phase_log": [],
        "approvals": [],
    }))
    (proj / ".claude" / "active_workflow").write_text(WF)
    return proj


def _cli(args, proj: Path, active: str = WF, script: Path = WORKFLOW_PY):
    env = _env(proj)
    if active:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = active
    return subprocess.run([sys.executable, str(script), *args],
                          capture_output=True, text=True, env=env,
                          cwd=str(proj), timeout=60)


def _auto_green(proj: Path, active: str = WF):
    res = _cli(["auto-green"], proj, active=active)
    assert res.returncode == 0, (
        f"auto-green muss immer Exit 0 liefern: rc={res.returncode} "
        f"stdout={res.stdout!r} stderr={res.stderr!r}"
    )
    m = re.search(r"^AUTO_GREEN=(\w+)\s*$", res.stdout, re.M)
    assert m, f"Zeile AUTO_GREEN=... fehlt: stdout={res.stdout!r} stderr={res.stderr!r}"
    assert re.search(r"^REASON=.+$", res.stdout, re.M), res.stdout
    return m.group(1), res


def _assert_human_unchanged(proj: Path, active: str = WF) -> None:
    sp = _wf_path(proj)
    before = sp.read_bytes() if sp.exists() else None
    verdict, res = _auto_green(proj, active=active)
    assert verdict == "human", res.stdout
    after = sp.read_bytes() if sp.exists() else None
    assert after == before, "State darf bei human nicht veraendert werden"


def _lock_path(proj: Path) -> Path:
    return proj / ".claude" / f"pending_validation_{WF}.json"


def _marker_path(proj: Path) -> Path:
    return proj / ".claude" / f"user_approved_validation_{WF}"


def _write_lock(proj: Path, created: float) -> Path:
    path = _lock_path(proj)
    path.write_text(json.dumps({
        "workflow": WF, "workflow_created": WF_CREATED,
        "created": created, "created_iso": "irrelevant",
    }))
    return path


def _run_hook(script: Path, proj: Path, payload: dict) -> subprocess.CompletedProcess:
    env = _env(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = WF
    return subprocess.run([sys.executable, str(script)], input=json.dumps(payload),
                          capture_output=True, text=True, env=env,
                          cwd=str(proj), timeout=60)


# --- AC-1 -------------------------------------------------------------------


# --- AC-2 -------------------------------------------------------------------


# --- AC-3 -------------------------------------------------------------------


# --- AC-4 -------------------------------------------------------------------


# --- AC-5 -------------------------------------------------------------------


# --- AC-6 -------------------------------------------------------------------


# --- AC-7 -------------------------------------------------------------------


# --- AC-8 -------------------------------------------------------------------


# --- AC-9 -------------------------------------------------------------------


# --- AC-10 ------------------------------------------------------------------


# --- AC-11 ------------------------------------------------------------------


# --- AC-12 ------------------------------------------------------------------


# --- AC-13 ------------------------------------------------------------------


# --- AC-14 ------------------------------------------------------------------

_GATE_WRAPPER = """\
import sys, runpy
sys.path.insert(0, {hooks!r})
import workflow
def _boom(*a, **k):
    raise RuntimeError("autonomy_mode kaputt")
workflow.autonomy_mode = _boom
sys.argv = [{gate!r}]
runpy.run_path({gate!r}, run_name="__main__")
"""


# --- AC-15 ------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["manual", "auto"])
def test_listener_go_still_works(tmp_path, mode):
    """AC-15: `go` setzt green_approved und den Marker (bei Lock) in beiden Modi."""
    proj = _project(tmp_path, mode=mode)
    lock = _write_lock(proj, created=987654.321)
    res = _run_hook(LISTENER_PY, proj, {"prompt": "go"})
    assert res.returncode == 0, res.stderr
    assert _state(proj)["green_approved"] is True
    marker = _marker_path(proj)
    assert marker.exists()
    assert marker.read_text().strip() == str(json.loads(lock.read_text())["created"])


# --- AC-17 ------------------------------------------------------------------


# --- AC-18 ------------------------------------------------------------------


# --- AC-19 ------------------------------------------------------------------


# --- AC-20 ------------------------------------------------------------------


# --- AC-21 ------------------------------------------------------------------

_SPY_WRAPPER = """\
import sys, runpy
sys.path.insert(0, {hooks!r})
import qa_gate
_orig = qa_gate.validate_test_output
def _spy(*a, **k):
    with open({sentinel!r}, "a") as fh:
        fh.write(repr(a) + "\\n")
    return _orig(*a, **k)
qa_gate.validate_test_output = _spy
sys.argv = [{wf!r}, "auto-green"]
runpy.run_path({wf!r}, run_name="__main__")
"""


def _run_spied_auto_green(proj: Path, tmp_path: Path) -> "tuple[str, Path, subprocess.CompletedProcess]":
    sentinel = tmp_path / "validate_called.txt"
    wrapper = tmp_path / "spy_wrapper.py"
    wrapper.write_text(_SPY_WRAPPER.format(hooks=str(HOOKS_DIR), sentinel=str(sentinel),
                                           wf=str(WORKFLOW_PY)))
    res = _cli([], proj, script=wrapper)
    assert res.returncode == 0, (res.returncode, res.stdout, res.stderr)
    m = re.search(r"^AUTO_GREEN=(\w+)\s*$", res.stdout, re.M)
    assert m, f"Zeile AUTO_GREEN=... fehlt: {res.stdout!r} {res.stderr!r}"
    return m.group(1), sentinel, res


# --- Review-Haertung: Alter, Groesse, FAILED/ERROR-Zeilen -----------------------


_PAD = "platform linux -- Python 3.11.9, pytest-8.2.0, pluggy-1.5.0\nrootdir: /work/demo\n"


