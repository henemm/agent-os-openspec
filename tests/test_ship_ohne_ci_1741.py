"""#1741: Ohne CI (`none`) merged ship.py nur mit Zeile `Tests lokal:` im PR-Text; mit CI unveraendert."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SHIP_PY = Path(__file__).resolve().parent.parent / "scripts" / "ship.py"
spec = importlib.util.spec_from_file_location("ship_ohne_ci_1741", SHIP_PY)
ship = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ship)


def _cp(out="", rc=0):
    return subprocess.CompletedProcess([], rc, out, "")


class FakeGh:
    def __init__(self, body):
        self.body, self.calls = body, []

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ("auth", "status"):
            return _cp()
        if args[:2] == ("pr", "list"):
            return _cp(json.dumps([{"number": 42, "url": "https://x/pull/42",
                                    "isDraft": False, "baseRefName": "main"}]))
        if args[:2] == ("pr", "view"):
            if "body" in args:
                return _cp(json.dumps({"body": self.body}))
            return _cp(json.dumps({"statusCheckRollup": [], "mergeable": "MERGEABLE",
                                   "isDraft": False, "headRefName": "feat",
                                   "url": "https://x/pull/42"}))
        return _cp()

    def merged(self):
        return any(c[:2] == ("pr", "merge") for c in self.calls)


@pytest.fixture
def run(monkeypatch):
    def go(state, body):
        gh = FakeGh(body)
        monkeypatch.setattr(ship, "_gh", gh)
        monkeypatch.setattr(ship, "_shipping_workflow", lambda: None)
        monkeypatch.setattr(ship, "_git", lambda *a: _cp())
        monkeypatch.setattr(ship, "current_branch", lambda: "feat")
        monkeypatch.setattr(ship, "default_branch", lambda: "main")
        monkeypatch.setattr(ship, "push", lambda b: True)
        monkeypatch.setattr(ship.shutil, "which", lambda n: "/usr/bin/" + n)
        monkeypatch.setattr(ship, "wait_ci", lambda n, t, i: (
            state, [], {"mergeable": "MERGEABLE", "isDraft": False}))
        monkeypatch.setattr(ship, "update_gate", lambda *a: None)
        monkeypatch.setattr(ship, "ship_status", lambda *a, **k: None)
        monkeypatch.setattr(ship, "start_plugin_refresh", lambda *a, **k: True)
        rc = ship.main(["--merge", "squash"])
        return rc, gh
    return go


def test_ohne_ci_ohne_zeile_kein_merge(run, capsys):
    rc, gh = run("none", "Closes #5\n\nText")
    assert rc == 1 and not gh.merged()
    assert "MERGED=no" in capsys.readouterr().out


def test_ohne_ci_mit_zeile_merged(run):
    rc, gh = run("none", "Closes #5\n\nTests lokal: pytest -q -> 12 passed")
    assert rc == 0 and gh.merged()


def test_zeile_ohne_inhalt_zaehlt_nicht(run):
    rc, gh = run("none", "Closes #5\n\nTests lokal:\n")
    assert rc == 1 and not gh.merged()


def test_mit_ci_gruen_ohne_zeile_merged(run):
    rc, gh = run("green", "Closes #5")
    assert rc == 0 and gh.merged()
