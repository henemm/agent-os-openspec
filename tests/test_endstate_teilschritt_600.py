"""Teilschritt statt „ist fertig“ bei offenem Epic (Issue #600).

Spec: docs/specs/fast/fix-600-teilschritt-nicht-fertig.md (AC-1 bis AC-5).

Vertraege, die diese Tests festlegen (die Spec nennt Namen nur teilweise; die
uebrigen sind die Annahme dieses Tests und in der Implementierung so zu bauen):

- `workflow.end_state(..., partial=None)`: rein. `partial={"title": T}` aendert nur
  die ✅-Zeile zu „Teilschritt T von #N ist fertig, #N bleibt offen“.
- `next_suggestion.issue_facts(root, number, timeout_s=...)`: `gh api issues/N`,
  fail-open (None bei fehlendem gh, Exit != 0, Zeitlimit, kaputtem JSON), sonst
  `{"state": "open"|"closed", "labels": [str, ...] (klein), "open_children": bool}`.
  `open_children` aus `sub_issues_summary` (total - completed > 0).
- Cache `<root>/.claude/issue_facts.json` mit Zeitstempel:
  `next_suggestion.write_issue_facts(root, number, facts, now=None) -> bool` und
  `next_suggestion.read_issue_facts(root, number, ttl_s=..., now=None) -> dict|None`.
- `workflow.partial_from_facts(data, facts) -> {"title": str} | None`: Teilschritt,
  wenn Issue nicht geschlossen UND (Label `epic` ODER offene Unter-Issues ODER
  `ship_status == "done"`); None bei `facts is None`.
- `workflow.queue_end_args(data)["partial"]`: nur aus dem Cache (kein Netz).
- `start --issue N` / `find N`: offenes Epic -> Zeile
  `EPIC_WARNUNG=#N ist ein Epic, bitte ein Kind-Issue verwenden`.

`gh` ist ein Python-Stub in <case>/bin (PATH vorangestellt), kein Netz. Module werden
erst im Testkoerper importiert, fehlende Namen erscheinen als einzelne Test-FAILs.
"""

import json
import os
import stat
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"

N = 600
WF = "fix-600-teil-login"
WARN = f"EPIC_WARNUNG=#{N} ist ein Epic, bitte ein Kind-Issue verwenden"
DONE_TAIL = "."

EPIC_ISSUE = {"number": N, "title": "Epic: Login neu", "state": "open",
              "labels": [{"name": "epic"}],
              "sub_issues_summary": {"total": 3, "completed": 1}}
CHILDREN_ISSUE = {"number": N, "title": "Plan Login", "state": "open", "labels": [],
                  "sub_issues_summary": {"total": 2, "completed": 0}}
NORMAL_ISSUE = {"number": N, "title": "Kleiner Fix", "state": "open",
                "labels": [{"name": "bug"}],
                "sub_issues_summary": {"total": 0, "completed": 0}}
CLOSED_EPIC = {"number": N, "title": "Epic: Login neu", "state": "closed",
               "labels": [{"name": "epic"}],
               "sub_issues_summary": {"total": 3, "completed": 3}}

GH_STUB = """#!{py}
import json, os, re, sys, time
with open(os.environ["GH_LOG"], "a") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\\n")
mode = os.environ.get("GH_MODE", "")
if mode == "sleep":
    time.sleep(20)
if mode == "fail":
    sys.stderr.write("HTTP 500 boom\\n")
    sys.exit(1)
if mode == "garbage":
    print("kein json")
    sys.exit(0)
args = sys.argv[1:]
path = args[1] if len(args) > 1 and args[0] == "api" else ""
path = re.sub(r"^repos/[^/]+/[^/]+/", "", path)
issues = json.loads(os.environ.get("GH_ISSUES", "{{}}"))
m = re.fullmatch(r"issues/([0-9]+)", path)
if m and m.group(1) in issues:
    print(json.dumps(issues[m.group(1)]))
    sys.exit(0)
if m or path.endswith("/parent"):
    sys.stderr.write("gh: Not Found (HTTP 404)\\n")
    sys.exit(1)
print("[]")
"""


# --- Helpers ---------------------------------------------------------------

def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _ns():
    sys.path.insert(0, str(HOOKS_DIR))
    import next_suggestion  # noqa: PLC0415
    return next_suggestion


def _data(phase: str = "phase8_complete", **fields) -> dict:
    data = {"name": WF, "workflow_type": "feature", "current_phase": phase,
            "issue_number": str(N), "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _project(root: Path, active: "dict | None" = None) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    (proj / "_home").mkdir()
    if active is not None:
        (wf_dir / f"{active['name']}.json").write_text(json.dumps(active))
        (proj / ".claude" / "active_workflow").write_text(active["name"])
    return proj


def _bindir(root: Path, gh: bool) -> Path:
    bindir = root / "bin"
    bindir.mkdir(exist_ok=True)
    py = bindir / "python3"
    if not py.exists():
        py.symlink_to(sys.executable)
    if gh:
        stub = bindir / "gh"
        stub.write_text(GH_STUB.format(py=sys.executable))
        stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return bindir


def _env(proj: Path, root: Path, *, gh: bool = True, issue: "dict | None" = None,
         mode: str = "") -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_", "GH_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["OPENSPEC_ISSUE_CLAIM"] = "0"
    env["PATH"] = str(_bindir(root, gh))  # nur Stub + python3: kein echtes gh
    env["GH_LOG"] = str(root / "gh.log")
    env["GH_ISSUES"] = json.dumps({str(N): issue} if issue else {})
    env["GH_MODE"] = mode
    return env


def _cli(proj: Path, env: dict, *args: str, timeout: float = 60):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=env, cwd=str(proj), timeout=timeout)


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _partial_line(title: str) -> str:
    return f"Teilschritt {title} von #{N} ist fertig, #{N} bleibt offen"


def _assert_partial(line: str):
    assert line is not None
    assert line.startswith("✅ Erledigt: Teilschritt "), line
    assert f"#{N} bleibt offen" in line, line
    assert not line.startswith(f"✅ Erledigt: #{N} ist fertig"), line
    assert line.endswith(DONE_TAIL), line


def _assert_plain_done(line: str):
    assert line is not None
    assert line.startswith(f"✅ Erledigt: #{N} ist fertig"), line
    assert "Teilschritt" not in line and "bleibt offen" not in line, line


def _in_process_gh(monkeypatch, tmp_path: Path, *, gh: bool = True,
                   issue: "dict | None" = None, mode: str = "") -> Path:
    """Stub-gh fuer Aufrufe im Testprozess (shutil.which liest os.environ)."""
    proj = _project(tmp_path)
    for key, val in _env(proj, tmp_path, gh=gh, issue=issue, mode=mode).items():
        if key in ("PATH", "GH_LOG", "GH_ISSUES", "GH_MODE", "CLAUDE_PROJECT_DIR"):
            monkeypatch.setenv(key, val)
    return proj


# --- AC-1: end_state mit partial ----------------------------------------------

def test_end_state_partial_line():
    wf = _wf()
    line = wf.end_state(_data(), partial={"title": "Login-Teil"})["line"]
    assert line == f"✅ Erledigt: {_partial_line('Login-Teil')}{DONE_TAIL}", line


def test_end_state_partial_archived_and_shipped():
    wf = _wf()
    for data, archived in ((_data(phase="phase6_implement"), True),
                           (_data(ship_status="done"), False)):
        state = wf.end_state(data, archived=archived, partial={"title": "Login-Teil"})
        assert state["kind"] == "done", state
        _assert_partial(state["line"])
        assert "Login-Teil" in state["line"], state["line"]


# --- AC-2: ohne partial unveraendert --------------------------------------------

def test_end_state_without_partial_unchanged():
    wf = _wf()
    for data in (_data(), _data(ship_status="done")):
        base = wf.end_state(data)
        assert wf.end_state(data, partial=None) == base
        _assert_plain_done(base["line"])


# --- Teilschritt-Entscheidung aus Fakten (AC-1/AC-2) -----------------------------


# --- AC-3: Abruf fail-open --------------------------------------------------------


# --- AC-1/AC-2 ueber die CLI --------------------------------------------------------


# --- AC-4: Plan und Seitenleiste wie endstate, end_state rein --------------------------


# --- AC-5: Epic-Warnung in start und find ----------------------------------------------


