"""#984: Ausgelieferte Workflows bleiben nicht auf `failed`/`running` stehen.

`ship-sweep` nimmt alle `SHIP_PENDING_VALUES`; der in `ship_note` genannte eigene PR
(`PR <N>: ...`, so schreibt `scripts/ship.py`) entscheidet vor allen anderen Regeln
(`gh pr view <N> --json state`); frisches `running` (< 3600 s) bleibt liegen; die
Obergrenze greift erst nach Sortierung nach `ship_at` (neueste zuerst).

Nutzt Wegwerf-Repo und Helfer aus test_endstate_ohne_pr_947.py, ersetzt aber das
Fake-`gh` durch eine rueckwaertskompatible Erweiterung:
- `gh issue view N`  -> GH_ISSUE_STATE_<N>, sonst GH_ISSUE_STATE
- `gh pr view N`     -> GH_PR_STATE_<N> (`{"state": ...}`, mit `-q/--jq` nur der Wert);
                        fehlt die Variable oder GH_PR_VIEW_FAIL=1 -> Exit 1;
                        GH_PR_VIEW_RAW=<text> -> genau dieser Text (unklare Auskunft)
"""

import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_endstate_ohne_pr_947 import (  # noqa: E402
    ISSUE, MERGED_PR, WF, _case, _data, _endstate, _kv, _wf_dir, _write_active,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"

OWN_PR = 42      # eigener PR aus ship_note
OLDER_PR = 8     # aelterer, gemergter PR zum Issue (MERGED_PR aus #947)

GH_STUB_984 = r"""#!/bin/bash
printf '%s\n' "$*" >> "$GH_LOG"
if [ "${GH_FAIL:-0}" = "1" ]; then exit 1; fi
if [ "$1" = "issue" ] && [ "$2" = "view" ]; then
  var="GH_ISSUE_STATE_$3"
  printf '{"state": "%s"}\n' "${!var:-${GH_ISSUE_STATE:-OPEN}}"
  exit 0
fi
if [ "$1" = "pr" ] && [ "$2" = "view" ]; then
  if [ "${GH_PR_VIEW_FAIL:-0}" = "1" ]; then exit 1; fi
  if [ -n "${GH_PR_VIEW_RAW:-}" ]; then printf '%s\n' "$GH_PR_VIEW_RAW"; exit 0; fi
  var="GH_PR_STATE_$3"
  val="${!var:-}"
  if [ -z "$val" ]; then exit 1; fi
  case " $* " in
    *" -q "*|*" --jq "*) printf '%s\n' "$val"; exit 0 ;;
  esac
  printf '{"state": "%s"}\n' "$val"
  exit 0
fi
if [ "$1" = "pr" ] && [ "$2" = "list" ]; then
  case " $* " in
    *" --state all "*) printf '%s\n' "${GH_PRS_ALL:-[]}"; exit 0 ;;
    *" --state merged "*) printf '%s\n' "${GH_PRS_MERGED:-[]}"; exit 0 ;;
  esac
  printf '[]\n'
  exit 0
fi
exit 1
"""


# --- Helpers ---------------------------------------------------------------

def _case984(tmp_path, label, *, pr_states=None, issue_states=None, **kw):
    proj, env = _case(tmp_path, label, **kw)
    (proj.parent / "bin" / "gh").write_text(GH_STUB_984)
    for num, state in (pr_states or {}).items():
        env[f"GH_PR_STATE_{num}"] = state
    for num, state in (issue_states or {}).items():
        env[f"GH_ISSUE_STATE_{num}"] = state
    return proj, env


def _iso(seconds_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(seconds=seconds_ago)).isoformat(timespec="seconds")


OLD = 2 * 3600       # aelter als 3600 s
FRESH = 60           # juenger als 3600 s


def _note(status: str, pr: int) -> str:
    return {"open": f"PR {pr} offen, CI grün, noch nicht gemergt",
            "running": f"PR {pr}: CI läuft",
            "failed": f"PR {pr}: Schließ-Vermerk fehlt"}[status]


def _state(name, status, note, *, ship_at=None, issue=ISSUE, phase="phase8_complete") -> dict:
    data = _data(phase=phase, name=name, ship_status=status, ship_note=note, issue_number=issue)
    if ship_at is not None:
        data["ship_at"] = ship_at
    return data


def _place(proj, data, archived=False) -> Path:
    folder = _wf_dir(proj) / "_archive" if archived else _wf_dir(proj)
    path = folder / f"{data['name']}.json"
    path.write_text(json.dumps(data))
    return path


def _sweep(env, proj):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "ship-sweep"],
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=120)


def _find(proj, name):
    for d in (_wf_dir(proj), _wf_dir(proj) / "_archive"):
        p = d / f"{name}.json"
        if p.exists():
            return p
    return None


def _status(proj, name):
    p = _find(proj, name)
    return json.loads(p.read_text()).get("ship_status") if p else None


def _assert_sweep_ok(res):
    assert res.returncode == 0, res.stderr
    assert "done=" in res.stdout and "skipped=" in res.stdout and "open=" in res.stdout, res.stdout


# --- AC-1 ------------------------------------------------------------------

@pytest.mark.parametrize("archived", [False, True], ids=["phase8", "archiv"])
@pytest.mark.parametrize("status", ["open", "running", "failed"])
def test_ac1_issue_zu_pr_gemergt_wird_done(tmp_path, status, archived):
    proj, env = _case984(tmp_path, f"ac1-{status}-{archived}", prs_all=MERGED_PR,
                         prs_merged=MERGED_PR, pr_states={OLDER_PR: "MERGED"})
    name = f"ac1-{status}"
    _place(proj, _state(name, status, _note(status, OLDER_PR), ship_at=_iso(OLD)), archived)
    res = _sweep(env, proj)
    _assert_sweep_ok(res)
    assert _status(proj, name) == "done", (status, archived, res.stdout)
    assert (_wf_dir(proj) / "_archive" / f"{name}.json").exists(), res.stdout


# --- AC-2 ------------------------------------------------------------------

def _assert_unchanged_after(run, proj, env, name, path, before):
    res = run(env, proj)
    assert res.returncode == 0, res.stderr
    assert path.exists() and path.read_bytes() == before, (name, res.stdout)
    assert not (_wf_dir(proj) / "_archive" / f"{name}.json").exists(), (name, res.stdout)
    return res


@pytest.mark.parametrize("status", ["open", "running", "failed"])
def test_ac2_eigener_pr_offen_sweep_unveraendert(tmp_path, status):
    proj, env = _case984(tmp_path, f"ac2-sweep-{status}", prs_all=MERGED_PR, prs_merged=MERGED_PR,
                         pr_states={OWN_PR: "OPEN", OLDER_PR: "MERGED"})
    name = f"ac2-{status}"
    path = _place(proj, _state(name, status, _note(status, OWN_PR), ship_at=_iso(OLD)))
    before = path.read_bytes()
    _assert_unchanged_after(_sweep, proj, env, name, path, before)


@pytest.mark.parametrize("status", ["open", "running", "failed"])
def test_ac2_eigener_pr_offen_endstate_unveraendert(tmp_path, status):
    proj, env = _case984(tmp_path, f"ac2-end-{status}", prs_all=MERGED_PR, prs_merged=MERGED_PR,
                         pr_states={OWN_PR: "OPEN", OLDER_PR: "MERGED"})
    path = _write_active(proj, _state(WF, status, _note(status, OWN_PR), ship_at=_iso(OLD)))
    before = path.read_bytes()
    res = _assert_unchanged_after(_endstate, proj, env, WF, path, before)
    assert _kv(res.stdout, "SHIP_STATUS") == status, res.stdout
    assert "ARCHIVED=" not in res.stdout, res.stdout


# --- Zusatz (PO-Briefing): unklare oder gescheiterte `gh pr view`-Auskunft ----

UNCLEAR = {
    "exit1": {"GH_PR_VIEW_FAIL": "1"},
    "kein-json": {"GH_PR_VIEW_RAW": "das ist kein json"},
    "leer": {"GH_PR_VIEW_RAW": "{}"},
    "unbekannt": {"GH_PR_VIEW_RAW": '{"state": "WEIRD"}'},
}


@pytest.mark.parametrize("kind", sorted(UNCLEAR))
@pytest.mark.parametrize("cmd", ["sweep", "endstate"])
def test_pr_view_unklar_aendert_nichts(tmp_path, kind, cmd):
    """Stand failed, Issue zu, aelterer PR gemergt, eigener PR nicht eindeutig -> unveraendert."""
    proj, env = _case984(tmp_path, f"unklar-{kind}-{cmd}", prs_all=MERGED_PR, prs_merged=MERGED_PR,
                         pr_states={OLDER_PR: "MERGED"})
    env.update(UNCLEAR[kind])
    note = _note("failed", OWN_PR)
    if cmd == "sweep":
        path = _place(proj, _state("unklar", "failed", note, ship_at=_iso(OLD)))
        before = path.read_bytes()
        _assert_unchanged_after(_sweep, proj, env, "unklar", path, before)
    else:
        path = _write_active(proj, _state(WF, "failed", note, ship_at=_iso(OLD)))
        before = path.read_bytes()
        res = _assert_unchanged_after(_endstate, proj, env, WF, path, before)
        assert _kv(res.stdout, "SHIP_STATUS") == "failed", res.stdout


# --- AC-3 ------------------------------------------------------------------

@pytest.mark.parametrize("archived", [False, True], ids=["phase8", "archiv"])
def test_ac3_failed_eigener_pr_gemergt_issue_wieder_offen_wird_done(tmp_path, archived):
    proj, env = _case984(tmp_path, f"ac3-{archived}", issue_state="OPEN",
                         pr_states={OWN_PR: "MERGED"})
    name = "ac3-failed"
    _place(proj, _state(name, "failed", _note("failed", OWN_PR), ship_at=_iso(OLD)), archived)
    res = _sweep(env, proj)
    _assert_sweep_ok(res)
    assert _status(proj, name) == "done", res.stdout
    assert (_wf_dir(proj) / "_archive" / f"{name}.json").exists(), res.stdout


# --- AC-4 ------------------------------------------------------------------

@pytest.mark.parametrize("status,note", [
    ("open", "x"), ("running", "gepusht, PR und CI stehen noch aus"),
    ("failed", "PR konnte nicht angelegt werden"),
    ("open", _note("open", OWN_PR)), ("running", _note("running", OWN_PR)),
], ids=["open-ohne-pr", "running-ohne-pr", "failed-ohne-pr", "open-pr-gemergt", "running-pr-gemergt"])
def test_ac4_issue_offen_ohne_beleg_unveraendert(tmp_path, status, note):
    proj, env = _case984(tmp_path, f"ac4-{status}-{abs(hash(note))}", issue_state="OPEN",
                         prs_all=MERGED_PR, prs_merged=MERGED_PR,
                         pr_states={OWN_PR: "MERGED", OLDER_PR: "MERGED"})
    name = f"ac4-{status}"
    path = _place(proj, _state(name, status, note, ship_at=_iso(OLD)))
    before = path.read_bytes()
    _assert_unchanged_after(_sweep, proj, env, name, path, before)


# --- AC-5 ------------------------------------------------------------------

@pytest.mark.parametrize("note", ["x", _note("running", OLDER_PR)], ids=["ohne-pr", "mit-pr"])
def test_ac5_frisches_running_bleibt_liegen(tmp_path, note):
    proj, env = _case984(tmp_path, f"ac5-{abs(hash(note))}", prs_all=MERGED_PR,
                         prs_merged=MERGED_PR, pr_states={OLDER_PR: "MERGED"})
    name = "ac5-running"
    path = _place(proj, _state(name, "running", note, ship_at=_iso(FRESH)))
    before = path.read_bytes()
    _assert_unchanged_after(_sweep, proj, env, name, path, before)


def test_ac5_running_ohne_ship_at_wird_abgeglichen(tmp_path):
    """Spec Punkt 3: fehlt `ship_at`, darf der Sweep `running` anfassen."""
    proj, env = _case984(tmp_path, "ac5-ohne-at", prs_all=MERGED_PR, prs_merged=MERGED_PR,
                         pr_states={OLDER_PR: "MERGED"})
    name = "ac5-ohne-at"
    _place(proj, _state(name, "running", _note("running", OLDER_PR)))
    _assert_sweep_ok(_sweep(env, proj))
    assert _status(proj, name) == "done"


# --- AC-6 ------------------------------------------------------------------

def test_ac6_neuer_stand_hinter_vielen_alten_wird_abgeglichen(tmp_path):
    sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
    import workflow
    limit = workflow.SHIP_SWEEP_LIMIT
    old_issues = {str(1000 + i): "OPEN" for i in range(limit + 1)}
    proj, env = _case984(tmp_path, "ac6", prs_all=MERGED_PR, prs_merged=MERGED_PR,
                         issue_states={**old_issues, ISSUE: "CLOSED"})
    old_names = []
    for i, issue in enumerate(old_issues):
        name = f"a-alt-{i:02d}"
        old_names.append(name)
        _place(proj, _state(name, "open", "x", issue=issue, ship_at=_iso(30 * 86400 + i)))
    # Archiv wird nach dem Arbeitsordner durchsucht: neuer Stand dort, alphabetisch zuletzt.
    _place(proj, _state("zz-neu", "open", "x", ship_at=_iso(OLD)), archived=True)
    res = _sweep(env, proj)
    _assert_sweep_ok(res)
    assert _status(proj, "zz-neu") == "done", res.stdout
    assert all(_status(proj, n) == "open" for n in old_names), res.stdout
