"""Abgleich Workflow-State gegen Wirklichkeit: `workflow.py reconcile` (Issue #514, Teil 4).

Spec: docs/specs/feat-514-reconcile-phase-skip.md (AC-10 bis AC-13).

Vertraege, die diese Tests festlegen:
- `reconcile` gibt `KEY=VALUE`-Zeilen aus: je eine fuer „Spec im Hauptzweig“,
  „PR gemergt“ und „Tests gruen“ (Wert `ja`, `nein` oder `unbekannt`) sowie
  einen Vorschlag mit Phase und Befehl. Die Schluessel werden tolerant gesucht
  (Teilstring, Grossschreibung), empfohlen: SPEC_IN_MAIN, PR_MERGED,
  TESTS_GREEN, SUGGEST_PHASE, SUGGEST_STEP.
- Ohne `--apply` bleibt der State unveraendert; mit `--apply` kommen genau
  `step_override` ({step, phase}) und `reconcile_result` hinzu, `current_phase`
  bleibt.
- Fail-open: fehlendes git/gh, Timeout oder keine Issue-Nummer -> `unbekannt`,
  Exit 0, keine Ausnahme.
- `status_note` meldet den Vorsprung des Hauptzweigs nur aus dem gespeicherten
  `reconcile_result`, ohne git/gh pro Prompt.

git und gh sind Fake-Skripte in tmp_path/_bin (PATH enthaelt nur dieses
Verzeichnis); nichts geht ins Netz. Jeder Aufruf wird in _bin/calls.log
protokolliert.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WORKFLOW_PY = HOOKS_DIR / "workflow.py"

WF_NAME = "feat-514-reconcile-wf"
SPEC_REL = "docs/specs/feat-514-reconcile.md"
HINT = "Hauptzweig läuft der Phase voraus"
VALUES = {"ja", "nein", "unbekannt"}

GIT_STUB = """#!{py}
import os, sys, time
from pathlib import Path
log = Path(__file__).with_name("calls.log")
with log.open("a") as fh:
    fh.write("git " + " ".join(sys.argv[1:]) + "\\n")
if os.environ.get("STUB_GIT_SLEEP"):
    time.sleep(float(os.environ["STUB_GIT_SLEEP"]))
if "cat-file" in sys.argv:
    sys.exit(int(os.environ.get("STUB_GIT_CATFILE_EXIT", "0")))
sys.exit(0)
"""

GH_STUB = """#!{py}
import json, os, sys, time
from pathlib import Path
log = Path(__file__).with_name("calls.log")
with log.open("a") as fh:
    fh.write("gh " + " ".join(sys.argv[1:]) + "\\n")
if os.environ.get("STUB_GH_SLEEP"):
    time.sleep(float(os.environ["STUB_GH_SLEEP"]))
merged = os.environ.get("STUB_GH_MERGED", "1") == "1"
if "--json" in sys.argv:
    print(json.dumps([{{"number": 801, "title": "feat(#514): x", "state": "MERGED",
                       "mergedAt": "2026-12-01T10:00:00Z", "url": "https://x/pull/801",
                       "headRefName": "feat-514"}}] if merged else []))
elif merged:
    print("801\\tfeat(#514): x\\tfeat-514\\tMERGED\\t2026-12-01T10:00:00Z")
sys.exit(0)
"""


# --- Helpers ---------------------------------------------------------------

def _workflow_mod():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


def _project(root: Path, *, phase: str = "phase5_tdd_red", name: str = WF_NAME,
             git: bool = True, gh: bool = True, **fields) -> Path:
    proj = root / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / "_home").mkdir()
    (proj / SPEC_REL).parent.mkdir(parents=True, exist_ok=True)
    (proj / SPEC_REL).write_text("# Spec\n")
    wf_dir = proj / ".claude" / "workflows"
    (wf_dir / "_log").mkdir(parents=True)
    (wf_dir / "_archive").mkdir()
    data = {
        "name": name,
        "workflow_type": "feature",
        "current_phase": phase,
        "context_file": "docs/context.md",
        "spec_file": SPEC_REL,
        "spec_approved": True,
        "test_artifacts": [],
        "red_test_done": False,
        "phase_transitions": [],
        "phase_log": [],
    }
    data.update(fields)
    (wf_dir / f"{name}.json").write_text(json.dumps(data))
    (proj / ".claude" / "active_workflow").write_text(name)
    bindir = proj / "_bin"
    bindir.mkdir()
    (bindir / "python3").symlink_to(sys.executable)
    for tool, body, wanted in (("git", GIT_STUB, git), ("gh", GH_STUB, gh)):
        if wanted:
            stub = bindir / tool
            stub.write_text(body.format(py=sys.executable))
            stub.chmod(0o755)
    return proj


def _env(proj: Path, name: str = WF_NAME, **stub_env) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR_", "OPENSPEC_", "STUB_", "GH_", "GITHUB_"))}
    env["CLAUDE_PROJECT_DIR"] = str(proj)
    env["OPENSPEC_ACTIVE_WORKFLOW"] = name
    env["HOME"] = str(proj / "_home")
    env["PATH"] = str(proj / "_bin")
    env.update({k: str(v) for k, v in stub_env.items()})
    return env


def _reconcile(proj: Path, *args: str, name: str = WF_NAME, timeout: int = 60,
               **stub_env) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(WORKFLOW_PY), "reconcile", *args],
                          capture_output=True, text=True, env=_env(proj, name, **stub_env),
                          cwd=str(proj), timeout=timeout)


def _state_file(proj: Path, name: str = WF_NAME) -> Path:
    return proj / ".claude" / "workflows" / f"{name}.json"


def _state(proj: Path, name: str = WF_NAME) -> dict:
    return json.loads(_state_file(proj, name).read_text())


def _kv(stdout: str) -> dict:
    out = {}
    for line in stdout.splitlines():
        line = line.strip()
        if "=" in line and line.split("=", 1)[0].replace("_", "").isalnum():
            key, value = line.split("=", 1)
            if key.upper() == key:
                out[key] = value.strip()
    return out


def _find(kv: dict, *needles: str, exclude: tuple = ()) -> "tuple[str, str]":
    for key, value in kv.items():
        if any(n in key for n in needles) and not any(x in key for x in exclude):
            return key, value
    raise AssertionError(f"kein Schluessel mit {needles} in {sorted(kv)}")


def _spec_value(kv):
    return _find(kv, "SPEC", exclude=("SUGGEST", "VORSCHLAG"))[1]


def _pr_value(kv):
    return _find(kv, "PR_", "MERGED", "MERGE", exclude=("SUGGEST", "VORSCHLAG"))[1]


def _tests_value(kv):
    return _find(kv, "TEST", "GREEN", "GRUEN", exclude=("SUGGEST", "VORSCHLAG"))[1]


def _calls(proj: Path) -> list:
    log = proj / "_bin" / "calls.log"
    return log.read_text().splitlines() if log.exists() else []


# --- AC-10 ------------------------------------------------------------------

def test_reconcile_prints_key_value_and_suggestion(tmp_path):
    proj = _project(tmp_path, issue_number="514")
    before = _state_file(proj).read_text()
    res = _reconcile(proj)
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    kv = _kv(res.stdout)
    assert _spec_value(kv) == "ja", kv
    assert _pr_value(kv) == "ja", kv
    assert _tests_value(kv) in VALUES, kv
    _, sug_phase = _find(kv, "SUGGEST_PHASE", "VORSCHLAG_PHASE", "SUGGESTED_PHASE")
    _, sug_step = _find(kv, "SUGGEST_STEP", "SUGGEST_COMMAND", "SUGGEST_CMD",
                        "VORSCHLAG_BEFEHL", "SUGGESTED_STEP")
    assert sug_phase, kv
    assert sug_step, kv
    assert _state_file(proj).read_text() == before, "reconcile ohne --apply aendert den State"
    calls = _calls(proj)
    assert any(c.startswith("git ") and "cat-file" in c and SPEC_REL in c for c in calls), calls
    assert any(c.startswith("gh ") and "514" in c and "merged" in c for c in calls), calls

    # nein-Fall: Spec nicht im Hauptzweig, kein gemergter PR
    proj2 = _project(tmp_path / "nein", issue_number="514")
    res2 = _reconcile(proj2, STUB_GIT_CATFILE_EXIT=1, STUB_GH_MERGED=0)
    assert res2.returncode == 0, res2.stderr
    kv2 = _kv(res2.stdout)
    assert _spec_value(kv2) == "nein", kv2
    assert _pr_value(kv2) == "nein", kv2


# --- AC-11 ------------------------------------------------------------------

def test_reconcile_is_fail_open(tmp_path):
    # git und gh fehlen
    proj = _project(tmp_path / "nobin", issue_number="514", git=False, gh=False)
    res = _reconcile(proj)
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    assert "Traceback" not in res.stderr
    kv = _kv(res.stdout)
    assert _spec_value(kv) == "unbekannt", kv
    assert _pr_value(kv) == "unbekannt", kv

    # keine Issue-Nummer: gh wird nicht gefragt, PR unbekannt
    proj = _project(tmp_path / "noissue", name="reconcile-ohne-nummer")
    res = _reconcile(proj, name="reconcile-ohne-nummer")
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    kv = _kv(res.stdout)
    assert _pr_value(kv) == "unbekannt", kv
    assert not any(c.startswith("gh ") for c in _calls(proj)), _calls(proj)

    # gh haengt: Timeout (10 s) -> unbekannt, kein Abbruch
    proj = _project(tmp_path / "timeout", issue_number="514")
    start = time.monotonic()
    res = _reconcile(proj, STUB_GH_SLEEP=40, timeout=35)
    elapsed = time.monotonic() - start
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    assert "Traceback" not in res.stderr
    kv = _kv(res.stdout)
    assert _pr_value(kv) == "unbekannt", kv
    assert _spec_value(kv) == "ja", kv
    assert elapsed < 30, f"Timeout greift nicht ({elapsed:.1f}s)"


# --- AC-12 ------------------------------------------------------------------

def test_reconcile_apply_sets_only_override_and_result(tmp_path):
    proj = _project(tmp_path, issue_number="514")
    before = _state(proj)
    res = _reconcile(proj, "--apply")
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    after = _state(proj)
    override = after.get("step_override")
    assert isinstance(override, dict), after
    assert set(override) == {"step", "phase"}, override
    assert override["phase"] == "phase5_tdd_red"
    assert isinstance(override["step"], str) and override["step"]
    assert "reconcile_result" in after and after["reconcile_result"], after
    assert after["current_phase"] == before["current_phase"] == "phase5_tdd_red"
    ignore = {"step_override", "reconcile_result", "last_updated"}
    changed = {k for k in set(before) | set(after)
               if k not in ignore and before.get(k) != after.get(k)}
    assert not changed, f"unerwartet geaenderte Felder: {changed}"


# --- AC-13 ------------------------------------------------------------------

def test_status_note_hint_from_stored_result_only(tmp_path, monkeypatch):
    proj = _project(tmp_path, issue_number="514")
    res = _reconcile(proj, "--apply")
    assert res.returncode == 0, f"stdout={res.stdout!r} stderr={res.stderr!r}"
    with_result = _state(proj)
    assert "reconcile_result" in with_result

    wf = _workflow_mod()
    monkeypatch.setattr(wf, "read_auftrag", lambda *a, **k: None)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.chdir(proj)

    spawned = []

    def _no_process(cmd, *a, **k):
        spawned.append(cmd)
        raise AssertionError(f"status_note startet einen Prozess: {cmd!r}")

    monkeypatch.setattr(subprocess, "run", _no_process)
    monkeypatch.setattr(subprocess, "Popen", _no_process)
    monkeypatch.setattr(subprocess, "check_output", _no_process)
    monkeypatch.setattr(subprocess, "call", _no_process)

    note = wf.status_note(with_result)
    assert note and HINT in note, note
    assert "workflow.py reconcile" in note

    without = {k: v for k, v in with_result.items()
               if k not in ("reconcile_result", "step_override")}
    note2 = wf.status_note(without)
    assert note2 and HINT not in note2, note2
    assert spawned == []
