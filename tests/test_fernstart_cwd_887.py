"""Fernstart landet im Projektordner (Issue #887).

Spec: docs/specs/fast/fernstart-projektordner-887.md (AC-1 bis AC-5).

Schnittstellen:
- `herdr_bridge.remote_cwd(cwd)` (rein): `/home/hem/<repo>[/...]` -> `/Users/hem/Developer/<repo>`,
  `/Users/...` und alles andere unveraendert.
- `herdr_bridge.start_session_remote(...)`: uebersetzt vor `workspace create`, prueft vor
  `pane run` per `pane get` den cwd der neuen Pane (`result.pane.cwd`).
"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_ort_585 import _bridge_env, _calls  # noqa: E402

REPO_DIR = "/Users/hem/Developer/henemm-infra"

FAKE_HERDR = """#!{py}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
kind = args[2:4] if args[:1] == ["--machine"] else args[:2]
if kind == ["workspace", "create"]:
    print(json.dumps({{"result": {{"workspace": {{"workspace_id": "r-w1"}},
                                   "root_pane": {{"pane_id": "r-p1"}}}}}}))
elif kind == ["pane", "get"]:
    pane = {{"pane_id": args[-1]}}
    if os.environ.get("FAKE_PANE_CWD"):
        pane["cwd"] = os.environ["FAKE_PANE_CWD"]
    print(json.dumps({{"result": {{"pane": pane}}}}))
    sys.exit(int(os.environ.get("FAKE_GET_EXIT", "0")))
elif kind == ["agent", "list"]:  # #918
    print(json.dumps({{"result": {{"agents": [{{"pane_id": "r-p1", "agent": "claude"}}]}}}}))
sys.exit(0)
"""


@pytest.fixture
def bridge(tmp_path, monkeypatch):
    exe = tmp_path / "herdr-fake-887"
    exe.write_text(FAKE_HERDR.format(py=sys.executable))
    exe.chmod(0o755)
    b = _bridge_env(tmp_path, monkeypatch)
    monkeypatch.setenv("HERDR_BIN_PATH", str(exe))
    return b


def _kinds(tmp_path):
    return [c[2:4] for c in _calls(tmp_path)]


@pytest.mark.parametrize("given,expected", [
    ("/home/hem/henemm-infra", REPO_DIR),
    ("/home/hem/henemm-infra/", REPO_DIR),
    ("/home/hem/agent-os-openspec/.claude/worktrees/x", "/Users/hem/Developer/agent-os-openspec"),
    ("/Users/hem/Developer/henemm-infra", REPO_DIR),
    ("/Users/hem/Developer/henemm-infra/sub", "/Users/hem/Developer/henemm-infra/sub"),
    ("/srv/anders", "/srv/anders"),
])
def test_remote_cwd_translation(given, expected, bridge):
    assert bridge.remote_cwd(given) == expected


def test_workspace_create_gets_translated_cwd(tmp_path, monkeypatch, bridge):
    monkeypatch.setenv("FAKE_PANE_CWD", REPO_DIR)
    ok, reason = bridge.start_session_remote("x", "/home/hem/henemm-infra", "#1", "iMac")
    assert ok, reason
    ws = _calls(tmp_path)[0]
    assert ws[ws.index("--cwd") + 1] == REPO_DIR, ws


def test_cwd_mismatch_closes_before_run(tmp_path, monkeypatch, bridge):
    monkeypatch.setenv("FAKE_PANE_CWD", "/Users/hem")
    ok, reason = bridge.start_session_remote("x", "/home/hem/henemm-infra", "#1", "iMac")
    assert ok is False
    assert "/Users/hem" in reason and REPO_DIR in reason, reason
    kinds = _kinds(tmp_path)
    assert ["pane", "run"] not in kinds, kinds
    assert ["workspace", "close"] in kinds, kinds


def test_cwd_ok_runs(tmp_path, monkeypatch, bridge):
    monkeypatch.setenv("FAKE_PANE_CWD", REPO_DIR)
    ok, reason = bridge.start_session_remote("x", "/home/hem/henemm-infra", "#1", "iMac")
    assert ok, reason
    kinds = _kinds(tmp_path)
    assert kinds.index(["pane", "get"]) < kinds.index(["pane", "run"]), kinds


def test_missing_cwd_value_still_runs(tmp_path, monkeypatch, bridge):
    ok, reason = bridge.start_session_remote("x", "/home/hem/henemm-infra", "#1", "iMac")
    assert ok, reason


def test_pane_get_failure_before_run_closes(tmp_path, monkeypatch, bridge):
    monkeypatch.setenv("FAKE_GET_EXIT", "1")
    ok, reason = bridge.start_session_remote("x", "/home/hem/henemm-infra", "#1", "iMac")
    assert ok is False, reason
    kinds = _kinds(tmp_path)
    assert ["pane", "run"] not in kinds and ["workspace", "close"] in kinds, kinds
