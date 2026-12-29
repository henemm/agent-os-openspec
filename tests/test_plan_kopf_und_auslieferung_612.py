"""Plan-Pane 4.13.0: Issue-Kurzfassung im Kopf und Auslieferung als eigener Schritt.

Zwei Befunde aus dem Alltag:
1. Der Plan-Kopf zeigte nur sechs Wörter des Issue-Titels. Jetzt steht dort der
   volle Titel (umbrochen) und darunter „Problem: …“ / „Ziel: …“ aus dem Issue-Text
   (`extract_issue_brief`, Cache `.claude/issue_briefs.json`, CLI `issue-brief`).
2. `phase8_complete` fiel VOR Commit, Push, PR, CI und Merge; der Plan zeigte
   „✔ 8 Fertig / ✅ Erledigt“, während noch ausgeliefert wurde. Jetzt setzt Phase 8
   `ship_status: open`, `ship-status` (auch aus `scripts/ship.py`) führt ihn weiter,
   und erst `done`/`skipped` macht ✅ — Plan, Fußzeile und Seitenleiste gleich.

Stub-`gh` (bash) liegt in <case>/bin: protokolliert jeden Aufruf in GH_LOG, gibt
${GH_TITLE} aus (hier ein JSON-Objekt wie `gh api .../issues/N`) und endet mit
${GH_EXIT:-0}.
"""

import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
SCRIPTS_DIR = REPO_ROOT / "scripts"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"
COMMANDS_DIR = REPO_ROOT / "core" / "commands"

ISSUE = "4130"
WF = f"feat-{ISSUE}-plan"
STEP_MARKS = ("✔", "▶", "○", "✘")
DONE_TAIL = "."
WAIT_TAIL = ". Du musst nichts tun, ich melde mich."
KIND_PREFIX = {"done": "✅ Erledigt: ", "waiting": "⏳ Läuft noch: ", "you": "❗ Du: "}

LONG_TITLE = ("Paket F: Profile (Vorlieben je Person, von der KI gepflegt, "
              "bei Buchungen vorgeschlagen)")

BODY_DE = """<!-- Vorlage: bitte ausfuellen -->
## Problem
Heute merkt sich die App **keine** Vorlieben je Person.
Jede Buchung beginnt bei null.

```bash
echo nicht relevant
```

## Ziel
- Je Person ein Profil
- Die KI pflegt es aus Gesprächen
- [ ] Bei Buchungen vorgeschlagen

## Akzeptanzkriterien
- AC-1: irgendwas Messbares
"""

GH_STUB = r"""#!/bin/bash
printf '%s\n' "$*" >> "$GH_LOG"
if [ -n "$GH_TITLE" ]; then printf '%s\n' "$GH_TITLE"; fi
exit "${GH_EXIT:-0}"
"""


# --- Helpers ---------------------------------------------------------------

def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _bridge():
    sys.path.insert(0, str(HOOKS_DIR))
    import herdr_bridge  # noqa: PLC0415
    return herdr_bridge


def _ship():
    sys.path.insert(0, str(SCRIPTS_DIR))
    import ship  # noqa: PLC0415
    return ship


def _data(name: str = WF, phase: str = "phase8_complete", wtype: str = "feature",
          **fields) -> dict:
    data = {"name": name, "workflow_type": wtype, "current_phase": phase,
            "phase_transitions": [], "phase_log": []}
    data.update(fields)
    return data


def _last(text: str) -> str:
    return text.splitlines()[-1]


def _steps(text: str) -> list:
    return [ln for ln in text.splitlines() if ln[:1] in STEP_MARKS]


def _assert_kind(line: str, kind: str) -> None:
    assert line.startswith(KIND_PREFIX[kind]), (kind, line)
    if kind == "done":
        assert line.endswith(DONE_TAIL), line
    elif kind == "waiting":
        assert line.endswith(WAIT_TAIL), line
    else:
        assert " — " in line, line


def _kv(stdout: str, key: str) -> "str | None":
    for line in stdout.splitlines():
        if line.startswith(key + "="):
            return line[len(key) + 1:]
    return None


def _project(root: Path) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_log").mkdir(parents=True)
    (proj / ".claude" / "workflows" / "_archive").mkdir(parents=True)
    (proj / "_home").mkdir()
    return proj


def _case(tmp_path: Path, label: str, *, gh: bool = True, **extra):
    root = tmp_path / label
    root.mkdir()
    proj = _project(root)
    log = root / "gh.log"
    bindir = root / "bin"
    bindir.mkdir()
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "GH_", "CLAUDE_CODE_SESSION_ID",
                                "CLAUDE_PID"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["HOME"] = str(proj / "_home")
    env["GH_LOG"] = str(log)
    if gh:
        stub = bindir / "gh"
        stub.write_text(GH_STUB)
        stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        env["PATH"] = f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}"
    else:
        (bindir / "python3").symlink_to(sys.executable)
        env["PATH"] = str(bindir)
    env.update(extra)
    return proj, log, env


def _write_active(proj: Path, data: dict) -> None:
    (proj / ".claude" / "workflows" / f"{data['name']}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(data["name"])


def _write_archived(proj: Path, data: dict) -> Path:
    path = proj / ".claude" / "workflows" / "_archive" / f"{data['name']}.json"
    path.write_text(json.dumps(data))
    return path


def _workflow(args, env, cwd, timeout: float = 30):
    return subprocess.run([sys.executable, str(WORKFLOW_PY), *args], capture_output=True,
                          text=True, env=env, cwd=str(cwd), timeout=timeout)


def _owner(key: str = "", pid: str = "", boot: str = "") -> dict:
    return {"key": key, "pid": pid, "boot": boot}


def _git_branch(proj: Path, branch: "str | None") -> None:
    """Echtes Git im Projekt auf `branch`; `None` = losgeloester Stand (#1133)."""
    (proj / ".git").rmdir()
    link = proj.parent / "bin" / "git"  # PATH der Faelle ohne gh kennt nur python3
    if not link.exists():
        link.symlink_to(shutil.which("git"))
    git = ["git","-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    env = {**os.environ, "HOME": str(proj / "_home")}
    for args in (["init", "-q", "-b", branch or "main"],
                 ["commit", "-q", "--allow-empty", "-m", "x"]):
        subprocess.run([*git, *args], cwd=proj, env=env, check=True, capture_output=True)
    if branch is None:
        subprocess.run([*git, "checkout", "-q", "--detach"], cwd=proj, env=env, check=True,
                       capture_output=True)


def _gh_calls(log: Path) -> list:
    return [ln for ln in log.read_text().splitlines() if ln] if log.exists() else []


# =============================================================================
# Teil 1: Issue-Kurzfassung im Plan-Kopf
# =============================================================================


# =============================================================================
# Teil 2: Auslieferung als eigener Schritt
# =============================================================================


def test_waiting_on_and_queue_interplay():
    wf = _wf()
    # waiting_on gewinnt gegen offen/laufend, nicht gegen fehlgeschlagen
    es = wf.end_state(_data(ship_status="open", waiting_on="CI"))
    assert es["kind"] == "waiting" and es["line"] == f"⏳ Läuft noch: CI{WAIT_TAIL}"
    es = wf.end_state(_data(ship_status="failed", waiting_on="CI"))
    assert es["kind"] == "you" and "Auslieferung fehlgeschlagen" in es["line"]
    # Naechstes Issue aus dem Auftrag erst nach der Auslieferung
    es = wf.end_state(_data(ship_status="running"), queue_next=77, autark=True)
    assert es["kind"] == "waiting" and "Auslieferung" in es["line"], es
    es = wf.end_state(_data(ship_status="done"), queue_next=77, autark=True)
    assert "#77" in es["line"], es
    # queue_end_args liefert auto_mode (Default False)
    args = wf.queue_end_args(_data())
    assert args.get("auto_mode") is False, args


def test_ship_py_reports_status(tmp_path, monkeypatch):
    ship = _ship()
    assert ship._workflow_py() == str(WORKFLOW_PY)
    proj, log, env = _case(tmp_path, "shippy", gh=False)
    cur = _write_archived(proj, _data(ship_status="open", ship_owner=_owner("session-s-ship")))
    for var in ("HERDR_WORKSPACE_ID", "CLAUDE_PID"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "s-ship")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.chdir(proj)
    ship.ship_status("running", "PR 9: CI läuft")
    assert json.loads(cur.read_text())["ship_status"] == "running"
    assert json.loads(cur.read_text())["ship_note"] == "PR 9: CI läuft"
    ship.ship_status("done", "PR 9 gemergt")
    assert json.loads(cur.read_text())["ship_status"] == "done"
    # Quelltext: jeder Ausgang von main() meldet einen Stand
    src = (SCRIPTS_DIR / "ship.py").read_text(encoding="utf-8")
    for needle in ('ship_status("running"', 'ship_status("failed"', 'ship_status("done"'):
        assert needle in src, needle


# --- #1133: ship-status ohne Angabe beschreibt nur eigene Ablaeufe ----------

def test_1133_ac1_foreign_archived_untouched(tmp_path):
    proj, _log, env = _case(tmp_path, "ac1", gh=False, CLAUDE_CODE_SESSION_ID="s-me")
    for owner in (_owner("session-other", "999"), None):
        fields = {"ship_owner": owner} if owner else {}
        foreign = _write_archived(proj, _data(ship_status="running", **fields))
        before = foreign.read_bytes()
        res = _workflow(["ship-status", "done"], env, proj)
        assert res.returncode == 1, res.stdout
        assert "Issue-Nummer" in res.stderr and "Name" in res.stderr
        assert foreign.read_bytes() == before
    # leere Werte zaehlen nie als Treffer, auch ohne eigene Kennung
    proj2, _log2, env2 = _case(tmp_path, "ac1-leer", gh=False)
    empty = _write_archived(proj2, _data(ship_status="open", ship_owner=_owner()))
    before = empty.read_bytes()
    res = _workflow(["ship-status", "done"], env2, proj2)
    assert res.returncode == 1 and empty.read_bytes() == before


def test_1133_ac2_own_beats_younger_foreign(tmp_path):
    proj, _log, env = _case(tmp_path, "ac2", gh=False, CLAUDE_CODE_SESSION_ID="s-me")
    own = _write_archived(proj, _data(name="feat-1-eigen", ship_status="open",
                                      ship_owner=_owner("session-s-me")))
    os.utime(own, (1, 1))
    foreign = _write_archived(proj, _data(name="feat-2-fremd", ship_status="running",
                                          ship_owner=_owner("session-other")))
    before = foreign.read_bytes()
    for value in ("failed", "running", "done"):
        res = _workflow(["ship-status", value], env, proj)
        assert res.returncode == 0, res.stderr
        assert res.stdout.splitlines()[0] == f"SHIP_STATUS={value} (feat-1-eigen)"
        assert json.loads(own.read_text())["ship_status"] == value
    assert foreign.read_bytes() == before
    # gleiche Prozessnummer (samt Boot-Kennung) zaehlt ebenfalls als eigen
    proj2, _log2, env2 = _case(tmp_path, "ac2-pid", gh=False, CLAUDE_PID="4242")
    mine = _write_archived(proj2, _data(ship_status="running",
                                        ship_owner=_owner("session-alt", "4242")))
    res = _workflow(["ship-status", "done"], env2, proj2)
    assert res.returncode == 0, res.stderr
    assert json.loads(mine.read_text())["ship_status"] == "done"


def test_1133_ac3_branch_match_hands_over(tmp_path):
    # Name passt zum Zweig, Ablauf aus anderer Sitzung
    proj, _log, env = _case(tmp_path, "ac3-name", gh=False, CLAUDE_CODE_SESSION_ID="s-me")
    _git_branch(proj, f"worktree-{WF}")
    path = _write_archived(proj, _data(ship_status="running",
                                       ship_owner=_owner("session-other")))
    res = _workflow(["ship-status", "done"], env, proj)
    assert res.returncode == 0, res.stderr
    assert json.loads(path.read_text())["ship_status"] == "done"
    # Issue-Nummer im Zustand passt zum Zweig, ohne Vermerk
    proj, _log, env = _case(tmp_path, "ac3-issue", gh=False)
    _git_branch(proj, "fix-4133-anders")
    path = _write_archived(proj, _data(name="feat-plan-x", issue_number=4133,
                                       ship_status="open"))
    res = _workflow(["ship-status", "running"], env, proj)
    assert res.returncode == 0, res.stderr
    assert res.stdout.splitlines()[0] == "SHIP_STATUS=running (feat-plan-x)"


def test_1133_ac3_no_branch_match_on_main_detached_or_no_git(tmp_path):
    for label, branch in (("main", "main"), ("master", "master"), ("detached", None),
                          ("nogit", "-")):
        proj, _log, env = _case(tmp_path, f"ac3-{label}", gh=False)
        if branch != "-":
            _git_branch(proj, branch)
        path = _write_archived(proj, _data(name=label, issue_number=4130,
                                           ship_status="running"))
        before = path.read_bytes()
        res = _workflow(["ship-status", "done"], env, proj)
        assert res.returncode == 1, (label, res.stdout)
        assert path.read_bytes() == before, label


def test_1133_branch_beats_owner(tmp_path):
    proj, _log, env = _case(tmp_path, "vorrang", gh=False, CLAUDE_CODE_SESSION_ID="s-me")
    _git_branch(proj, f"worktree-{WF}")
    branch_wf = _write_archived(proj, _data(ship_status="running"))
    os.utime(branch_wf, (1, 1))
    owned = _write_archived(proj, _data(name="feat-9-eigen", ship_status="running",
                                        ship_owner=_owner("session-s-me")))
    before = owned.read_bytes()
    res = _workflow(["ship-status", "done"], env, proj)
    assert res.returncode == 0, res.stderr
    assert res.stdout.splitlines()[0] == f"SHIP_STATUS=done ({WF})"
    assert owned.read_bytes() == before


def test_herdr_sidebar_shows_pending_ship():
    hb = _bridge()
    wf = _wf()
    # Phase 8 ohne Marker leert die Leiste weiterhin (#466/#550)
    assert hb.build_report(_data()) is None
    for status, state in (("open", "du"), ("running", "läuft"), ("failed", "du")):
        rep = hb.build_report(_data(ship_status=status))
        assert rep is not None, status
        assert rep["tokens"]["step"] == "SHIP", rep
        assert rep["tokens"]["state"] == state, (status, rep)
        assert rep["tokens"]["state"] == {"done": "erledigt", "waiting": "läuft", "you": "du"}[
            wf.end_state(_data(ship_status=status), **wf.queue_end_args(_data()))["kind"]]
    assert hb.build_report(_data(ship_status="done")) is None
