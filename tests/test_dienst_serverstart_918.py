"""Dienst-Serverstart (Issue #918), Spec docs/specs/fast/dienst-serverstart-918.md (AC-1 bis AC-6)."""

import json
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_ort_585 import _bridge_env, _calls  # noqa: E402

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
    print(json.dumps({{"result": {{"pane": {{"pane_id": args[-1], "cwd": os.environ.get("FAKE_CWD", "/srv/x")}}}}}}))
elif kind == ["pane", "run"]:
    sys.exit(int(os.environ.get("FAKE_RUN_EXIT", "0")))
elif kind == ["agent", "list"]:
    agents = [{{"pane_id": "r-p1", "agent": "claude", "agent_status": "idle"}}]
    if os.environ.get("FAKE_NO_AGENT"):
        agents = [{{"pane_id": "andere", "agent": "claude"}}]
    print(json.dumps({{"result": {{"agents": agents}}}}))
sys.exit(0)
"""


@pytest.fixture
def bridge(tmp_path, monkeypatch):
    exe = tmp_path / "herdr-fake-918"
    exe.write_text(FAKE_HERDR.format(py=sys.executable))
    exe.chmod(0o755)
    b = _bridge_env(tmp_path, monkeypatch)
    monkeypatch.setenv("HERDR_BIN_PATH", str(exe))
    monkeypatch.setenv("FAKE_CWD", "/srv/x")
    monkeypatch.setattr(b, "SS_VERIFY_DELAY_S", 0.05)
    monkeypatch.setattr(b, "SS_AGENT_WAIT_S", 0.3)
    return b


def _run_command(tmp_path):
    runs = [c for c in _calls(tmp_path) if "run" in c and "pane" in c]
    return runs[0][-1] if runs else None


def test_ac1_linux_ohne_taskpolicy_nimmt_nice(tmp_path, monkeypatch, bridge):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    ok, reason = bridge.start_session_remote("hallo", "/srv/x", "#1", None)
    assert ok, reason
    cmd = _run_command(tmp_path)
    assert cmd.startswith("nice -n 10 claude ") and "taskpolicy" not in cmd, cmd


def test_ac1_eigener_mac_mit_taskpolicy(tmp_path, monkeypatch, bridge):
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/sbin/taskpolicy")
    ok, reason = bridge.start_session_remote("hallo", "/srv/x", "#1", None)
    assert ok, reason
    assert _run_command(tmp_path).startswith("taskpolicy -b claude ")


def test_ac1_mac_ziel_bleibt_taskpolicy(tmp_path, monkeypatch, bridge):
    monkeypatch.setenv("FAKE_CWD", "/Users/hem/Developer/x")
    monkeypatch.setattr(shutil, "which", lambda name: None)  # lokal egal
    ok, reason = bridge.start_session_remote("hallo", "/Users/hem/Developer/x", "#1", "iMac")
    assert ok, reason
    assert _run_command(tmp_path).startswith("taskpolicy -b claude ")


def test_ac2_erfolg_erst_nach_agent_list(tmp_path, bridge, monkeypatch):
    ok, reason = bridge.start_session_remote("hallo", "/srv/x", "#1", None)
    assert ok, reason
    kinds = [c[:2] for c in _calls(tmp_path)]
    assert ["agent", "list"] in kinds


def test_ac2_agent_list_mit_machine(tmp_path, bridge, monkeypatch):
    monkeypatch.setenv("FAKE_CWD", "/Users/hem/Developer/x")
    ok, reason = bridge.start_session_remote("hallo", "/Users/hem/Developer/x", "#1", "iMac")
    assert ok, reason
    lists = [c for c in _calls(tmp_path) if "agent" in c and "list" in c]
    assert lists and lists[0][:2] == ["--machine", "iMac"]


def test_ac3_kein_agent_schliesst_bereich(tmp_path, monkeypatch, bridge):
    monkeypatch.setenv("FAKE_NO_AGENT", "1")
    ok, reason = bridge.start_session_remote("hallo", "/srv/x", "#1", None)
    assert ok is False
    assert "kein Claude-Agent in r-p1" in reason and "r-w1 geschlossen" in reason, reason
    closes = [c for c in _calls(tmp_path) if c[:2] == ["workspace", "close"]]
    assert closes and closes[0][-1] == "r-w1"


def test_ac4_pane_run_scheitert_schliesst(tmp_path, monkeypatch, bridge):
    monkeypatch.setenv("FAKE_RUN_EXIT", "3")
    ok, reason = bridge.start_session_remote("hallo", "/srv/x", "#1", None)
    assert ok is False and "geschlossen" in reason
    assert any(c[:2] == ["workspace", "close"] for c in _calls(tmp_path))
