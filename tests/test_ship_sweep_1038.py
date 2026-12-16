"""#1038: `ship-sweep` schliesst liegen gebliebene, ausgelieferte phase7-Staende ab.

Echte CLI im Wegwerf-Repo mit Fake-`gh` (aus den #947/#984-Tests); Zeiten werden
im Fixture zurueckdatiert. Nur erfundene Namen.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_endstate_ohne_pr_947 import (  # noqa: E402
    ISSUE, MERGED_PR, _endstate, _git, _wf_dir, _write_active,
)
from test_ship_sweep_984 import (  # noqa: E402
    _assert_sweep_ok, _case984, _iso, _place, _sweep,
)

OWN_PR = 42
NAME = f"fix-{ISSUE}-liegt"
OLD = 30 * 3600    # ausserhalb der Ruhefrist von 24 h
YOUNG = 3 * 3600   # innerhalb


def _stale(*, note=f"PR {OWN_PR}: gemergt", name=NAME, **fields) -> dict:
    data = {"name": name, "workflow_type": "bugfix", "current_phase": "phase7_validate",
            "phase_transitions": [], "phase_log": [], "issue_number": ISSUE,
            "ship_status": "done", "ship_note": note,
            "ship_at": _iso(OLD), "last_updated": _iso(OLD)}
    data.update(fields)
    return {k: v for k, v in data.items() if v is not None}


def _closable(tmp_path, label, *, data=None, **kw):
    kw.setdefault("pr_states", {OWN_PR: "MERGED"})
    proj, env = _case984(tmp_path, label, **kw)
    path = _place(proj, data or _stale())
    return proj, env, path


def _archived(proj, name=NAME) -> Path:
    return _wf_dir(proj) / "_archive" / f"{name}.json"


def _logs(proj, name=NAME) -> str:
    return "\n".join(p.read_text() for p in (_wf_dir(proj) / "_log").glob(f"*_{name}.yaml"))


def _assert_closed(env, proj, path, name=NAME) -> dict:
    res = _sweep(env, proj)
    _assert_sweep_ok(res)
    assert "done=1" in res.stdout, res.stdout
    assert not path.exists() and _archived(proj, name).exists(), res.stdout
    return json.loads(_archived(proj, name).read_text())


def _assert_untouched(env, proj, path, name=NAME):
    before = path.read_bytes()
    res = _sweep(env, proj)
    _assert_sweep_ok(res)
    assert path.exists() and path.read_bytes() == before, res.stdout
    assert not _archived(proj, name).exists(), res.stdout


def _lock(proj, sid="s1", raw=None, **entry):
    folder = proj / ".claude" / "session-locks"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{sid}.json").write_text(raw if raw is not None
                                        else json.dumps({"session_id": sid, **entry}))


# --- AC-5 / AC-6 -----------------------------------------------------------

def test_closes_stale_shipped_workflow(tmp_path):
    data = _stale(waiting_on="Warten auf die Pruefung", waiting_at=_iso(OLD),
                  waiting_until=_iso(OLD))
    proj, env, path = _closable(tmp_path, "ac5", data=data)
    log_dir = _wf_dir(proj) / "_log"
    seeded = subprocess.run(
        [sys.executable, "-c", "import time;print(time.strftime('%Y-%m-%d'))"],
        capture_output=True, text=True).stdout.strip()
    (log_dir / f"{seeded}_{NAME}.yaml").write_text("outcome: success\n")
    closed = _assert_closed(env, proj, path)
    assert closed["current_phase"] == "phase7_validate", closed
    for key in ("waiting_on", "waiting_until", "waiting_at"):
        assert not closed.get(key), (key, closed)
    log = _logs(proj)
    assert "shipped-unverified" in log, log
    assert "outcome: success" not in log, log


def test_closes_without_pr_number(tmp_path):
    proj, env, path = _closable(tmp_path, "ac6", data=_stale(note="ausgeliefert"),
                                prs_merged=MERGED_PR, pr_states={})
    _assert_closed(env, proj, path)


# --- AC-7 ------------------------------------------------------------------

QUIET = {
    "ship_at-jung": {"ship_at": "young"},
    "last_updated-jung": {"last_updated": "young"},
    "waiting_at-jung": {"waiting_at": "young", "waiting_on": "x"},
    "ship_at-unlesbar": {"ship_at": "gestern"},
    "last_updated-unlesbar": {"last_updated": "gestern"},
    "keine-zeit": {"ship_at": None, "last_updated": None},
}


@pytest.mark.parametrize("kind", sorted(QUIET))
def test_quiet_period_protects(tmp_path, kind):
    fields = {k: (_iso(YOUNG) if v == "young" else v) for k, v in QUIET[kind].items()}
    proj, env, path = _closable(tmp_path, f"ac7-{kind}", data=_stale(**fields))
    _assert_untouched(env, proj, path)


# --- AC-8 / AC-9 / AC-10 ---------------------------------------------------

@pytest.mark.parametrize("kind", ["offen", "gh-fehler", "ohne-nummer"])
def test_issue_not_closed_protects(tmp_path, kind):
    data = _stale(name="liegt-ohne-nummer", issue_number=None) if kind == "ohne-nummer" else _stale()
    proj, env, path = _closable(tmp_path, f"ac8-{kind}", data=data, fail=kind == "gh-fehler",
                                issue_state="OPEN" if kind == "offen" else "CLOSED")
    _assert_untouched(env, proj, path, data["name"])


@pytest.mark.parametrize("state", ["OPEN", "CLOSED", ""])
def test_own_pr_not_merged_protects(tmp_path, state):
    proj, env, path = _closable(tmp_path, f"ac9-{state or 'fehler'}",
                                pr_states={OWN_PR: state}, prs_merged=MERGED_PR)
    _assert_untouched(env, proj, path)


@pytest.mark.parametrize("kind", ["kein-pr", "pr-abfrage", "git-fehler", "commit-offen"])
def test_fallback_pr_check_protects(tmp_path, kind):
    proj, env, path = _closable(tmp_path, f"ac10-{kind}", data=_stale(note="ausgeliefert"),
                                prs_merged="kein json" if kind == "pr-abfrage"
                                else "[]" if kind == "kein-pr" else MERGED_PR,
                                pr_states={}, unshipped=kind == "commit-offen")
    if kind == "git-fehler":
        _git(proj, "update-ref", "-d", "refs/remotes/origin/main")
    _assert_untouched(env, proj, path)


# --- AC-11 -----------------------------------------------------------------

LOCKS = {
    "workflow": {"workflow": NAME},
    "issue": {"issue": ISSUE},
    "issue-liste": {"issue": f"11,{ISSUE}"},
}


@pytest.mark.parametrize("kind", sorted(LOCKS) + ["unlesbar", "aktiv"])
def test_active_or_locked_protects(tmp_path, kind):
    proj, env, path = _closable(tmp_path, f"ac11-{kind}")
    if kind == "aktiv":
        _write_active(proj, _stale())
    elif kind == "unlesbar":
        _lock(proj, raw="{kaputt")
    else:
        _lock(proj, pid=os.getpid(), last_seen=0, **LOCKS[kind])
    _assert_untouched(env, proj, path)


def test_dead_lock_does_not_protect(tmp_path):
    proj, env, path = _closable(tmp_path, "ac11-tot")
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    _lock(proj, pid=dead.pid, last_seen=0, workflow=NAME, issue=ISSUE)
    _assert_closed(env, proj, path)


# --- AC-12 / AC-13 ---------------------------------------------------------

@pytest.mark.parametrize("fields", [
    {"current_phase": "phase6_implement"}, {"current_phase": "phase6b_adversary"},
    {"ship_status": "open"}, {"ship_status": "skipped"}, {"ship_status": None},
], ids=["phase6", "phase6b", "open", "skipped", "ohne"])
def test_other_phase_or_status_untouched(tmp_path, fields):
    label = "-".join(str(v) for v in fields.values())
    proj, env, path = _closable(tmp_path, f"ac12-{label}", data=_stale(**fields))
    _assert_untouched(env, proj, path)


def test_only_sweep_closes_and_is_idempotent(tmp_path):
    proj, env, path = _closable(tmp_path, "ac13")
    res = _endstate(env, proj, NAME)
    assert res.returncode == 0, res.stderr
    assert path.exists() and not _archived(proj).exists(), res.stdout
    path.write_text(json.dumps(_stale()))  # endstate darf den Stand fortschreiben
    _assert_closed(env, proj, path)
    before = _archived(proj).read_bytes()
    res = _sweep(env, proj)
    _assert_sweep_ok(res)
    assert "done=0" in res.stdout and _archived(proj).read_bytes() == before, res.stdout


# --- Gegenpruefung F001: Stand aendert sich waehrend der Netzabfrage --------

WORKFLOW_PY = Path(__file__).resolve().parent.parent / "core" / "hooks" / "workflow.py"
OTHER = f"fix-{ISSUE}-zweiter"

GH_HOOK_WRAPPER = r"""#!/bin/bash
if [ "$1" = "issue" ] && [ "$2" = "view" ] && [ -n "${GH_HOOK:-}" ] \
    && [ ! -e "$GH_HOOK_DONE" ]; then
  touch "$GH_HOOK_DONE"
  ( eval "$GH_HOOK" ) >/dev/null 2>&1
fi
exec "$(dirname "$0")/gh-real" "$@"
"""


def _with_hook(proj, env, hook: str) -> None:
    """Ersatz-gh fuehrt beim ersten `issue view` einmal `hook` aus (echte CLI)."""
    bindir = proj.parent / "bin"
    (bindir / "gh").rename(bindir / "gh-real")
    (bindir / "gh").write_text(GH_HOOK_WRAPPER)
    (bindir / "gh").chmod(0o755)
    env["GH_HOOK"] = hook
    env["GH_HOOK_DONE"] = str(proj.parent / "hook.done")


def _cli(*args) -> str:
    quoted = " ".join(f"'{a}'" for a in args)
    return f"'{sys.executable}' '{WORKFLOW_PY}' {quoted}"


def _hook(proj, kind: str) -> str:
    active = proj / ".claude" / "active_workflow"
    activate = f"printf '%s' '{NAME}' > '{active}'"
    release = f"rm -f '{active}'"
    if kind == "waiting":
        return f"{activate}; {_cli('waiting', 'neue Arbeit')}; {release}"
    if kind == "phase":
        return f"{activate}; {_cli('phase', 'phase6_implement')}; {release}"
    if kind == "aktiv":
        return activate
    lock = proj / ".claude" / "session-locks"
    entry = json.dumps({"session_id": "neu", "pid": os.getpid(), "last_seen": 0,
                        "workflow": NAME})
    return f"mkdir -p '{lock}'; printf '%s' '{entry}' > '{lock}/neu.json'"


@pytest.mark.parametrize("kind", ["waiting", "phase", "aktiv", "lock"])
def test_change_during_network_check_protects(tmp_path, kind):
    proj, env, path = _closable(tmp_path, f"f001-{kind}")
    _with_hook(proj, env, _hook(proj, kind))
    res = _sweep(env, proj)
    _assert_sweep_ok(res)
    assert path.exists() and not _archived(proj).exists(), res.stdout
    if kind in ("waiting", "phase"):
        data = json.loads(path.read_text())
        assert (data.get("waiting_on") == "neue Arbeit") if kind == "waiting" \
            else data["current_phase"] == "phase6_implement", data


def test_change_during_network_check_keeps_other_state(tmp_path):
    proj, env, path = _closable(tmp_path, "f001-zwei")
    other = _place(proj, _stale(name=OTHER))
    _with_hook(proj, env, _hook(proj, "waiting"))
    res = _sweep(env, proj)
    _assert_sweep_ok(res)
    assert path.exists() and not _archived(proj).exists(), res.stdout
    assert not other.exists() and _archived(proj, OTHER).exists(), res.stdout


# --- Gegenpruefung F002: PR-Nummer in anderer Schreibweise ------------------

@pytest.mark.parametrize("note", ["PR #43 offen", "Nachtrag PR 43 offen", "pr 43",
                                  " PR 43 offen"],
                         ids=["raute", "nachtrag", "klein", "leerzeichen"])
def test_unparsed_pr_number_protects(tmp_path, note):
    proj, env, path = _closable(tmp_path, f"f002-{note.strip().replace(' ', '_')}",
                                data=_stale(note=note), prs_merged=MERGED_PR, pr_states={})
    _assert_untouched(env, proj, path)


# --- Gegenpruefung F003: unlesbarer Lock-Ordner ----------------------------

def test_unreadable_lock_folder_protects(tmp_path):
    proj, env, path = _closable(tmp_path, "f003")
    folder = proj / ".claude" / "session-locks"
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0)
    try:
        _assert_untouched(env, proj, path)
    finally:
        folder.chmod(0o755)
