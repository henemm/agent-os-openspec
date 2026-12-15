"""#947: `workflow.py endstate` schliesst Auftraege ohne PR ab (Analyse, Betrieb).

Endet ein Auftrag in `phase8_complete` ohne PR, blieb `ship_status: open` stehen und
die Fusszeile zeigte dauerhaft ⏳ bzw. ❗. Jetzt setzt der Abgleich aus #927 zusaetzlich
`ship_status: skipped`, wenn das Issue geschlossen ist, es keinen PR zur Nummer gibt
(`gh pr list --state all`) und kein Commit mit `#N` ausserhalb von `origin/main` liegt.

Fake-`gh` (bash) in <case>/bin protokolliert jeden Aufruf in GH_LOG und bedient
`gh issue view N --json state` (GH_ISSUE_STATE), `gh pr list ... --state merged`
(GH_PRS_MERGED) und `gh pr list ... --state all` (GH_PRS_ALL). GH_FAIL=1 -> jeder
Aufruf endet mit Exit 1. Das Projekt ist ein echtes Git-Wegwerf-Repo mit `origin/main`.
"""

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
WORKFLOW_PY = REPO_ROOT / "core" / "hooks" / "workflow.py"
VALIDATE_DOC = REPO_ROOT / "docs" / "befehle" / "60-validate.md"

ISSUE = "9470"
WF = f"fix-{ISSUE}-ohne-pr"
OWN_PR = json.dumps([{"number": 7, "title": f"fix(#{ISSUE}): x", "body": "", "state": "OPEN"}])
MERGED_PR = json.dumps([{"number": 8, "title": f"fix(#{ISSUE}): x", "body": ""}])

GH_STUB = r"""#!/bin/bash
printf '%s\n' "$*" >> "$GH_LOG"
if [ "${GH_FAIL:-0}" = "1" ]; then exit 1; fi
if [ "$1" = "issue" ] && [ "$2" = "view" ]; then
  printf '{"state": "%s"}\n' "${GH_ISSUE_STATE:-OPEN}"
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

def _git(cwd: Path, *args) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True)


def _init_repo(proj: Path, unshipped: bool) -> None:
    _git(proj, "init", "-q", "-b", "main")
    _git(proj, "config", "user.email", "test@example.invalid")
    _git(proj, "config", "user.name", "Test")
    _git(proj, "config", "commit.gpgsign", "false")
    (proj / "README.md").write_text("x\n")
    (proj / ".gitignore").write_text(".claude/\n_home/\n")
    _git(proj, "add", "README.md", ".gitignore")
    _git(proj, "commit", "-q", "-m", "init")
    _git(proj, "update-ref", "refs/remotes/origin/main", "HEAD")
    if unshipped:
        _git(proj, "checkout", "-q", "-b", "fix/ohne-pr")
        (proj / "code.txt").write_text("y\n")
        _git(proj, "add", "code.txt")
        _git(proj, "commit", "-q", "-m", f"fix: Analyse-Werkzeug (#{ISSUE})")
        _git(proj, "checkout", "-q", "main")


def _data(phase: str = "phase8_complete", **fields) -> dict:
    data = {"name": WF, "workflow_type": "bugfix", "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _case(tmp_path: Path, label: str, *, issue_state: str = "CLOSED", prs_all: str = "[]",
          prs_merged: str = "[]", fail: bool = False, auto: bool = False,
          unshipped: bool = False):
    root = tmp_path / label
    proj = root / "proj"
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_archive").mkdir(parents=True)
    (proj / "_home").mkdir()
    _init_repo(proj, unshipped)
    bindir = root / "bin"
    bindir.mkdir()
    stub = bindir / "gh"
    stub.write_text(GH_STUB)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    log = root / "gh.log"
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_", "GIT_"))}
    env.update({
        "CLAUDE_PROJECT_DIR": str(proj),
        "HOME": str(proj / "_home"),
        "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
        "GH_LOG": str(log),
        "GH_ISSUE_STATE": issue_state,
        "GH_PRS_ALL": prs_all,
        "GH_PRS_MERGED": prs_merged,
        "GH_FAIL": "1" if fail else "0",
        "OPENSPEC_ISSUE_CLAIM": "0",
        "OPENSPEC_AUTONOMY": "auto" if auto else "manual",
    })
    return proj, env


def _wf_dir(proj: Path) -> Path:
    return proj / ".claude" / "workflows"


def _write_active(proj: Path, data: dict) -> Path:
    path = _wf_dir(proj) / f"{data['name']}.json"
    path.write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(data["name"])
    return path


def _endstate(env, proj, *args):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "endstate", *args],
                          capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _baseline_footer(tmp_path: Path, label: str, status: str, auto: bool) -> str:
    """Fusszeile ohne jeden Abgleich (gh scheitert): der heutige Stand."""
    proj, env = _case(tmp_path, f"base-{label}", fail=True, auto=auto)
    _write_active(proj, _data(ship_status=status, ship_note="x"))
    res = _endstate(env, proj)
    assert res.returncode == 0, res.stderr
    return _kv(res.stdout, "FOOTER") or ""


def _assert_unchanged(tmp_path, label, status, auto, **kw):
    proj, env = _case(tmp_path, label, auto=auto, **kw)
    active = _write_active(proj, _data(ship_status=status, ship_note="x"))
    before = active.read_bytes()
    res = _endstate(env, proj)
    assert res.returncode == 0, (label, res.stderr)
    assert _kv(res.stdout, "SHIP_STATUS") == status, (label, res.stdout)
    assert "ARCHIVED=" not in res.stdout, (label, res.stdout)
    assert active.exists() and active.read_bytes() == before, label
    assert not any((_wf_dir(proj) / "_archive").iterdir()), label
    footer = _kv(res.stdout, "FOOTER") or ""
    assert footer == _baseline_footer(tmp_path, label, status, auto), (label, res.stdout)


# --- AC-1 ------------------------------------------------------------------

def test_ac1_closed_issue_without_pr_becomes_skipped(tmp_path):
    for auto in (False, True):
        for status in ("open", "running", "failed"):
            label = f"ac1-{status}-{'auto' if auto else 'manual'}"
            proj, env = _case(tmp_path, label, auto=auto)
            _write_active(proj, _data(ship_status=status, ship_note="x",
                                      waiting_on="Auslieferung"))
            res = _endstate(env, proj)
            assert res.returncode == 0, (label, res.stderr)
            assert _kv(res.stdout, "ENDSTATE") == "done", (label, res.stdout)
            footer = _kv(res.stdout, "FOOTER") or ""
            assert footer.startswith("✅ Erledigt"), (label, res.stdout)
            assert "⏳" not in footer and "❗" not in footer, (label, res.stdout)
            assert _kv(res.stdout, "SHIP_STATUS") == "skipped", (label, res.stdout)
            archived = _wf_dir(proj) / "_archive" / f"{WF}.json"
            assert archived.exists(), (label, res.stdout)
            state = json.loads(archived.read_text())
            assert state["ship_status"] == "skipped", label
            assert state.get("ship_note") == "Abgleich: Issue geschlossen, kein PR", label
            assert not state.get("waiting_on"), label


# --- AC-2 ------------------------------------------------------------------

def test_ac2_open_pr_leaves_state_unchanged(tmp_path):
    for status in ("open", "running", "failed"):
        _assert_unchanged(tmp_path, f"ac2-{status}", status, False, prs_all=OWN_PR)
    body_pr = json.dumps([{"number": 9, "title": "Analyse", "body": f"Refs #{ISSUE}",
                           "state": "OPEN"}])
    _assert_unchanged(tmp_path, "ac2-body", "open", True, prs_all=body_pr)


# --- AC-3 ------------------------------------------------------------------

def test_ac3_issue_open_or_gh_error_leaves_state_unchanged(tmp_path):
    _assert_unchanged(tmp_path, "ac3-issue-open", "open", False, issue_state="OPEN")
    _assert_unchanged(tmp_path, "ac3-gh-error", "running", True, fail=True)


# --- AC-4 ------------------------------------------------------------------

def test_ac4_unshipped_commit_keeps_state(tmp_path):
    for status in ("open", "failed"):
        _assert_unchanged(tmp_path, f"ac4-{status}", status, False, unshipped=True)


# --- AC-5 ------------------------------------------------------------------

def test_ac5_merged_pr_still_done(tmp_path):
    proj, env = _case(tmp_path, "ac5", prs_all=MERGED_PR, prs_merged=MERGED_PR)
    _write_active(proj, _data(ship_status="running", ship_note="CI"))
    res = _endstate(env, proj)
    assert res.returncode == 0, res.stderr
    assert _kv(res.stdout, "SHIP_STATUS") == "done", res.stdout
    archived = _wf_dir(proj) / "_archive" / f"{WF}.json"
    assert json.loads(archived.read_text())["ship_status"] == "done"


# --- AC-6 ------------------------------------------------------------------

def test_ac6_validate_doc_names_skipped_for_runs_without_pr():
    text = VALIDATE_DOC.read_text(encoding="utf-8")
    assert "skipped" in text
    low = text.lower()
    assert "analyse" in low and "betrieb" in low
    assert "kein pr" in low or "ohne pr" in low
    assert "abgleich" in low
