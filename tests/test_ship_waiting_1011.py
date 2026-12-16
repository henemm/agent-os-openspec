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

def test_ac1_ship_done_clears_waiting(tmp_path):
    proj, env = _case(tmp_path, "ac1")
    _write_active(proj, _data(ship_status="open"))
    res = _run(env, proj, "waiting", OLD_NOTE)
    assert res.returncode == 0, res.stderr
    assert _state(proj).get("waiting_on") == OLD_NOTE
    assert _run(env, proj, "ship-status", "running").returncode == 0
    res = _run(env, proj, "ship-status", "done", ISSUE)
    assert res.returncode == 0, res.stderr
    state = _state(proj)
    assert state["ship_status"] == "done"
    assert "waiting_on" not in state and "waiting_until" not in state, state
    res = _run(env, proj, "endstate", ISSUE)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "ENDSTATE") == "done", res.stdout
    assert OLD_NOTE not in res.stdout, res.stdout


# --- AC-2 ------------------------------------------------------------------

def test_ac2_ship_skipped_clears_waiting_and_until(tmp_path):
    proj, env = _case(tmp_path, "ac2")
    _write_active(proj, _data(ship_status="open"))
    res = _run(env, proj, "waiting", OLD_NOTE, "--bis", "2099-01-01T10:00:00+00:00")
    assert res.returncode == 0, res.stderr
    assert _state(proj).get("waiting_until"), _state(proj)
    res = _run(env, proj, "ship-status", "skipped", ISSUE)
    assert res.returncode == 0, res.stderr
    state = _state(proj)
    assert state["ship_status"] == "skipped"
    assert "waiting_on" not in state and "waiting_until" not in state, state
    res = _run(env, proj, "endstate", ISSUE)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "ENDSTATE") != "waiting", res.stdout
    assert OLD_NOTE not in res.stdout, res.stdout


# --- AC-3 ------------------------------------------------------------------

def test_ac3_new_waiting_after_done_is_shown(tmp_path):
    proj, env = _case(tmp_path, "ac3")
    _write_archived(proj, _data(ship_status="done", ship_at="2026-01-01T00:00:00+00:00"))
    note = "Warten auf den Deploy"
    res = _run(env, proj, "waiting", note, ISSUE)
    assert res.returncode == 0, res.stderr
    state = _state(proj)
    assert state.get("waiting_on") == note and state.get("waiting_at"), state
    res = _run(env, proj, "endstate", ISSUE)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "ENDSTATE") == "waiting", res.stdout
    assert note in (_kv(res.stdout, "FOOTER") or ""), res.stdout


# --- AC-4 ------------------------------------------------------------------

def test_ac4_legacy_stale_note_not_waiting_and_state_untouched(tmp_path):
    for status in ("done", "skipped"):
        proj, env = _case(tmp_path, f"ac4-{status}")
        path = _write_archived(proj, _data(ship_status=status, waiting_on=OLD_NOTE))
        before = path.read_text()
        res = _run(env, proj, "endstate", ISSUE)
        assert res.returncode == 0, (status, res.stderr)
        assert _kv(res.stdout, "ENDSTATE") != "waiting", (status, res.stdout)
        assert OLD_NOTE not in res.stdout, (status, res.stdout)
        assert path.read_text() == before, status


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

def test_ac6_open_running_failed_keep_note_as_before(tmp_path):
    for status in ("open", "running", "failed"):
        proj, env = _case(tmp_path, f"ac6-{status}")
        path = _write_archived(proj, _data(ship_status=status, waiting_on=OLD_NOTE))
        res = _run(env, proj, "endstate", ISSUE)
        assert res.returncode == 0, (status, res.stderr)
        if status == "failed":  # fehlgeschlagene Auslieferung hat Vorrang (wie bisher)
            assert _kv(res.stdout, "ENDSTATE") == "you", (status, res.stdout)
        else:
            assert _kv(res.stdout, "ENDSTATE") == "waiting", (status, res.stdout)
            assert OLD_NOTE in (_kv(res.stdout, "FOOTER") or ""), (status, res.stdout)
        assert json.loads(path.read_text()).get("waiting_on") == OLD_NOTE, status


# --- AC-7 ------------------------------------------------------------------

def test_ac7_plan_tail_ignores_stale_note(tmp_path):
    for status in ("done", "skipped"):
        proj, env = _case(tmp_path, f"ac7-{status}")
        _write_active(proj, _data(ship_status=status, waiting_on=OLD_NOTE))
        res = _run(env, proj, "plan")
        assert res.returncode == 0, (status, res.stderr)
        tail = res.stdout.strip().splitlines()
        assert tail, res.stdout
        joined = " ".join(tail[-3:])
        assert OLD_NOTE.split()[-1] not in joined, (status, res.stdout)
        assert not any(ln.startswith("⏳") for ln in tail[-3:]), (status, res.stdout)
