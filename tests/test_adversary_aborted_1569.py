"""Timeout und Umgebungsfehler zählen im Adversary-Limit nicht (#1569).

Spec: docs/specs/fast/fix-1569-adversary-aborted.md (AC-1 bis AC-5).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
HOOKS = TESTS.parent / "core" / "hooks"
for p in (str(TESTS), str(HOOKS)):
    if p not in sys.path:
        sys.path.insert(0, p)

WORKFLOW_PY = HOOKS / "workflow.py"
WF_NAME = "feat-578-limit-wf"


def _result(verdict: str, source: str = "qa_gate") -> dict:
    return {"at": "2026-12-02T10:00:00", "verdict": verdict, "source": source}


def _results(*verdicts: str) -> list[dict]:
    return [_result(v) for v in verdicts]


def _project(root: Path, active: bool = True, raw_state: str | None = None, **fields) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / "_home").mkdir()
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    data = {"name": WF_NAME, "workflow_type": "feature",
            "current_phase": "phase6b_adversary", "issue_number": "578",
            "created": "2026-12-02T09:00:00",
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    state = wf_dir / f"{WF_NAME}.json"
    state.write_text(raw_state if raw_state is not None else json.dumps(data))
    if active:
        (proj / ".claude" / "active_workflow").write_text(WF_NAME)
    return proj


def _env(proj: Path, active: bool = True) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    if active:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = WF_NAME
    env["HOME"] = str(proj / "_home")
    return env


def _state(proj: Path) -> dict:
    return json.loads((proj / ".claude" / "workflows" / f"{WF_NAME}.json").read_text())


def _cli(proj: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=_env(proj), cwd=str(proj), timeout=60)


@pytest.mark.parametrize("verdict", ["ABORTED:x", "ENV:x"])
def test_ac3_cli_nimmt_aborted_env_an(tmp_path, verdict):
    proj = _project(tmp_path, adversary_results=[])
    res = _cli(proj, "set-verdict", verdict)
    assert res.returncode == 0, res.stderr
    assert [e["verdict"] for e in _state(proj)["adversary_results"]] == [verdict]
    bad = _cli(proj, "set-verdict", "VERIFIED")
    assert bad.returncode != 0


def test_ac4_timeout_ist_aborted_exitcode_bleibt_broken(tmp_path):
    from qa_gate import _judge_run
    out = tmp_path / "o.txt"
    out.write_text("")
    assert _judge_run(1, True, 60, out)[0] == "ABORTED"
    assert _judge_run(1, False, 60, out)[0] == "BROKEN"


def test_ac5_broken_count_ignoriert_aborted_env():
    import workflow
    data = {"adversary_results": _results("BROKEN:a", "ABORTED:t", "ENV:x")}
    assert workflow._broken_count(data) == 1
    assert workflow._second_broken(data) is False
    data2 = {"adversary_results": _results("BROKEN:a", "BROKEN:b", "ABORTED:t")}
    assert workflow._second_broken(data2) is True
