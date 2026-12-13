"""Issue #886: Ein Start ist nicht immer eine Uebergabe.

`start_session(..., handoff=False)` setzt in keinem der drei Wege (Arbeitsbereich, Tab, Split)
`--env OPENSPEC_HANDOFF_PREV_PANE=...`; Standard bleibt unveraendert. Der Dirigent startet damit
Geschwister, die ihn nicht als Vorgaengerin schliessen.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "core" / "hooks"))
import herdr_bridge as hb  # noqa: E402

OWN = "wOWN:p1"
NEW = "wNEW:p1"


def _cp(out=""):
    return subprocess.CompletedProcess([], 0, stdout=out, stderr="")


def _ws_json():
    return json.dumps({"result": {"workspace": {"workspace_id": "wNEW"},
                                  "root_pane": {"pane_id": NEW}}})


def _tab_json():
    return json.dumps({"result": {"tab": {"tab_id": "wX:t2"}, "root_pane": {"pane_id": NEW}}})


def _split_json():
    return json.dumps({"result": {"pane": {"pane_id": NEW}}})


@pytest.fixture
def calls(monkeypatch, tmp_path):
    rec = []

    def fake_call(binary, argv, timeout):
        rec.append(list(argv))
        key = " ".join(argv[:2])
        if key == "workspace create":
            return (_cp(_ws_json()) if fake_call.mode == "workspace"
                    else subprocess.CompletedProcess([], 1, "", ""))
        if key == "pane split":
            return _cp(_split_json())
        return _cp("{}")

    def fake_quick(binary, argv, timeout, with_err=False):
        rec.append(list(argv))
        if argv[:2] == ["tab", "create"]:
            return (0, _tab_json()) if fake_call.mode == "tab" else (1, "")
        return (0, "{}")

    fake_call.mode = "workspace"
    monkeypatch.setattr(hb, "_pane", lambda: OWN)
    monkeypatch.setattr(hb, "_binary", lambda: "herdr")
    monkeypatch.setattr(hb, "_pp_call", fake_call)
    monkeypatch.setattr(hb, "_pp_quick", fake_quick)
    monkeypatch.setattr(hb, "_pp_log", lambda *a, **k: None)
    monkeypatch.setattr(hb, "ensure_plugin_enabled", lambda cwd: None)
    monkeypatch.setattr(hb, "_ss_verified",
                        lambda binary, new, ok, reason, info, closer, log=False: (True, reason))
    monkeypatch.setattr(hb, "_record_started", lambda *a, **k: None)
    monkeypatch.setenv("HERDR_WORKSPACE_ID", "wX")
    rec_mode = fake_call
    rec_mode.rec = rec
    return rec_mode


def _create_calls(rec, verb):
    return [c for c in rec if c[:2] == verb]


def _env_values(argv):
    return [argv[i + 1] for i, a in enumerate(argv) if a == "--env" and i + 1 < len(argv)]


@pytest.mark.parametrize("mode,verb", [("workspace", ["workspace", "create"]),
                                       ("tab", ["tab", "create"]),
                                       ("split", ["pane", "split"])])
def test_handoff_false_setzt_keinen_vermerk(calls, tmp_path, mode, verb):
    calls.mode = mode
    ok, _ = hb.start_session("p", tmp_path, label="#1", workspace=True, handoff=False)
    assert ok
    found = _create_calls(calls.rec, verb)
    assert found, calls.rec
    for argv in found:
        assert _env_values(argv) == [], argv
        assert not any("OPENSPEC_HANDOFF_PREV_PANE" in a for a in argv), argv
    assert not any(hb.HANDOFF_ENV in a for argv in calls.rec for a in argv), calls.rec


@pytest.mark.parametrize("mode,verb", [("workspace", ["workspace", "create"]),
                                       ("tab", ["tab", "create"]),
                                       ("split", ["pane", "split"])])
def test_standard_setzt_vermerk_unveraendert(calls, tmp_path, mode, verb):
    calls.mode = mode
    ok, _ = hb.start_session("p", tmp_path, label="#1", workspace=True)
    assert ok
    found = _create_calls(calls.rec, verb)
    assert found and _env_values(found[-1]) == [f"{hb.HANDOFF_ENV}={OWN}"], calls.rec


def test_dirigent_anleitung_ruft_mit_handoff_false():
    text = (ROOT / "core" / "commands" / "dirigent.md").read_text()
    assert "handoff=False" in text


def test_workflow_handoff_uebergibt_nie_handoff_false():
    text = (ROOT / "core" / "hooks" / "workflow.py").read_text()
    assert "handoff=False" not in text
