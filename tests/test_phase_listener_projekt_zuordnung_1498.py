"""#1498: 'approved' gilt nur dem Workflow des Projekts, in dem die Sitzung steht.

Zeigt CLAUDE_PROJECT_DIR (Hook-Umgebung) auf ein anderes Projekt als das `cwd` der
Sitzung, darf die Freigabe keinen Workflow des fremden Projekts setzen."""
import json
import os
import subprocess
import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
WF = "wf-1498"


def _project(path: Path, with_wf: bool) -> Path:
    (path / ".git").mkdir(parents=True)
    wf_dir = path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True)
    if with_wf:
        (wf_dir / f"{WF}.json").write_text(json.dumps({
            "name": WF, "workflow_type": "feature",
            "current_phase": "phase3_spec", "spec_approved": False}))
    return path


def _run(env_project: Path, session_cwd: Path, prompt="approved"):
    env = dict(os.environ)
    env.update({"CLAUDE_PROJECT_DIR": str(env_project), "OPENSPEC_ACTIVE_WORKFLOW": WF,
                "HOME": str(env_project / "_home")})
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "phase_listener.py")],
        input=json.dumps({"prompt": prompt, "cwd": str(session_cwd)}),
        capture_output=True, text=True, env=env, cwd=str(env_project))


def _approved(p: Path) -> bool:
    return json.loads((p / ".claude" / "workflows" / f"{WF}.json").read_text())["spec_approved"]


def test_fremdes_projekt_wird_nicht_freigegeben(tmp_path):
    a = _project(tmp_path / "a", True)
    b = _project(tmp_path / "b", False)
    res = _run(a, b)
    assert not _approved(a), res.stdout + res.stderr
    assert "anderen Projekt" in (res.stdout + res.stderr)


def test_gleiches_projekt_wird_freigegeben(tmp_path):
    a = _project(tmp_path / "a", True)
    _run(a, a)
    assert _approved(a)


def test_unterordner_desselben_projekts_wird_freigegeben(tmp_path):
    a = _project(tmp_path / "a", True)
    sub = a / "src"
    sub.mkdir()
    _run(a, sub)
    assert _approved(a)


def test_stop_lock_wirkt_trotz_projektabweichung(tmp_path):
    a = _project(tmp_path / "a", True)
    b = _project(tmp_path / "b", False)
    _run(a, b, prompt="stop")
    lock = b / ".claude" / "stop_lock.json"
    alock = a / ".claude" / "stop_lock.json"
    assert (lock.exists() and json.loads(lock.read_text()).get("enabled")) or \
           (alock.exists() and json.loads(alock.read_text()).get("enabled"))

