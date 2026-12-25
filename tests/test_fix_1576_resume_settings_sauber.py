"""#1576: Fortsetzen im Hauptordner hält eine versionierte settings.local.json sauber.

Spec: docs/specs/fast/resume-schreibt-settings-nicht.md
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS = Path(__file__).resolve().parent.parent / "core" / "hooks"
sys.path.insert(0, str(HOOKS))

import hook_utils  # noqa: E402
import workflow as wf  # noqa: E402

NAME = "fix-9999-demo"


def _git(root, *a):
    subprocess.run(["git", "-C", str(root), *a], check=True, capture_output=True)


def _projekt(tmp_path, monkeypatch, inhalt, tracked, sid="abc123"):
    root = tmp_path / "proj"
    (root / ".claude").mkdir(parents=True)
    _git(root, "init", "-q")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    f = root / ".claude" / "settings.local.json"
    f.write_text(inhalt)
    if tracked:
        _git(root, "add", "-f", ".claude/settings.local.json")
        _git(root, "commit", "-q", "-m", "init")
    monkeypatch.setattr(wf, "find_project_root", lambda: root)
    monkeypatch.setattr(hook_utils, "find_project_root", lambda: root)
    monkeypatch.setattr(wf, "_worktree_root_if_any", lambda: None)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    if sid:
        monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", sid)
    return root, f


def _status(root):
    return subprocess.run(["git", "-C", str(root), "status", "--porcelain",
                           "--untracked-files=no"], capture_output=True, text=True).stdout


def test_ac1_versionierte_datei_bleibt_sauber(tmp_path, monkeypatch):
    root, f = _projekt(tmp_path, monkeypatch, "{}\n", tracked=True)
    wf._persist_env(NAME)
    assert _status(root) == ""
    zeiger = list((root / ".claude" / "active_workflows").glob("*.json"))
    assert zeiger and json.loads(zeiger[0].read_text())["name"] == NAME


def test_ac2_unversionierte_datei_wird_geschrieben(tmp_path, monkeypatch):
    root, f = _projekt(tmp_path, monkeypatch, "{}\n", tracked=False)
    wf._persist_env(NAME)
    assert json.loads(f.read_text())["env"]["OPENSPEC_ACTIVE_WORKFLOW"] == NAME


def test_ac3_ohne_kennung_wird_geschrieben(tmp_path, monkeypatch):
    root, f = _projekt(tmp_path, monkeypatch, "{}\n", tracked=True, sid=None)
    wf._persist_env(NAME)
    assert json.loads(f.read_text())["env"]["OPENSPEC_ACTIVE_WORKFLOW"] == NAME


@pytest.mark.parametrize("ende", ["\n", ""])
def test_ac4_zeilenende_bleibt(tmp_path, monkeypatch, ende):
    root, f = _projekt(tmp_path, monkeypatch, "{}" + ende, tracked=False)
    wf._persist_env(NAME)
    assert f.read_text().endswith("\n") == bool(ende)
    wf._persist_env(None)
    assert f.read_text().endswith("\n") == bool(ende)


def test_ac5_hin_und_zurueck_ist_gleich(tmp_path, monkeypatch):
    root, f = _projekt(tmp_path, monkeypatch, "{\n  \"a\": 1\n}\n", tracked=True, sid=None)
    wf._persist_env(NAME)
    wf._persist_env(None)
    assert _status(root) == ""
