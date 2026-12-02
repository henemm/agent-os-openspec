"""Restbefunde F001/F002 aus der #513-Gegenpruefung (Issue #514).

Spec: docs/specs/feat-514-reconcile-phase-skip.md (AC-19 bis AC-21).

- F001: `hook_utils.workflow_issue_number` nimmt einen Ziffern-String nur bei
  `int(ziffern) > 0` und normalisiert ("007" -> "7"); "0"/"000"/"#0" fallen auf
  die Namensregel zurueck. `workflow.py start --issue 0` ist Exit 1 ohne Workflow.
- F002: `start w1 --issue` ohne Wert und doppeltes `--issue` sind Exit 1 mit
  Meldung, kein Workflow angelegt.

Die int-0-Variante von AC-19 ist schon heute korrekt (int-Pfad prueft > 0);
sie steht im selben Test als Regressionsschutz.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"


def _hook_utils():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import hook_utils  # noqa: PLC0415
    return hook_utils


def _project(root: Path) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    (proj / "_home").mkdir()
    return proj


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    bindir = proj / "_bin"
    bindir.mkdir(exist_ok=True)
    py = bindir / "python3"
    if not py.exists():
        py.symlink_to(sys.executable)
    env["PATH"] = str(bindir)  # kein echtes gh (#490-Titelabruf)
    return env


def _cli(proj: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_env(proj), cwd=str(proj), timeout=60)


def _wf_files(proj: Path) -> list:
    return sorted(p.name for p in (proj / ".claude" / "workflows").glob("*.json"))


# --- AC-19 ------------------------------------------------------------------

def test_workflow_issue_number_requires_positive_and_normalizes():
    hu = _hook_utils()
    for value in ("0", "000", "#0", 0):
        got = hu.workflow_issue_number({"name": "fix-12-a", "issue_number": value})
        assert got == "12", f"issue_number={value!r}: {got!r}"
    assert hu.workflow_issue_number({"name": "fix-12-a", "issue_number": "007"}) == "7"
    assert hu.workflow_issue_number({"name": "fix-12-a", "issue_number": "#007"}) == "7"


# --- AC-20 ------------------------------------------------------------------

def test_start_rejects_issue_zero(tmp_path):
    for i, value in enumerate(("0", "#0", "000")):
        proj = _project(tmp_path / f"zero{i}")
        res = _cli(proj, "start", "login-neu", "--issue", value)
        assert res.returncode == 1, f"--issue {value}: Exit 1 erwartet. {res.stdout!r}"
        assert (res.stderr + res.stdout).strip()
        assert _wf_files(proj) == [], f"--issue {value}: {_wf_files(proj)}"

    proj = _project(tmp_path / "ok")
    res = _cli(proj, "start", "login-neu", "--issue", "77")
    assert res.returncode == 0, res.stderr + res.stdout
    state = json.loads((proj / ".claude" / "workflows" / "login-neu.json").read_text())
    assert state.get("issue_number") == "77"


# --- AC-21 ------------------------------------------------------------------

def test_start_rejects_missing_and_duplicate_issue_value(tmp_path):
    cases = {
        "ohne-wert": ("start", "w1", "--issue"),
        "doppelt": ("start", "w1", "--issue", "5", "--issue", "6"),
        "doppelt-gleich": ("start", "w1", "--issue", "5", "--issue", "5"),
    }
    for label, args in cases.items():
        proj = _project(tmp_path / label)
        res = _cli(proj, *args)
        assert res.returncode == 1, f"{label}: Exit 1 erwartet, war {res.returncode}. " \
                                    f"{res.stdout!r} {res.stderr!r}"
        assert res.stderr.strip(), f"{label}: Meldung erwartet"
        assert _wf_files(proj) == [], f"{label}: {_wf_files(proj)}"
