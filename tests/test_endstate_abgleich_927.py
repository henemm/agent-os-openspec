"""#927: `workflow.py endstate` gleicht eine offene Auslieferung mit der Wirklichkeit ab.

Lief der Merge nicht ueber `scripts/ship.py`, blieb `ship_status` auf open/running/failed
und die Fusszeile zeigte ⏳ „Läuft noch“, obwohl PR gemergt und Issue geschlossen sind.
Jetzt prueft `endstate` in `phase8_complete` (oder archiviert) mit offener Auslieferung
`_reconcile_issue_closed` und `_reconcile_pr_merged`; beide `ja` -> `done`, archiviert,
`waiting_on` geleert.

Fake-`gh` (bash) in <case>/bin protokolliert jeden Aufruf in GH_LOG und bedient
`gh issue view N --json state` (GH_ISSUE_STATE) und `gh pr list ... --state merged`
(GH_PRS, JSON-Liste). GH_FAIL=1 -> jeder Aufruf endet mit Exit 1. Alles andere
(z. B. `gh api` fuer den Vorschlag) endet mit Exit 1, ohne Netz.
"""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"

ISSUE = "9270"
WF = f"fix-{ISSUE}-abgleich"
MERGED_PRS = json.dumps([{"number": 5, "title": f"fix(#{ISSUE}): Abgleich", "body": ""}])

GH_STUB = r"""#!/bin/bash
printf '%s\n' "$*" >> "$GH_LOG"
if [ "${GH_FAIL:-0}" = "1" ]; then exit 1; fi
if [ "$1" = "issue" ] && [ "$2" = "view" ]; then
  printf '{"state": "%s"}\n' "${GH_ISSUE_STATE:-OPEN}"
  exit 0
fi
if [ "$1" = "pr" ] && [ "$2" = "list" ]; then
  printf '%s\n' "${GH_PRS:-[]}"
  exit 0
fi
exit 1
"""


# --- Helpers ---------------------------------------------------------------

def _data(name: str = WF, phase: str = "phase8_complete", **fields) -> dict:
    data = {"name": name, "workflow_type": "bugfix", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _case(tmp_path: Path, label: str, *, issue_state: str = "CLOSED",
          prs: str = MERGED_PRS, fail: bool = False):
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
    log = root / "gh.log"
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_"))}
    env.update({
        "CLAUDE_PROJECT_DIR": str(proj),
        "HOME": str(proj / "_home"),
        "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
        "GH_LOG": str(log),
        "GH_ISSUE_STATE": issue_state,
        "GH_PRS": prs,
        "GH_FAIL": "1" if fail else "0",
        "OPENSPEC_ISSUE_CLAIM": "0",
    })
    return proj, log, env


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


def _endstate(env, proj, *args):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "endstate", *args],
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _gh_calls(log: Path) -> list:
    return [ln for ln in log.read_text().splitlines() if ln] if log.exists() else []


def _reconcile_calls(log: Path) -> list:
    return [c for c in _gh_calls(log)
            if c.startswith("issue view") or c.startswith("pr list")]


# --- AC-1 ------------------------------------------------------------------

def test_ac1_open_ship_closed_and_merged_becomes_done_and_archived(tmp_path):
    proj, log, env = _case(tmp_path, "ac1")
    active = _write_active(proj, _data(ship_status="open"))
    res = _endstate(env, proj)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "SHIP_STATUS") == "done", res.stdout
    assert _kv(res.stdout, "ENDSTATE") != "waiting", res.stdout
    assert not (_kv(res.stdout, "FOOTER") or "").startswith("⏳"), res.stdout
    archived = _wf_dir(proj) / "_archive" / f"{WF}.json"
    assert not active.exists(), "Workflow liegt noch nicht im Archiv"
    assert archived.exists(), "Workflow fehlt im Archiv"
    assert json.loads(archived.read_text())["ship_status"] == "done"
    lines = res.stdout.splitlines()
    arch = [i for i, ln in enumerate(lines) if ln.startswith("ARCHIVED=")]
    end = [i for i, ln in enumerate(lines) if ln.startswith("ENDSTATE=")]
    assert arch and end and arch[0] < end[0], res.stdout
    assert lines[arch[0]] == f"ARCHIVED={WF}"


# --- AC-2 ------------------------------------------------------------------

def test_ac2_stale_waiting_on_is_cleared(tmp_path):
    proj, log, env = _case(tmp_path, "ac2")
    _write_active(proj, _data(ship_status="running", ship_note="CI läuft",
                              waiting_on="CI auf PR 5"))
    res = _endstate(env, proj)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "ENDSTATE") != "waiting", res.stdout
    assert not (_kv(res.stdout, "FOOTER") or "").startswith("⏳"), res.stdout
    archived = _wf_dir(proj) / "_archive" / f"{WF}.json"
    assert archived.exists(), res.stdout
    state = json.loads(archived.read_text())
    assert state["ship_status"] == "done"
    assert not state.get("waiting_on"), state


# --- AC-3 ------------------------------------------------------------------

def test_ac3_archived_running_or_failed_becomes_done(tmp_path):
    for status in ("running", "failed"):
        proj, log, env = _case(tmp_path, f"ac3-{status}")
        path = _write_archived(proj, _data(ship_status=status, ship_note="x"))
        res = _endstate(env, proj, ISSUE)
        assert res.returncode == 0, (status, res.stderr)
        assert _kv(res.stdout, "SHIP_STATUS") == "done", (status, res.stdout)
        assert _kv(res.stdout, "ENDSTATE") == "done", (status, res.stdout)
        assert json.loads(path.read_text())["ship_status"] == "done", status


# --- AC-4 ------------------------------------------------------------------

def test_ac4_issue_open_pr_unmerged_or_gh_error_leave_state_unchanged(tmp_path):
    cases = {
        "issue-open": {"issue_state": "OPEN"},
        "pr-unmerged": {"prs": "[]"},
        "pr-other-issue": {"prs": json.dumps([{"number": 6, "title": "fix(#92701): x",
                                               "body": ""}])},
        "gh-error": {"fail": True},
    }
    for label, kw in cases.items():
        proj, log, env = _case(tmp_path, f"ac4-{label}", **kw)
        active = _write_active(proj, _data(ship_status="running", ship_note="CI läuft"))
        before = active.read_bytes()
        res = _endstate(env, proj)
        assert res.returncode == 0, (label, res.stderr)
        assert _kv(res.stdout, "SHIP_STATUS") == "running", (label, res.stdout)
        assert _kv(res.stdout, "ENDSTATE") == "waiting", (label, res.stdout)
        assert "ARCHIVED=" not in res.stdout, (label, res.stdout)
        assert active.exists() and active.read_bytes() == before, label
        assert not any((_wf_dir(proj) / "_archive").iterdir()), label

    # archivierter Stand bleibt bei offenem Issue ebenfalls unberuehrt
    proj, log, env = _case(tmp_path, "ac4-archived", issue_state="OPEN")
    path = _write_archived(proj, _data(ship_status="failed", ship_note="CI rot"))
    before = path.read_bytes()
    res = _endstate(env, proj, ISSUE)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "SHIP_STATUS") == "failed", res.stdout
    assert path.read_bytes() == before


# --- AC-5 ------------------------------------------------------------------

def test_ac5_without_issue_number_or_other_phase_unchanged(tmp_path):
    # ohne Issue-Nummer
    name = "fix-abgleich-ohne-nummer"
    proj, log, env = _case(tmp_path, "ac5-ohne-nummer")
    active = _write_active(proj, _data(name=name, ship_status="running", ship_note="CI"))
    before = active.read_bytes()
    res = _endstate(env, proj)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "SHIP_STATUS") == "running", res.stdout
    assert "ARCHIVED=" not in res.stdout, res.stdout
    assert active.read_bytes() == before
    assert _reconcile_calls(log) == [], _gh_calls(log)

    # andere Phase als phase8_complete (laufend)
    proj, log, env = _case(tmp_path, "ac5-phase")
    active = _write_active(proj, _data(phase="phase7_validate", ship_status="running",
                                       ship_note="CI"))
    before = active.read_bytes()
    res = _endstate(env, proj)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "SHIP_STATUS") == "running", res.stdout
    assert "ARCHIVED=" not in res.stdout, res.stdout
    assert active.read_bytes() == before
    assert not any((_wf_dir(proj) / "_archive").iterdir())


# --- AC-6 ------------------------------------------------------------------

def test_ac6_done_makes_no_reconcile_gh_calls(tmp_path):
    for archived in (False, True):
        proj, log, env = _case(tmp_path, f"ac6-{'arch' if archived else 'aktiv'}")
        data = _data(ship_status="done", ship_note="PR 5 gemergt")
        path = _write_archived(proj, data) if archived else _write_active(proj, data)
        before = path.read_bytes()
        res = _endstate(env, proj, *([ISSUE] if archived else []))
        assert res.returncode == 0, res.stderr
        assert _kv(res.stdout, "SHIP_STATUS") == "done", res.stdout
        assert _reconcile_calls(log) == [], _gh_calls(log)
        assert path.read_bytes() == before
