"""Tests fuer #939: Test-Simulatoren nach Ticket-Abschluss loeschen.

simctl wird komplett simuliert; es werden keine echten Geraete angefasst.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

import sim_cleanup  # noqa: E402

NOW = datetime(2026, 12, 15, 12, 0, 0, tzinfo=timezone.utc)
WF = "sim-cleanup-939"
TYPE = "com.apple.CoreSimulator.SimDeviceType."


def dev(udid, name, state="Shutdown", last="2026-12-15T10:00:00Z", type_tail="iPhone-18-Pro"):
    d = {"udid": udid, "name": name, "state": state, "deviceTypeIdentifier": TYPE + type_tail}
    if last is not None:
        d["lastUsedAt"] = last
    return d


def sel(devices, other_active=(), wf=WF):
    return sim_cleanup.select_deletions(devices, wf, list(other_active), NOW)


# --- AC-1: Workflow-Zuordnung -------------------------------------------------

def test_ac1_device_with_workflow_name_deleted():
    assert sel([dev("A", "Test sim-cleanup-939 iPhone")]) == ["A"]


def test_ac1_device_with_issue_number_deleted():
    assert sel([dev("A", "iPhone issue939"), dev("B", "Feat939 iPad")]) == ["A", "B"]


def test_ac1_issue_prefix_must_not_match_longer_number():
    assert sel([dev("A", "iPhone issue28")], wf="fix-28") == ["A"]
    assert sel([dev("B", "iPhone issue285")], wf="fix-28") == []


def test_ac1_device_also_belonging_to_other_active_workflow_kept():
    devices = [dev("A", "issue939 und issue940"), dev("B", "issue939 allein")]
    assert sel(devices, other_active=[("other-940", "940")]) == ["B"]


def test_ac1_other_active_by_name_kept():
    assert sel([dev("A", "sim-cleanup-939 other-wf")], other_active=[("other-wf", None)]) == []


def test_ac1_unrelated_recent_device_kept():
    assert sel([dev("A", "Mein Testgeraet")]) == []


# --- AC-2: Standard- und gebootete Geraete -------------------------------------

def test_ac2_standard_device_kept():
    assert sel([dev("A", "iPhone 18 Pro", last="2020-01-01T00:00:00Z")]) == []


def test_ac2_standard_ipad_normalized_kept():
    d = dev("A", "iPad Pro 11-inch (M5)", last="2020-01-01T00:00:00Z",
            type_tail="iPad-Pro-11-inch-M5")
    assert sel([d]) == []


def test_ac2_standard_ipad_with_identifier_suffix_kept():
    old = "2020-01-01T00:00:00Z"
    devices = [
        dev("A", "iPad Pro 11-inch (M5)", last=old, type_tail="iPad-Pro-11-inch-M5-12GB"),
        dev("B", "iPad Pro 13-inch (M5)", last=old, type_tail="iPad-Pro-13-inch-M5-12GB"),
    ]
    assert sel(devices) == []


def test_ac2_own_name_is_not_standard():
    d = dev("A", "issue285-x", last="2020-01-01T00:00:00Z")
    assert sim_cleanup._is_standard(d) is False
    assert sel([d], wf="fix-28") == ["A"]  # nur ueber das Alter (AC-3)


def test_workflow_name_not_matching_longer_number():
    recent = "2026-12-15T10:00:00Z"
    assert sel([dev("A", "issue285-x", last=recent)], wf="issue28") == []
    assert sel([dev("B", "issue28-x", last=recent)], wf="issue28") == ["B"]


def test_ac2_booted_device_kept_even_with_matching_name():
    assert sel([dev("A", "issue939 iPhone", state="Booted")]) == []
    assert sel([dev("B", "issue939 iPhone", state="Booting")]) == []


# --- AC-3: Alter -----------------------------------------------------------------

def test_ac3_old_unassigned_device_deleted():
    assert sel([dev("A", "Altes Geraet", last="2026-12-11T12:00:00Z")]) == ["A"]


def test_ac3_recent_device_kept():
    assert sel([dev("A", "Neues Geraet", last="2026-12-13T12:00:00Z")]) == []


def test_ac3_missing_last_used_never_deleted_by_age():
    assert sel([dev("A", "Ohne Datum", last=None)]) == []


def test_ac3_old_device_of_other_active_workflow_kept():
    d = dev("A", "issue940 Geraet", last="2026-01-01T00:00:00Z")
    assert sel([d], other_active=[("other-940", "940")]) == []


# --- cleanup(): Loeschaufruf und AC-4 --------------------------------------------

class FakeRun:
    def __init__(self, devices, fail_list=False, raise_on_list=False):
        self.devices = devices
        self.fail_list = fail_list
        self.raise_on_list = raise_on_list
        self.calls = []

    def __call__(self, cmd, **kwargs):
        self.calls.append(list(cmd))
        assert kwargs.get("timeout") == 30
        if cmd[:3] == ["xcrun", "simctl", "list"]:
            if self.raise_on_list:
                raise subprocess.TimeoutExpired(cmd, 30)
            if self.fail_list:
                return subprocess.CompletedProcess(cmd, 1, "", "boom")
            payload = {"devices": {"runtime-a": self.devices}}
            return subprocess.CompletedProcess(cmd, 0, json.dumps(payload), "")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def deleted(self):
        return [c[3] for c in self.calls if c[:3] == ["xcrun", "simctl", "delete"]]


@pytest.fixture
def sim_enabled(monkeypatch):
    """conftest schaltet das Aufraeumen ab; diese Tests pruefen es mit simuliertem simctl."""
    monkeypatch.delenv("OPENSPEC_SIM_CLEANUP", raising=False)


def _wf_dir(tmp_path, entries):
    d = tmp_path / "workflows"
    d.mkdir()
    for name, phase in entries.items():
        (d / f"{name}.json").write_text(json.dumps({"current_phase": phase}))
    return d


def test_cleanup_deletes_selected_devices(tmp_path, monkeypatch, sim_enabled):
    fake = FakeRun([dev("A", "issue939 iPhone"), dev("B", "issue940 iPhone"),
                    dev("C", "iPhone 18 Pro"), dev("D", "issue939 x", state="Booted")])
    monkeypatch.setattr(sim_cleanup.subprocess, "run", fake)
    monkeypatch.setattr(sim_cleanup.shutil, "which", lambda _n: "/usr/bin/xcrun")
    wf_dir = _wf_dir(tmp_path, {WF: "phase8_complete", "other-940": "phase6_implement",
                                "done-941": "phase8_complete"})
    hint = sim_cleanup.cleanup(WF, wf_dir, now=NOW)
    assert fake.deleted() == ["A"]
    assert hint and "1" in hint


def test_cleanup_ignores_completed_other_workflows(tmp_path, monkeypatch, sim_enabled):
    fake = FakeRun([dev("A", "issue939 issue941")])
    monkeypatch.setattr(sim_cleanup.subprocess, "run", fake)
    monkeypatch.setattr(sim_cleanup.shutil, "which", lambda _n: "/usr/bin/xcrun")
    wf_dir = _wf_dir(tmp_path, {"done-941": "phase8_complete"})
    sim_cleanup.cleanup(WF, wf_dir, now=NOW)
    assert fake.deleted() == ["A"]


def test_cleanup_nothing_to_delete_returns_empty(tmp_path, monkeypatch, sim_enabled):
    fake = FakeRun([dev("A", "iPhone 18 Pro")])
    monkeypatch.setattr(sim_cleanup.subprocess, "run", fake)
    monkeypatch.setattr(sim_cleanup.shutil, "which", lambda _n: "/usr/bin/xcrun")
    assert sim_cleanup.cleanup(WF, _wf_dir(tmp_path, {}), now=NOW) == ""
    assert fake.deleted() == []


def test_ac4_no_xcrun_does_nothing(tmp_path, monkeypatch, sim_enabled):
    fake = FakeRun([dev("A", "issue939 iPhone")])
    monkeypatch.setattr(sim_cleanup.subprocess, "run", fake)
    monkeypatch.setattr(sim_cleanup.shutil, "which", lambda _n: None)
    assert sim_cleanup.cleanup(WF, _wf_dir(tmp_path, {}), now=NOW) == ""
    assert fake.calls == []


@pytest.mark.parametrize("kind", ["fail_list", "raise_on_list"])
def test_ac4_simctl_error_never_raises(tmp_path, monkeypatch, sim_enabled, kind):
    fake = FakeRun([dev("A", "issue939 iPhone")], **{kind: True})
    monkeypatch.setattr(sim_cleanup.subprocess, "run", fake)
    monkeypatch.setattr(sim_cleanup.shutil, "which", lambda _n: "/usr/bin/xcrun")
    assert sim_cleanup.cleanup(WF, _wf_dir(tmp_path, {}), now=NOW) == ""
    assert fake.deleted() == []


def test_ac4_missing_workflow_dir_never_raises(tmp_path, monkeypatch, sim_enabled):
    fake = FakeRun([dev("A", "issue939 iPhone")])
    monkeypatch.setattr(sim_cleanup.subprocess, "run", fake)
    monkeypatch.setattr(sim_cleanup.shutil, "which", lambda _n: "/usr/bin/xcrun")
    sim_cleanup.cleanup(WF, tmp_path / "missing", now=NOW)
    assert fake.deleted() == ["A"]


def test_env_switch_off_deletes_nothing(tmp_path, monkeypatch, sim_enabled):
    fake = FakeRun([dev("A", "issue939 iPhone")])
    monkeypatch.setattr(sim_cleanup.subprocess, "run", fake)
    monkeypatch.setattr(sim_cleanup.shutil, "which", lambda _n: "/usr/bin/xcrun")
    monkeypatch.setenv("OPENSPEC_SIM_CLEANUP", "0")
    assert sim_cleanup.cleanup(WF, _wf_dir(tmp_path, {}), now=NOW) == ""
    assert fake.calls == []


def test_conftest_disables_cleanup_by_default():
    import os
    assert os.environ.get("OPENSPEC_SIM_CLEANUP") == "0"


def test_workflow_hook_wired_at_both_phase8_points():
    src = (Path(__file__).resolve().parent.parent / "core" / "hooks" / "workflow.py").read_text(
        encoding="utf-8")
    assert "def _sim_cleanup_hint" in src
    assert src.count("_sim_cleanup_hint(name)") >= 2
