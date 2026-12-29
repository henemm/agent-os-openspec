"""#1011: Abgeschlossene Auslieferung laesst keinen veralteten Wartevermerk stehen.

`ship-status done`/`skipped` liess `waiting_on` stehen; es hatte in `end_state` Vorrang,
die Fusszeile meldete nach der Auslieferung dauerhaft ⏳ „Läuft noch“. Jetzt:
`_ship_write` entfernt den Vermerk bei done/skipped, jeder neue Vermerk traegt
`waiting_at`, und ein Altstand (done/skipped, Vermerk ohne `waiting_at`) gilt als veraltet
(Fusszeile, Plan, Seitenleiste), ohne dass der State umgeschrieben wird.

Echter Ablauf ueber die Befehlszeile; Fake-`gh` endet immer mit Exit 1 (kein Netz).
Nur erfundene Namen und Pfade unter tmp_path.
"""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"

ISSUE = "10110"
WF = f"fix-{ISSUE}-wartevermerk"
OLD_NOTE = "CI auf PR 77 beispiel"

GH_STUB = "#!/bin/bash\nexit 1\n"


# --- Helpers ---------------------------------------------------------------

def _data(name: str = WF, phase: str = "phase8_complete", **fields) -> dict:
    data = {"name": name, "workflow_type": "bugfix", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _case(tmp_path: Path, label: str):
    root = tmp_path / label
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_archive").mkdir(parents=True)
    (proj / "_home").mkdir()
    bindir = root / "bin"
    bindir.mkdir()
    stub = bindir / "gh"
    stub.write_text(GH_STUB)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_"))}
    env.update({
        "CLAUDE_PROJECT_DIR": str(proj),
        "HOME": str(proj / "_home"),
        "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
        "OPENSPEC_ISSUE_CLAIM": "0",
    })
    return proj, env


def _wf_dir(proj: Path) -> Path:
    return proj / ".claude" / "workflows"


def _write_active(proj: Path, data: dict) -> Path:
    path = _wf_dir(proj) / f"{data['name']}.json"
    path.write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(data["name"])
    return path


def _write_archived(proj: Path, data: dict) -> Path:
    path = _wf_dir(proj) / "_archive" / f"{data['name']}.json"
    path.write_text(json.dumps(data))
    return path


def _run(env, proj, *args):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args],
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _state(proj: Path) -> dict:
    archived = _wf_dir(proj) / "_archive" / f"{WF}.json"
    active = _wf_dir(proj) / f"{WF}.json"
    return json.loads((archived if archived.exists() else active).read_text())


def _bridge():
    sys.path.insert(0, str(HOOKS_DIR))
    import herdr_bridge  # noqa: PLC0415
    return herdr_bridge


# --- AC-1 ------------------------------------------------------------------


# --- AC-2 ------------------------------------------------------------------


# --- AC-3 ------------------------------------------------------------------


# --- AC-4 ------------------------------------------------------------------


# --- AC-5 ------------------------------------------------------------------

def test_ac5_sidebar_hides_stale_note_and_deadline():
    bridge = _bridge()
    for status in ("done", "skipped"):
        for phase in ("phase8_complete", "phase7_validate"):
            data = _data(phase=phase, ship_status=status, waiting_on=OLD_NOTE,
                         waiting_until={"fuer": OLD_NOTE, "bis": "2099-01-01T10:00:00+00:00"})
            report = bridge.build_report(data)
            if report is None:
                continue
            assert report["tokens"]["wartet"] == "", (status, phase, report)
            assert report["tokens"]["wartet_bis"] == "", (status, phase, report)
            assert report["tokens"]["state"] != bridge.STATE_TOKENS["waiting"], (status, phase)
    # Gegenprobe: mit `waiting_at` bleibt der Vermerk sichtbar
    data = _data(phase="phase7_validate", ship_status="done", waiting_on=OLD_NOTE,
                 waiting_at="2026-01-01T00:00:00+00:00")
    report = bridge.build_report(data)
    assert report is not None and report["tokens"]["wartet"] == OLD_NOTE, report


# --- AC-6 ------------------------------------------------------------------


# --- AC-7 ------------------------------------------------------------------

