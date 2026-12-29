"""Naechster Vorschlag nach dem Abschluss (Issue #589, Teil A).

Stand nach dem Rueckbau (#1712): `workflow.end_state` und `queue_end_args` gibt es nicht
mehr; die unten beschriebenen Vertraege gelten nur noch fuer die Teile, die der heutige
Code hat.

Spec: docs/specs/feat-589-naechster-vorschlag.md (AC-1 bis AC-17).

Vertraege, die diese Tests festlegen (Spec laesst sie offen, der Test entscheidet):

- Modul `core/hooks/next_suggestion.py`:
  - `choose(raw, done_number, claimed, spur=None, now=None)` -> `None` oder
    `{"n": int, "source": "epic"|"milestone"|"related"|"priority", "reason": str,
    "title": str}`; `title` ist der Kurztitel (<= 60 Zeichen), `reason` der Text in
    Klammern der Zeile: `"<Quelle in Alltagssprache>: <title>"` (SOURCE_TEXT unten).
  - `claimed`: Iterable aus int oder str; ein str ist der rohe `issue`-Wert des
    Session-Registers, also auch eine Komma-Liste ("711,712").
  - Form von `raw` (REST-Antworten von `gh api`, unveraendert gespeichert):
        {"done":       <issues/<N>>              Issue-Objekt der erledigten oder None,
         "parent":     <issues/<N>/parent>       Issue-Objekt oder None (HTTP 404),
         "sub_issues": <issues/<P>/sub_issues>   Liste ([] ohne Eltern),
         "issues":     <issues?state=open&per_page=100>  Liste (enthaelt PRs),
         "milestones": <milestones?state=open>   Liste,
         "pulls":      <pulls?state=open>        Liste (optional, [] bei Fehler)}
    Issue-Objekt: `number`, `title`, `state`, `labels` [{"name"}], `milestone`
    ({"number", "title", "due_on"} oder None), `body`, optional `pull_request`,
    optional `sub_issues_summary` {"total", "completed"} (offen = total - completed).
    Zusaetzlich zur Aufrufliste der Spec holt `fetch` also `issues/<N>` (REST): nur
    dort steht der Meilenstein der erledigten Aufgabe.
  - `fetch(root, done_number, timeout_s=...)` -> raw oder None (nie Ausnahme);
    `issues/<N>/parent` mit HTTP 404 bedeutet "kein Eltern-Issue", nicht Fehler.
  - `write_cache(root, done_number, raw, now=None)`,
    `read_cache(root, done_number, ttl_s=300, now=None)` -> raw oder None;
    Datei `<root>/.claude/next_suggestion.json`, atomar ersetzt.
  - `settings(config=None)` -> `{"enabled": bool, "timeout_s": Zahl, "cache_ttl_s": 300}`.
- `workflow.end_state(..., suggest=<choose-Ergebnis>|None)`; `queue_end_args(data)`
  liefert den Vorschlag aus dem Cache (Schluesselname frei, er muss nur in
  `end_state(**queue_end_args(data))` passen).
- Eigene Sitzung = `CLAUDE_CODE_SESSION_ID`; deren Claim schliesst nichts aus.

Kein Netz: `gh` ist ein Stub-Skript im PATH (`tmp_path`), das jeden Aufruf
protokolliert und je REST-Pfad feste JSON-Antworten liefert. Das Modul wird erst im
Testkoerper importiert, CLI und Hooks laufen als Subprozess: fehlende Funktionen
erscheinen als Test-FAIL, nicht als Collection-Error.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_auftrag_551 import (  # noqa: E402
    WAIT_548, YOU_548, _active_project, _auftrag_path, _cli, _data, _env, _kv,
    _read_auftrag, _write_auftrag,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
COMMANDS_DIR = REPO_ROOT / "core" / "commands"
SKILLS_DIR = REPO_ROOT / "skills"

DONE = 547  # _data() aus test_auftrag_551 heisst feat-547-x
TODAY = f"✅ Erledigt: #{DONE} ist fertig."
SOURCE_TEXT = {"epic": "gleiche Sammelaufgabe", "milestone": "gleicher Meilenstein",
               "related": "knüpft an eine Aufgabe an", "priority": "wichtigste offene Aufgabe"}
EXPECT = {"epic": 610, "milestone": 620, "related": 630, "priority": 640}
SUGGEST_KEYS = ("SUGGEST_ISSUE", "SUGGEST_SOURCE", "SUGGEST_REASON")

MS3 = {"number": 3, "title": "Q4 2026", "due_on": "2026-12-18T07:00:00Z", "state": "open"}
MS_EARLY = {"number": 4, "title": "Frueh", "due_on": "2026-12-01T07:00:00Z", "state": "open"}
MS_LATE = {"number": 5, "title": "Spaet", "due_on": "2027-01-01T07:00:00Z", "state": "open"}
MS_NODUE = {"number": 6, "title": "Offen", "due_on": None, "state": "open"}

GH_STUB = """#!{py}
import json, os, re, sys, time
args = sys.argv[1:]
with open(os.environ["GH_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
if os.environ.get("GH_SLEEP"):
    time.sleep(float(os.environ["GH_SLEEP"]))
if os.environ.get("GH_EXIT", "0") != "0":
    sys.stderr.write("gh: Server Error (HTTP 500)\\n")
    sys.exit(int(os.environ["GH_EXIT"]))
if not args or args[0] != "api":
    sys.stderr.write("stub: nur gh api\\n")
    sys.exit(4)
path = next((a for a in args[1:] if re.match(r"^/?(repos/|issues|milestones|pulls)", a)), "")
p = path.lstrip("/")
if p.startswith("repos/"):
    p = p.split("/", 3)[3] if p.count("/") >= 3 else ""
key = p.split("?")[0]
if os.environ.get("GH_BROKEN"):
    print("{{kaputt")
    sys.exit(0)
fixtures = json.loads(open(os.environ["GH_FIXTURES"]).read())
if key in fixtures:
    print(json.dumps(fixtures[key]))
    sys.exit(0)
sys.stderr.write("gh: Not Found (HTTP 404)\\n")
sys.exit(1)
"""


# --- Helfer ------------------------------------------------------------------

def _ns():
    sys.path.insert(0, str(HOOKS_DIR))
    import next_suggestion  # noqa: PLC0415
    return next_suggestion


def _wf():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _iss(n, title=None, labels=(), ms=None, body="", state="open", **extra) -> dict:
    data = {"number": n, "title": title or f"Aufgabe {n}", "state": state,
            "labels": [{"name": name} for name in labels], "milestone": ms, "body": body}
    data.update(extra)
    return data


def _world(kind: str) -> dict:
    """REST-Antworten je Pfad (ohne `repos/{owner}/{repo}/`) fuer den gh-Stub."""
    done = _iss(DONE, "Erledigte Aufgabe", state="closed",
                ms=MS3 if kind == "milestone" else None)
    fx = {f"issues/{DONE}": done, "milestones": [MS3], "pulls": []}
    issues = []
    if kind == "epic":
        fx[f"issues/{DONE}/parent"] = _iss(500, "Sammelaufgabe", labels=["epic"])
        fx["issues/500/sub_issues"] = [done, _iss(610, "Plan zeigt Vorschlag"),
                                       _iss(611, "Schon erledigt", state="closed")]
        issues.append(_iss(610, "Plan zeigt Vorschlag"))
    if kind in ("epic", "milestone", "related"):
        issues.append(_iss(620, "Meilenstein Aufgabe", ms=MS3))
        issues.append(_iss(630, "Anschlussarbeit", body=f"Folge zu #{DONE}, Rest"))
    if kind != "none":
        issues.append(_iss(640, "Wichtige Aufgabe", labels=["priority:high"]))
    fx["issues"] = issues
    return fx


def _raw(fx: dict) -> dict:
    parent = fx.get(f"issues/{DONE}/parent")
    subs = fx.get(f"issues/{parent['number']}/sub_issues", []) if parent else []
    return {"done": fx.get(f"issues/{DONE}"), "parent": parent, "sub_issues": subs,
            "issues": fx.get("issues", []), "milestones": fx.get("milestones", []),
            "pulls": fx.get("pulls", [])}


def _base_raw(issues, **kw) -> dict:
    raw = {"done": _iss(DONE, state="closed"), "parent": None, "sub_issues": [],
           "issues": issues, "milestones": [MS3, MS_EARLY, MS_LATE, MS_NODUE], "pulls": []}
    raw.update(kw)
    return raw


def _stub(root: Path, fixtures: "dict | None" = None, gh: bool = True):
    """bin/gh (Stub) + Log + Fixtures; liefert (bindir, log, fixture-Datei)."""
    root.mkdir(parents=True, exist_ok=True)
    bindir = root / "bin"
    bindir.mkdir(exist_ok=True)
    log = root / "gh.log"
    fx = root / "gh_fixtures.json"
    fx.write_text(json.dumps(fixtures or {}))
    if gh:
        stub = bindir / "gh"
        stub.write_text(GH_STUB.format(py=sys.executable))
        stub.chmod(0o755)
    elif not (bindir / "python3").exists():
        (bindir / "python3").symlink_to(sys.executable)
    return bindir, log, fx


def _calls(log: Path) -> list:
    return [json.loads(ln) for ln in log.read_text().splitlines() if ln] if log.exists() else []


def _genv(proj: Path, bindir: Path, log: Path, fx: Path, gh: bool = True, **extra) -> dict:
    env = _env(proj, **extra)
    for key in ("GH_EXIT", "GH_SLEEP", "GH_BROKEN"):
        if key not in extra:
            env.pop(key, None)
    env["GH_LOG"] = str(log)
    env["GH_FIXTURES"] = str(fx)
    env["PATH"] = f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}" if gh else str(bindir)
    return env


def _case(tmp_path: Path, label: str, kind: str = "epic", gh: bool = True,
          config: "str | None" = None, data: "dict | None" = None):
    """Aktiver Workflow feat-547-x in Phase 8 + gh-Stub mit Welt `kind`."""
    proj = _active_project(tmp_path / label / "proj", data or _data(), config=config)
    bindir, log, fx = _stub(tmp_path / label, _world(kind), gh=gh)
    return proj, log, _genv(proj, bindir, log, fx, gh=gh)


def _suggest_line(n: int, reason: str) -> str:
    return (f"✅ Erledigt: #{DONE} ist fertig. Als Nächstes startet die Sitzung "
            f"#{n} selbst ({reason}).")


def _session_lock(proj: Path, sid: str, issue: str) -> None:
    locks = proj / ".claude" / "session-locks"
    locks.mkdir(parents=True, exist_ok=True)
    try:
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        boot = None
    now = time.time()
    (locks / f"{sid}.json").write_text(json.dumps({
        "session_id": sid, "cwd": str(proj), "pid": os.getpid(), "started_at": now - 60,
        "last_seen": now, "boot_id": boot, "agent_name": sid, "branch": "x",
        "workflow": f"feat-{issue.split(',')[0]}-y", "issue": issue,
        "phase": "phase6_implement", "issue_source": "claim"}))


def _plan_tail(proj: Path, env: dict) -> str:
    res = _cli(proj, "plan", env=env)
    assert res.returncode == 0, (res.stdout, res.stderr)
    return res.stdout.rstrip("\n").splitlines()[-1]


# --- AC-1, AC-6 ----------------------------------------------------------------


# --- AC-2 ------------------------------------------------------------------------


# --- AC-3, AC-4 -------------------------------------------------------------------


# --- AC-5 --------------------------------------------------------------------------


# --- AC-7, AC-8 ----------------------------------------------------------------------


# --- AC-9 -------------------------------------------------------------------------------


# --- AC-10 -----------------------------------------------------------------------------


# --- AC-11 ------------------------------------------------------------------------------


# --- AC-12------------------------------------------------------------------------------


# --- AC-13 -------------------------------------------------------------------------------


# --- AC-14 -------------------------------------------------------------------------------


# --- AC-15 --------------------------------------------------------------------------------


# --- AC-17 ---------------------------------------------------------------------------------

def _section(text: str, heading: str) -> str:
    # Von tests/test_spur_591.py importiert (#825: hier selbst nicht mehr genutzt).
    start = text.find(heading)
    if start < 0:
        return ""
    rest = text[start + len(heading):]
    ends = [i for i in (rest.find("\n## "), rest.find("\n### ")) if i >= 0]
    return rest[:min(ends)] if ends else rest


class TestDokumentation:
    def test_befehlstext_skill_sync_und_changelog(self):
        res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                              "--check"], capture_output=True, text=True,
                             cwd=str(REPO_ROOT), timeout=60)
        assert res.returncode == 0, (res.stdout, res.stderr)

        assert_changelog_mentions(589)  # #817: ohne Anker und ### Added
