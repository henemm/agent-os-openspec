"""TDD RED — Bugfix #737: Workflow-State Lesen-Aendern-Schreiben unter Dateisperre.

Belegt AC-1 … AC-8 aus `docs/specs/fix-737-state-write-lock.md`.

Muster: `workflow` und `post_bash` in-process gegen ein tmp-Projekt
(`.claude/workflows/<name>.json`); `find_project_root` bzw. `post_bash._root`
zeigen auf das tmp-Projekt. Ablaufsteuerung ueber `threading.Event`: das Lesen
in `_claim_store` (`workflow._read_workflow`) bzw. `_record_test_run`
(`post_bash.read_state_json`) wird durch eine Huelle ersetzt, die nach dem echten
Lesen auf ein Event wartet — nur im jeweiligen Arbeits-Thread. Feste Wartezeiten
nur, wo die Spec sie nennt (AC-2: 0,3 s; AC-3: Zeitgrenze) bzw. als Beleg, dass
ein Thread blockiert (AC-1, AC-6: 0,3 s). Jeder join/wait hat eine Zeitgrenze.
Kein Netz: `issue_claim` wird fuer AC-5 durch ein Fake-Modul ersetzt.

RED-Erwartung vor der Implementierung:
  * AC-1, AC-6: `_save_active` wartet nicht, Platte zeigt am Ende `phase7_validate`
  * AC-2: `_claim_store` schreibt trotz gehaltener Sperre sofort
  * AC-4, AC-5: `_save_active` ueberschreibt den Claim der Platte / kennt
    `claim_from_disk` nicht
  * AC-8: Version noch 4.48.24
Schon gruen (Regressionsschutz): AC-3 (ohne Sperre schreibt `_save_active` sofort),
AC-7 (ohne Sperre ist sie nie gehalten).
"""

import fcntl
import json
import os
import re
import subprocess
import sys
import threading
import time
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import workflow as wf  # noqa: E402
import post_bash as pb  # noqa: E402

NAME = "wf-737"
NEW_CLAIM = {"status": "aktiv", "comment_id": 4242, "issue": "737"}
WAIT = 5.0  # Obergrenze fuer jedes join/wait: kaputte Implementierung scheitert statt zu haengen


# --- Fixtures / Helfer --------------------------------------------------------

@pytest.fixture
def proj(tmp_path, monkeypatch):
    """tmp-Projekt mit State `phase7_validate`; Seitenleiste/Uebergabe still gelegt."""
    root = tmp_path / "proj"
    (root / ".claude" / "workflows").mkdir(parents=True)
    monkeypatch.setattr(wf, "find_project_root", lambda: root)
    monkeypatch.setattr(pb, "_root", root)
    monkeypatch.setattr(pb, "get_active_workflow_name", lambda: NAME)
    monkeypatch.setattr(wf, "_herdr", lambda *a, **k: None)
    monkeypatch.setattr(wf, "_write_handoff_file", lambda *a, **k: None)
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    path = root / ".claude" / "workflows" / f"{NAME}.json"
    _write(path, _base_state())
    return path


def _base_state(**extra) -> dict:
    data = {"name": NAME, "current_phase": "phase7_validate",
            "last_updated": "2026-12-09T10:00:00"}
    data.update(extra)
    return data


def _write(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2))


def _disk(path: Path) -> dict:
    return json.loads(path.read_text())


def _lock_path(path: Path) -> str:
    return str(path) + ".lock"


def _hold_lock(path: Path) -> int:
    fd = os.open(_lock_path(path), os.O_CREAT | os.O_RDWR, 0o644)
    fcntl.flock(fd, fcntl.LOCK_EX)
    return fd


def _lock_is_free(path: Path) -> bool:
    """Pruefer: exklusive Sperre ohne Warten holbar? (eigener Deskriptor)"""
    fd = os.open(_lock_path(path), os.O_CREAT | os.O_RDWR, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return True
    except BlockingIOError:
        return False
    finally:
        os.close(fd)


def _pause_after_read(monkeypatch, module, attr: str, thread_name: str):
    """`module.attr` durch Huelle ersetzen: echtes Lesen, danach — nur im Thread
    `thread_name` — `read_done` setzen und auf `release` warten."""
    real = getattr(module, attr)
    read_done, release = threading.Event(), threading.Event()

    def wrapper(*args, **kwargs):
        result = real(*args, **kwargs)
        if threading.current_thread().name == thread_name:
            read_done.set()
            release.wait(WAIT)
        return result

    monkeypatch.setattr(module, attr, wrapper)
    return read_done, release


def _thread(target, name: str, *args, **kwargs) -> threading.Thread:
    errors: list = []

    def run():
        try:
            target(*args, **kwargs)
        except BaseException as exc:  # noqa: BLE001 - im Test sichtbar machen
            errors.append(exc)

    t = threading.Thread(target=run, name=name, daemon=True)
    t.errors = errors
    t.start()
    return t


def _phase8_state(**extra) -> dict:
    return _base_state(current_phase="phase8_complete", **extra)


# --- AC-1 ----------------------------------------------------------------------

def test_claim_store_race_keeps_phase8(proj, monkeypatch):
    """AC-1: `_claim_store` nach dem Lesen angehalten, parallel `_save_active(phase8)`
    → `_save_active` wartet; am Ende `phase8_complete` und der neue Claim."""
    read_done, release = _pause_after_read(monkeypatch, wf, "_read_workflow", "claim")
    claimer = _thread(wf._claim_store, "claim", NAME, dict(NEW_CLAIM))
    try:
        assert read_done.wait(WAIT), "_claim_store hat den State nicht gelesen"
        saver = _thread(wf._save_active, "saver", _phase8_state())
        saver.join(0.3)
        still_waiting = saver.is_alive()
    finally:
        release.set()
    claimer.join(WAIT)
    saver.join(WAIT)
    assert not claimer.is_alive() and not saver.is_alive(), "Thread haengt"
    assert not claimer.errors and not saver.errors, (claimer.errors, saver.errors)
    data = _disk(proj)
    assert data["current_phase"] == "phase8_complete", (
        f"Phasenwechsel verloren (Lost Update): {data['current_phase']}")
    assert data.get("issue_claim") == NEW_CLAIM
    assert still_waiting, "_save_active hat nicht auf die Sperre von _claim_store gewartet"


# --- AC-2 ----------------------------------------------------------------------

def test_held_lock_blocks_claim_store(proj):
    """AC-2: gehaltene Sperre → `_claim_store` schreibt erst nach Freigabe."""
    before = proj.read_text()
    fd = _hold_lock(proj)
    released = False
    try:
        t = _thread(wf._claim_store, "claim", NAME, dict(NEW_CLAIM))
        t.join(0.3)
        assert proj.read_text() == before, "_claim_store schrieb trotz gehaltener Sperre"
        assert t.is_alive(), "_claim_store wartete nicht auf die Sperre"
        fcntl.flock(fd, fcntl.LOCK_UN)
        released = True
        t.join(1.0)
        assert not t.is_alive(), "_claim_store endete nicht binnen 1 s nach Freigabe"
    finally:
        if not released:
            fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
        t.join(WAIT)
    assert not t.errors, t.errors
    assert _disk(proj).get("issue_claim") == NEW_CLAIM


# --- AC-3 ----------------------------------------------------------------------

def test_save_active_fails_open_after_timeout(proj):
    """AC-3: dauerhaft gehaltene Sperre → `_save_active` kehrt nach ≤ 2,5 s zurück
    und schreibt trotzdem (fail-open)."""
    fd = _hold_lock(proj)
    try:
        t = _thread(wf._save_active, "saver", _phase8_state())
        start = time.monotonic()
        t.join(WAIT)
        elapsed = time.monotonic() - start
        assert not t.is_alive(), "_save_active haengt an der Sperre"
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
    assert not t.errors, t.errors
    assert elapsed >= 1.5, (
        f"_save_active wartete nur {elapsed:.2f} s — Sperre nicht respektiert")
    assert elapsed <= 2.5, f"_save_active brauchte {elapsed:.2f} s"
    assert _disk(proj)["current_phase"] == "phase8_complete"


# --- AC-4 ----------------------------------------------------------------------

def test_save_active_keeps_active_claim_from_disk(proj):
    """AC-4: aktiver Claim auf der Platte bleibt; übrige Felder aus dem Speicher;
    ohne Claim auf der Platte bleibt der des Speichers."""
    active = {"status": "aktiv", "comment_id": 99, "issue": "737"}

    # a) Speicher ohne issue_claim
    _write(proj, _base_state(issue_claim=active))
    wf._save_active(_phase8_state(note="aus dem Speicher"))
    data = _disk(proj)
    assert data.get("issue_claim") == active, "aktiver Claim der Platte verloren (Speicher ohne)"
    assert data["current_phase"] == "phase8_complete"
    assert data.get("note") == "aus dem Speicher"

    # b) Speicher mit älterem (pending) issue_claim
    _write(proj, _base_state(issue_claim=active))
    wf._save_active(_phase8_state(issue_claim={"status": "pending"}))
    data = _disk(proj)
    assert data.get("issue_claim") == active, "aktiver Claim der Platte durch pending ersetzt"
    assert data["current_phase"] == "phase8_complete"

    # c) Platte ohne issue_claim → Speicherstand bleibt
    mem_claim = {"status": "pending"}
    _write(proj, _base_state())
    wf._save_active(_phase8_state(issue_claim=dict(mem_claim)))
    assert _disk(proj).get("issue_claim") == mem_claim


# --- AC-5 ----------------------------------------------------------------------

def test_deliberate_claim_change_stays_effective(proj, monkeypatch):
    """AC-5: Freigabe per `ship-status done` bleibt gegen älteren Speicherstand;
    `claim_from_disk=False` schreibt den im Speicher gesetzten Claim."""
    fake = types.ModuleType("issue_claim")
    fake.ACTIVE, fake.RELEASED, fake.PENDING = "aktiv", "freigegeben", "pending"
    fake.settings = lambda: {"enabled": True}
    calls = []

    def release(claim, name, phase, cfg=None):
        calls.append(name)
        return {**claim, "status": "freigegeben"}, None

    fake.release = release
    monkeypatch.setitem(sys.modules, "issue_claim", fake)

    active = {"status": "aktiv", "comment_id": 77, "issue": "737"}
    stale = _base_state(current_phase="phase6_implement", issue_claim=dict(active))
    _write(proj, stale)
    wf.cmd_ship_status(["done", NAME])
    assert calls == [NAME], "Fake-Release nicht aufgerufen"
    released = _disk(proj).get("issue_claim")
    assert released and released.get("status") == "freigegeben"

    # Fall 1: älterer Speicherstand (aktiv) → freigegebener Eintrag bleibt
    wf._save_active(_base_state(current_phase="phase6_implement", issue_claim=dict(active)))
    assert _disk(proj).get("issue_claim") == released, (
        "freigegebener Claim durch älteren Speicherstand überschrieben")

    # Fall 2: bewusst im Speicher geändert, claim_from_disk=False → Speicher gewinnt
    deliberate = {"status": "zurückgezogen", "comment_id": 77, "issue": "737"}
    wf._save_active(_base_state(issue_claim=dict(deliberate)), claim_from_disk=False)
    assert _disk(proj).get("issue_claim") == deliberate


# --- AC-6 ----------------------------------------------------------------------

def test_record_test_run_does_not_lose_phase(proj, monkeypatch):
    """AC-6: `_record_test_run` nach dem Lesen angehalten, parallel `_save_active(phase8)`
    → am Ende `phase8_complete`."""
    read_done, release = _pause_after_read(monkeypatch, pb, "read_state_json", "recorder")
    recorder = _thread(pb._record_test_run, "recorder", "passed", "pytest")
    try:
        assert read_done.wait(WAIT), "_record_test_run hat den State nicht gelesen"
        saver = _thread(wf._save_active, "saver", _phase8_state())
        saver.join(0.3)
    finally:
        release.set()
    recorder.join(WAIT)
    saver.join(WAIT)
    assert not recorder.is_alive() and not saver.is_alive(), "Thread haengt"
    assert not recorder.errors and not saver.errors, (recorder.errors, saver.errors)
    data = _disk(proj)
    assert data["current_phase"] == "phase8_complete", (
        f"Phasenwechsel durch _record_test_run verloren: {data['current_phase']}")


# --- AC-7 ----------------------------------------------------------------------

def test_lock_never_spans_herdr_handoff_and_is_released(proj, monkeypatch):
    """AC-7: Sperre ist in `_herdr`/`_write_handoff_file` frei und nach Rückkehr von
    `_save_active`, `_claim_store`, `_record_test_run` ebenfalls."""
    seen: dict = {}
    monkeypatch.setattr(wf, "_herdr", lambda action, data=None: seen.__setitem__(
        "herdr", _lock_is_free(proj)))
    monkeypatch.setattr(wf, "_write_handoff_file", lambda data: seen.__setitem__(
        "handoff", _lock_is_free(proj)))

    wf._save_active(_phase8_state())
    assert seen == {"herdr": True, "handoff": True}, f"Sperre in Nachlauf gehalten: {seen}"
    assert _lock_is_free(proj), "Sperre nach _save_active noch gehalten"

    wf._claim_store(NAME, dict(NEW_CLAIM))
    assert _lock_is_free(proj), "Sperre nach _claim_store noch gehalten"

    pb._record_test_run("passed", "pytest")
    assert _lock_is_free(proj), "Sperre nach _record_test_run noch gehalten"
    data = _disk(proj)
    assert data.get("last_test_run", {}).get("result") == "passed"
    assert data.get("issue_claim") == NEW_CLAIM


# --- AC-8 ----------------------------------------------------------------------

def test_original_flaky_test_and_version_consistent():
    """AC-8: Test aus #439 grün; plugin.json und CLAUDE.md nennen dieselbe Version
    (semantisch >= 4.48.25, damit spätere Versionsanhebungen den Test nicht brechen);
    CHANGELOG hat einen Abschnitt [4.48.25] mit #737."""
    version = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text()
    m = re.search(r"^\*\*Version\*\*:\s*(\S+)", claude_md, re.MULTILINE)
    assert m, "CLAUDE.md ohne Versionszeile"
    assert m.group(1) == version, f"CLAUDE.md {m.group(1)} != plugin.json {version}"
    assert tuple(int(x) for x in version.split(".")) >= (4, 48, 25), f"plugin.json: {version} < 4.48.25"
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text()
    sec = re.search(r"^## \[4\.48\.25\][^\n]*\n(.*?)(?=^## \[)", changelog, re.MULTILINE | re.DOTALL)
    assert sec, "CHANGELOG ohne Abschnitt [4.48.25]"
    assert "#737" in sec.group(0), "CHANGELOG-Abschnitt 4.48.25 nennt #737 nicht"

    env = {k: v for k, v in os.environ.items() if k != "OPENSPEC_ACTIVE_WORKFLOW"}
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "tests/test_spec_freeze_partial_hash_439.py::test_briefing_bleibt_gueltig_und_phase8_klappt"],
        cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, proc.stdout[-2000:] + proc.stderr[-2000:]
