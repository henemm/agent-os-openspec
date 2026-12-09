"""TDD RED — Bugfix #859: restliche Workflow-State-Schreiber unter die Dateisperre.

Belegt AC-1 … AC-7 aus `docs/specs/fix-859-state-lock-rest.md`.

Muster wie `tests/test_state_write_lock_737.py`: `workflow` in-process gegen ein
tmp-Projekt (`.claude/workflows/<name>.json`), `find_project_root` zeigt dorthin.
Je Stelle: Sperre im Test halten -> Stelle im Thread starten -> 0,3 s belegen,
dass die Platte unveraendert ist -> fremdes Feld direkt auf die Platte schreiben
-> Sperre freigeben -> join mit Zeitgrenze -> eigenes Feld gesetzt UND fremdes
Feld erhalten. Kein Netz, kein herdr: `_herdr`, `_ship_finalize`,
`_claim_release`, `herdr_bridge.start_session` per monkeypatch ersetzt.

RED-Erwartung vor der Implementierung:
  * AC-1 … AC-5: die Stelle schreibt trotz gehaltener Sperre sofort
  * AC-7: Version noch 4.48.25
Schon gruen (Regressionsschutz): AC-6 (ohne fremde Sperre sofort, Sperre danach
frei, Freigabe/start_session nicht unter der Sperre).
"""

import fcntl
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))
sys.path.insert(0, str(REPO_ROOT / "tests"))

import workflow as wf  # noqa: E402
import herdr_bridge  # noqa: E402
import hook_utils  # noqa: E402
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)

NAME = "wf-859"
FOREIGN_CLAIM = {"status": "aktiv", "comment_id": 8590, "issue": "859"}
RELEASED_CLAIM = {"status": "freigegeben", "comment_id": 77, "issue": "859"}
SID = "sess-1"
WAIT = 5.0  # Obergrenze fuer jedes join: kaputte Implementierung scheitert statt zu haengen


# --- Fixtures / Helfer --------------------------------------------------------

@pytest.fixture
def proj(tmp_path, monkeypatch):
    """tmp-Projekt mit State `phase6_implement`; herdr/Abschluss/Netz still gelegt."""
    root = tmp_path / "proj"
    (root / ".claude" / "workflows").mkdir(parents=True)
    monkeypatch.setattr(wf, "find_project_root", lambda: root)
    monkeypatch.setattr(wf, "_herdr", lambda *a, **k: None)
    monkeypatch.setattr(wf, "_write_handoff_file", lambda *a, **k: None)
    monkeypatch.setattr(wf, "_ship_finalize", lambda *a, **k: None)
    monkeypatch.setattr(wf, "_active_name_quiet", lambda: None)
    monkeypatch.setattr(wf, "_session_model", lambda *a, **k: None)
    monkeypatch.setattr(hook_utils, "get_active_workflow_name", lambda: NAME)
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    path = root / ".claude" / "workflows" / f"{NAME}.json"
    _write(path, _base_state())
    return path


def _base_state(**extra) -> dict:
    data = {"name": NAME, "current_phase": "phase6_implement",
            "last_updated": "2026-12-09T10:00:00",
            wf.STATUS_NOTE_SEEN_KEY: [f"{SID}|a", "other|b"]}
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


def _thread(target, name: str, *args, **kwargs) -> threading.Thread:
    errors: list = []
    results: list = []

    def run():
        try:
            results.append(target(*args, **kwargs))
        except BaseException as exc:  # noqa: BLE001 - im Test sichtbar machen
            errors.append(exc)

    t = threading.Thread(target=run, name=name, daemon=True)
    t.errors = errors
    t.results = results
    t.start()
    return t


def _fake_start_session(seen: dict):
    def start_session(prompt, cwd, label, workspace=True, model=None, info=None,
                      track=True):  # #867: --same uebergibt track=False
        seen["start_lock_free"] = _lock_is_free(seen["path"])
        if info is not None:
            info["pane"] = "pane-next"
        return True, ""
    return start_session


def _handoff_setup(proj, monkeypatch) -> dict:
    seen: dict = {"path": proj}
    monkeypatch.setattr(herdr_bridge, "start_session", _fake_start_session(seen))
    monkeypatch.setattr(wf, "_worktree_toplevel", lambda: str(proj.parent))
    monkeypatch.setattr(wf, "_handoff_own_pane", lambda: "pane-own")
    return seen


def _fake_release(seen: dict):
    def release(data, name):
        seen["release_lock_free"] = _lock_is_free(seen["path"])
        data["issue_claim"] = dict(RELEASED_CLAIM)
    return release


def _run_under_held_lock(proj, target, *args, foreign: dict):
    """Sperre halten, `target` im Thread starten, 0,3 s Platte unveraendert,
    `foreign` auf die Platte schreiben, Sperre freigeben, join. -> Thread."""
    before = proj.read_text()
    fd = _hold_lock(proj)
    released = False
    t = None
    try:
        t = _thread(target, "writer", *args)
        t.join(0.3)
        assert proj.read_text() == before, "Stelle schrieb trotz gehaltener Sperre"
        assert t.is_alive(), "Stelle wartete nicht auf die Sperre"
        data = _disk(proj)
        data.update(foreign)
        _write(proj, data)
        fcntl.flock(fd, fcntl.LOCK_UN)
        released = True
        t.join(WAIT)
        assert not t.is_alive(), "Stelle haengt nach Freigabe der Sperre"
    finally:
        if not released:
            fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)
        if t is not None:
            t.join(WAIT)
    assert not t.errors, t.errors
    return t


# --- AC-1 ----------------------------------------------------------------------

def test_waiting_waits_for_lock_and_keeps_foreign_field(proj):
    """AC-1: `cmd_waiting` schreibt erst nach Freigabe; fremdes `issue_claim` bleibt."""
    _run_under_held_lock(proj, wf.cmd_waiting, ["CI laeuft", NAME],
                         foreign={"issue_claim": FOREIGN_CLAIM})
    data = _disk(proj)
    assert data.get("waiting_on") == "CI laeuft"
    assert data.get("issue_claim") == FOREIGN_CLAIM, "fremdes issue_claim verloren"


# --- AC-2 ----------------------------------------------------------------------

def test_deploy_status_waits_for_lock_and_keeps_foreign_field(proj):
    """AC-2: `cmd_deploy_status` setzt `deploy_status`, fremdes `issue_claim` bleibt."""
    _run_under_held_lock(proj, wf.cmd_deploy_status, ["running", NAME],
                         foreign={"issue_claim": FOREIGN_CLAIM})
    data = _disk(proj)
    assert data.get("deploy_status") == "running"
    assert data.get("issue_claim") == FOREIGN_CLAIM, "fremdes issue_claim verloren"


# --- AC-3 ----------------------------------------------------------------------

def test_ship_status_running_waits_for_lock_and_keeps_foreign_field(proj):
    """AC-3: `cmd_ship_status running` setzt `ship_status`, fremdes `issue_claim` bleibt."""
    _run_under_held_lock(proj, wf.cmd_ship_status, ["running", NAME],
                         foreign={"issue_claim": FOREIGN_CLAIM})
    data = _disk(proj)
    assert data.get("ship_status") == "running"
    assert data.get("issue_claim") == FOREIGN_CLAIM, "fremdes issue_claim verloren"


def test_ship_status_done_released_claim_wins(proj, monkeypatch):
    """AC-3: `done` mit Freigabe -> freigegebener `issue_claim` gewinnt gegen den in
    der Zwischenzeit geschriebenen; andere fremde Felder bleiben."""
    seen: dict = {"path": proj}
    monkeypatch.setattr(wf, "_claim_release", _fake_release(seen))
    _run_under_held_lock(proj, wf.cmd_ship_status, ["done", NAME],
                         foreign={"issue_claim": FOREIGN_CLAIM, "fremd": "x"})
    data = _disk(proj)
    assert data.get("ship_status") == "done"
    assert data.get("issue_claim") == RELEASED_CLAIM, "Freigabe verloren"
    assert data.get("fremd") == "x", "fremdes Feld verloren"


def test_ship_status_done_release_not_under_lock(proj, monkeypatch):
    """AC-3: die Freigabe (Netz) laeuft nicht unter der Sperre."""
    seen: dict = {"path": proj}
    monkeypatch.setattr(wf, "_claim_release", _fake_release(seen))
    wf.cmd_ship_status(["done", NAME])
    assert seen.get("release_lock_free") is True, "_claim_release lief unter der Sperre"
    assert _disk(proj).get("issue_claim") == RELEASED_CLAIM


def test_ship_status_done_without_release_keeps_disk_claim(proj, monkeypatch):
    """AC-3/Spec: aendert die Freigabe `issue_claim` nicht, bleibt der der Platte."""
    monkeypatch.setattr(wf, "_claim_release", lambda data, name: None)
    _run_under_held_lock(proj, wf.cmd_ship_status, ["skipped", NAME],
                         foreign={"issue_claim": FOREIGN_CLAIM})
    data = _disk(proj)
    assert data.get("ship_status") == "skipped"
    assert data.get("issue_claim") == FOREIGN_CLAIM


# --- AC-4 ----------------------------------------------------------------------

def test_reset_status_note_marker_waits_for_lock(proj):
    """AC-4: Marker der Sitzung entfernt, Rueckgabe True, fremdes Feld erhalten."""
    t = _run_under_held_lock(proj, wf.reset_status_note_marker, SID,
                             foreign={"issue_claim": FOREIGN_CLAIM})
    assert t.results == [True]
    data = _disk(proj)
    assert data.get(wf.STATUS_NOTE_SEEN_KEY) == ["other|b"]
    assert data.get("issue_claim") == FOREIGN_CLAIM, "fremdes issue_claim verloren"


# --- AC-5 ----------------------------------------------------------------------

def test_handoff_same_start_waits_for_lock(proj, monkeypatch):
    """AC-5: `handoff_same`/`waiting_on` erst nach Freigabe, fremdes Feld erhalten."""
    _handoff_setup(proj, monkeypatch)
    t = _run_under_held_lock(proj, wf._handoff_same_start, NAME, _base_state(),
                             "/50-implement", "weiter",
                             foreign={"issue_claim": FOREIGN_CLAIM})
    assert t.results == [("yes", "")]
    data = _disk(proj)
    mark = data.get("handoff_same")
    assert isinstance(mark, dict) and mark.get("next") == "/50-implement"
    assert mark.get("to") == "pane-next" and mark.get("pane") == "pane-own"
    assert data.get("waiting_on")
    assert "pane-own" in data.get("handed_over_panes", [])
    assert data.get("issue_claim") == FOREIGN_CLAIM, "fremdes issue_claim verloren"


# --- AC-6 ----------------------------------------------------------------------

def _timed(fn, *args):
    start = time.monotonic()
    result = fn(*args)
    return result, time.monotonic() - start


def test_without_foreign_lock_writes_immediately_and_frees_lock(proj, monkeypatch):
    """AC-6: ohne fremde Sperre schreibt jede Stelle sofort, Sperre danach frei;
    `start_session` und `_claim_release` laufen nicht unter der Sperre."""
    seen = _handoff_setup(proj, monkeypatch)
    monkeypatch.setattr(wf, "_claim_release", _fake_release(seen))
    calls = [
        (wf.cmd_waiting, (["CI", NAME],), lambda d: d.get("waiting_on") == "CI"),
        (wf.cmd_deploy_status, (["done", NAME],), lambda d: d.get("deploy_status") == "done"),
        (wf.cmd_ship_status, (["running", NAME],), lambda d: d.get("ship_status") == "running"),
        (wf.cmd_ship_status, (["done", NAME],),
         lambda d: d.get("ship_status") == "done" and d.get("issue_claim") == RELEASED_CLAIM),
        (wf.reset_status_note_marker, (SID,),
         lambda d: d.get(wf.STATUS_NOTE_SEEN_KEY) == ["other|b"]),
        (wf._handoff_same_start, (NAME, _base_state(), "/60-validate", "p"),
         lambda d: isinstance(d.get("handoff_same"), dict)),
    ]
    for fn, args, check in calls:
        _, elapsed = _timed(fn, *args)
        assert elapsed < 1.0, f"{fn.__name__} brauchte {elapsed:.2f} s ohne fremde Sperre"
        assert _lock_is_free(proj), f"Sperre nach {fn.__name__} noch gehalten"
        assert check(_disk(proj)), f"{fn.__name__} hat nicht geschrieben"
    assert seen.get("start_lock_free") is True, "start_session lief unter der Sperre"
    assert seen.get("release_lock_free") is True, "_claim_release lief unter der Sperre"


# --- AC-7 ----------------------------------------------------------------------

def _vtuple(v: str) -> tuple:
    return tuple(int(p) for p in v.split("."))


def test_version_bumped_and_changelog_mentions_859():
    """AC-7: plugin.json und CLAUDE.md tragen (mindestens) 4.48.27, CHANGELOG nennt #859."""
    version = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    assert _vtuple(version) >= (4, 48, 27), f"plugin.json: {version}"
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text()
    m = re.search(r"^\*\*Version\*\*:\s*(\S+)", claude_md, re.MULTILINE)
    assert m and m.group(1) == version, f"CLAUDE.md Versionszeile: {m and m.group(1)}"
    assert_changelog_mentions(859)
