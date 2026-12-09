"""#791: `ship.wait_ci` darf bei leerem Rollup nur bei wirklich fehlender Pipeline `none` melden.

`ship._gh` ist ersetzt, `time.sleep` stellt eine Fake-Uhr vor. Kein Netz, kein echtes gh.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SHIP_PY = Path(__file__).resolve().parent.parent / "scripts" / "ship.py"


def _load_ship():
    spec = importlib.util.spec_from_file_location("ship_ci_none_791", SHIP_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship = _load_ship()

GREEN = [{"__typename": "CheckRun", "name": "t", "status": "COMPLETED", "conclusion": "SUCCESS"}]


class Gh:
    """Fake für gh: `pr view` liefert Rollups der Reihe nach, `run list` eine feste Antwort."""

    def __init__(self, rollups, runs_rc=0, runs_out="[]"):
        self.rollups = list(rollups)
        self.runs_rc, self.runs_out = runs_rc, runs_out
        self.calls: list[tuple[str, ...]] = []

    def __call__(self, *args):
        self.calls.append(args)
        if args[:2] == ("pr", "view"):
            roll = self.rollups.pop(0) if len(self.rollups) > 1 else self.rollups[0]
            body = {"statusCheckRollup": roll, "headRefName": "feat-x"}
            return subprocess.CompletedProcess(args, 0, json.dumps(body), "")
        if args[:2] == ("run", "list"):
            return subprocess.CompletedProcess(args, self.runs_rc, self.runs_out, "")
        return subprocess.CompletedProcess(args, 0, "", "")


@pytest.fixture
def clock(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(ship.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(ship.time, "sleep", lambda s: now.__setitem__(0, now[0] + s))
    return now


def _use(monkeypatch, gh):
    monkeypatch.setattr(ship, "_gh", gh)
    return gh


def test_ac1_lauf_vorhanden_wartet_bis_timeout(monkeypatch, clock):
    _use(monkeypatch, Gh([[]], runs_out='[{"status": "queued"}]'))
    state, _, _ = ship.wait_ci(1, timeout_s=300, interval_s=10)
    assert state == "timeout"


def test_ac2_kein_lauf_ist_none(monkeypatch, clock):
    gh = _use(monkeypatch, Gh([[]], runs_out="[]"))
    state, _, _ = ship.wait_ci(1, timeout_s=300, interval_s=10)
    assert state == "none"
    assert any(c[:2] == ("run", "list") and "feat-x" in c for c in gh.calls)


@pytest.mark.parametrize("rc,out", [(1, ""), (0, "kein json")])
def test_ac3_fehlschlag_der_abfrage_ist_nicht_none(monkeypatch, clock, rc, out):
    _use(monkeypatch, Gh([[]], runs_rc=rc, runs_out=out))
    state, _, _ = ship.wait_ci(1, timeout_s=300, interval_s=10)
    assert state == "timeout"


def test_ac4_lauf_registriert_sich_waehrend_des_wartens(monkeypatch, clock):
    rollups = [[]] * 12 + [GREEN]
    _use(monkeypatch, Gh(rollups, runs_out='[{"status": "queued"}]'))
    state, _, _ = ship.wait_ci(1, timeout_s=300, interval_s=10)
    assert state == "green"
