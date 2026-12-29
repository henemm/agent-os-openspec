"""TDD RED — Bugfix #859: restliche Workflow-State-Schreiber unter die Dateisperre.

Belegt AC-1 … AC-7 aus `docs/specs/fix-859-state-lock-rest.md`.

Muster wie `tests/test_state_write_lock_737.py`: `workflow` in-process gegen ein
tmp-Projekt (`.claude/workflows/<name>.json`), `find_project_root` zeigt dorthin.
Je Stelle: Sperre im Test halten -> Stelle im Thread starten -> 0,3 s belegen,
dass die Platte unveraendert ist -> fremdes Feld direkt auf die Platte schreiben
-> Sperre freigeben -> join mit Zeitgrenze -> eigenes Feld gesetzt UND fremdes
Feld erhalten. Kein Netz, kein herdr: `herdr_bridge.start_session` per monkeypatch ersetzt.
(Die Stellen `ship-status` und `ship-sweep` entfielen mit #1712.)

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
SID = "sess-1"
WAIT = 5.0  # Obergrenze fuer jedes join: kaputte Implementierung scheitert statt zu haengen


# --- Fixtures / Helfer --------------------------------------------------------

@pytest.fixture
def proj(tmp_path, monkeypatch):
    """tmp-Projekt mit State `phase6_implement`; herdr/Abschluss/Netz still gelegt."""
    root = tmp_path / "proj"
    (root / ".claude" / "workflows").mkdir(parents=True)
    monkeypatch.setattr(wf, "find_project_root", lambda: root)
    monkeypatch.setattr(wf, "_session_model", lambda *a, **k: None)
    monkeypatch.setattr(hook_utils, "get_active_workflow_name", lambda: NAME)
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    path = root / ".claude" / "workflows" / f"{NAME}.json"
    _write(path, _base_state())
    return path


def _base_state(**extra) -> dict:
    data = {"name": NAME, "current_phase": "phase6_implement",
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


# --- AC-2 ----------------------------------------------------------------------


# --- AC-4 ----------------------------------------------------------------------

# --- AC-5 ----------------------------------------------------------------------


# --- AC-6 ----------------------------------------------------------------------

def _timed(fn, *args):
    start = time.monotonic()
    result = fn(*args)
    return result, time.monotonic() - start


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
