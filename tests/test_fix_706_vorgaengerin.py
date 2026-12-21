"""Vorgängerin schließen: Pflichtschritt und beharrliches Aufräumen (Issue #706).

Spec: docs/specs/fast/fix-706-vorgaengerin-schliessen.md (AC-1 bis AC-9).

`herdr` ist ein Fake-Binary mit Zustand: `pane get <prev>` liefert je Aufruf den nächsten
Eintrag aus `FAKE_SEQ`, nach einem erfolgreichen `workspace close` ist die Pane weg (Exit 1
und `pane_not_found` auf stderr, wie herdr 0.9.5).
"""

import json
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import PANE, _calls, _env, _handoff, _of, _parse, _project  # noqa: E402
from test_handoff_ort_585 import (  # noqa: E402
    HOOKS_DIR, _calls as _ort_calls, _remote, _run as _ort_run, _setup as _ort_setup)
from test_handoff_tab_694 import WAIT, YOU  # noqa: E402

PREV = "w70:p1"
PREV_WS = "w70"
OWN_WS = "w71"

FAKE = r"""#!{py}
import json, os, sys
from pathlib import Path
args = sys.argv[1:]
log = Path(os.environ["FAKE_HERDR_LOG"])
with log.open("a") as f:
    f.write(json.dumps(args) + "\n")
store = log.parent
PREV, WS = os.environ["FAKE_PREV"], os.environ["FAKE_PREV_WS"]
closed = store / "closed"
if args[:1] == ["--machine"]:
    print(json.dumps({{"result": {{"pane": {{"pane_id": args[-1]}}}}}}))
    sys.exit(0)
kind = args[:2]

def step(name, default):
    items = json.loads(os.environ.get(name) or "null") or [default]
    path = store / name
    n = int(path.read_text()) if path.exists() else 0
    path.write_text(str(n + 1))
    return items[min(n, len(items) - 1)]

def gone(code, what):
    sys.stderr.write(json.dumps({{"error": {{"code": code, "message": what + " not found"}}}}))
    sys.exit(1)

if kind == ["agent", "wait"]:
    if closed.exists():
        gone("agent_not_found", args[2])
    sys.exit(int(step("FAKE_WAITS", 0)))
if kind == ["pane", "get"]:
    if args[2] != PREV:
        if os.environ.get("FAKE_ME_GONE"):
            gone("pane_not_found", args[2])
        print(json.dumps({{"result": {{"pane": {{"pane_id": args[2], "agent": "claude",
              "agent_status": "working"}}}}}}))
        sys.exit(0)
    if closed.exists():
        gone("pane_not_found", PREV)
    item = step("FAKE_SEQ", "idle")
    if item == "gone":
        gone("pane_not_found", PREV)
    if item == "garbage":
        print("kein json")
        sys.exit(1)
    pane = {{"pane_id": PREV, "tab_id": WS + ":t1", "workspace_id": WS,
            "agent": None if item == "shell" else "claude",
            "agent_status": "unknown" if item == "shell" else item}}
    print(json.dumps({{"result": {{"pane": pane}}}}))
    sys.exit(0)
if kind == ["pane", "read"]:
    sys.stdout.write(step("FAKE_SCREENS", "Fertig."))
    sys.exit(0)
if kind == ["pane", "list"]:
    panes = [{{"pane_id": PREV, "tab_id": WS + ":t1", "workspace_id": WS, "agent": "claude",
              "tokens": {{}}}},
             {{"pane_id": WS + ":p2", "tab_id": WS + ":t1", "workspace_id": WS,
              "label": "Workflow", "tokens": {{"owner": PREV}}}}]
    print(json.dumps({{"result": {{"panes": panes}}}}))
    sys.exit(0)
if kind == ["workspace", "close"]:
    closed.write_text("x")
sys.exit(0)
"""


def _world(tmp_path: Path, name: str, *, prev: str = PREV, evidence: "str | None" = None,
           **extra) -> "tuple[Path, dict]":
    """Projekt + Fake-herdr + Umgebung; `evidence`: None|state|archive|auftrag|env."""
    root = tmp_path / name
    proj = _project(root)
    exe = root / "herdr-fake-706"
    exe.write_text(FAKE.format(py=sys.executable), encoding="utf-8")
    exe.chmod(0o755)
    env = _env(proj, herdr=exe, HERDR_WORKSPACE_ID=OWN_WS, FAKE_PREV=prev,
               FAKE_PREV_WS=PREV_WS)
    env.update({k: json.dumps(v) if isinstance(v, list) else v for k, v in extra.items()})
    claude = proj / ".claude"
    if evidence in ("state", "archive"):
        base = claude / "workflows" / ("_archive" if evidence == "archive" else "")
        (base / "feat-913.json").write_text(json.dumps(
            {"name": "feat-913", "current_phase": "phase8_complete",
             "handed_over_panes": ["w8B:p1", prev]}))
    elif evidence == "auftrag":
        data = json.loads((claude / "auftrag.json").read_text())
        data["handoff"] = {"issue": 548, "mode": "herdr", "at": "2026-12-11T10:00:00Z",
                           "pane": prev}
        (claude / "auftrag.json").write_text(json.dumps(data))
    elif evidence == "env":
        env["OPENSPEC_HANDOFF_PREV_PANE"] = prev
    return proj, env


def _runner(proj: Path, env: dict, mode=("handoff-cleanup", PREV), timeout_ms="8000"):
    t0 = time.monotonic()
    res = subprocess.run(
        [sys.executable, str(proj / ".claude/hooks/herdr_bridge.py"), *mode, "--grace", "0",
         "--retry", "0.05", "--timeout-ms", timeout_ms],
        capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)
    assert (res.returncode, res.stdout, res.stderr) == (0, "", "")
    return time.monotonic() - t0


def _closes(proj: Path) -> list:
    calls = _calls(proj)
    return [c for k in ("workspace close", "tab close", "pane close") for c in _of(calls, k)]


def _log(proj: Path) -> str:
    path = proj / ".claude" / "herdr_plan_pane.log"
    return path.read_text(encoding="utf-8") if path.exists() else ""


CLOSED = [["workspace", "close", PREV_WS]]


# --- AC-5 / AC-6: letzte Marke ❗ (Protokoll w70:p1, w8D:p1) -------------------

@pytest.mark.parametrize("evidence", ["state", "archive", "auftrag", "env"])
def test_alarm_mark_with_evidence_closes(tmp_path, evidence):
    """AC-5: `letzte Marke '❗', nichts geschlossen` darf es mit belegter Übergabe nicht geben."""
    proj, env = _world(tmp_path, "p", evidence=evidence, FAKE_SCREENS=[f"x\n{YOU}\n"])
    _runner(proj, env)
    assert _closes(proj) == CLOSED, _log(proj)


def test_alarm_mark_without_evidence_keeps_watching(tmp_path):
    """AC-6: ohne Beleg nicht schließen, aber weiter beobachten, bis ⏳ erscheint."""
    proj, env = _world(tmp_path, "later", FAKE_SCREENS=[f"x\n{YOU}\n"] * 3 + [f"{WAIT}\n"])
    _runner(proj, env)
    assert _closes(proj) == CLOSED, _log(proj)

    proj, env = _world(tmp_path, "never", FAKE_SCREENS=[f"x\n{YOU}\n"])
    _runner(proj, env, timeout_ms="1500")
    assert _closes(proj) == []
    assert len(_of(_calls(proj), "pane read")) >= 2, "nur einmal geprüft"
    assert _log(proj).count("letzte Marke") <= 2, "Log wird je Runde vollgeschrieben"


# --- AC-7: blocked, working, nicht lesbar --------------------------------------

@pytest.mark.parametrize("name,extra", [
    # w8D:p1 15:10:07 „nicht idle/done (Frist, blocked oder Fehler)“
    ("wait_failed", {"FAKE_WAITS": [1, 1, 0], "FAKE_SEQ": ["blocked", "blocked", "idle"]}),
    # w7W:p1 11:27:24 „Nachpruefung None“
    ("unreadable", {"FAKE_SEQ": ["garbage", "garbage", "idle"]}),
    ("working", {"FAKE_SEQ": ["working", "working", "working", "idle"]}),
    ("agent_ended", {"FAKE_SEQ": ["shell"]}),
])
def test_cleanup_survives_protocol_cases(tmp_path, name, extra):
    proj, env = _world(tmp_path, name, evidence="state", FAKE_SCREENS=[f"{YOU}\n"], **extra)
    _runner(proj, env)
    assert _closes(proj) == CLOSED, _log(proj)


@pytest.mark.parametrize("status", ["blocked", "working", "unknown"])
def test_busy_or_asking_predecessor_is_never_closed(tmp_path, status):
    proj, env = _world(tmp_path, status, evidence="env", FAKE_SEQ=[status],
                       FAKE_SCREENS=[f"{WAIT}\n"])
    _runner(proj, env, timeout_ms="1200")
    assert _closes(proj) == []
    assert status in _log(proj) and "Frist" in _log(proj), _log(proj)


# --- AC-8: Ende ohne Schließen ---------------------------------------------------

@pytest.mark.parametrize("name,extra,needle", [
    ("prev_gone", {"FAKE_WAITS": [1], "FAKE_SEQ": ["gone"]}, PREV),
    ("me_gone", {"FAKE_ME_GONE": "1"}, "Nachfolgerin"),
])
def test_watch_ends_when_a_side_is_gone(tmp_path, name, extra, needle):
    proj, env = _world(tmp_path, name, evidence="state", **extra)
    elapsed = _runner(proj, env, timeout_ms="30000")
    assert elapsed < 15 and _closes(proj) == []
    assert "existiert nicht mehr" in _log(proj) and needle in _log(proj)
    assert not list((proj / ".claude").glob("herdr_handoff_cleanup_*.lock"))


# --- AC-9: Fernübergabe ------------------------------------------------------------

@pytest.mark.parametrize("extra", [
    {"FAKE_SCREENS": [f"{YOU}\n"]},
    {"FAKE_WAITS": [1, 0], "FAKE_SEQ": ["blocked", "garbage", "working", "idle"],
     "FAKE_SCREENS": [f"{YOU}\n"]},
])
def test_self_cleanup_is_as_persistent(tmp_path, extra):
    proj, env = _world(tmp_path, "self", prev=PANE, evidence="auftrag", **extra)
    env["HERDR_WORKSPACE_ID"] = PREV_WS
    _runner(proj, env, mode=("handoff-cleanup-self", "--machine", "iMac", "--successor", "w9:p1"))
    assert _closes(proj) == CLOSED, _log(proj)


# --- AC-3 / AC-4: `handoff --close-prev` ---------------------------------------------

def _close_prev(proj, env, *args, timeout_ms="4000"):
    res = _handoff(proj, "--close-prev", *args, "--timeout-ms", timeout_ms, "--grace", "0",
                   "--retry", "0.05", env=env)
    assert "Traceback" not in res.stderr, res.stderr
    return res


@pytest.mark.parametrize("extra", [
    {}, {"FAKE_SEQ": ["working", "blocked", "garbage", "idle"]}, {"FAKE_SEQ": ["gone"]}])
def test_close_prev_closes_and_verifies(tmp_path, extra):
    proj, env = _world(tmp_path, "p", evidence="state", FAKE_SCREENS=[f"{YOU}\n"], **extra)
    res = _close_prev(proj, env, PREV)
    assert res.stdout.splitlines()[:1] == ["CLOSED=yes"] and res.returncode == 0, res.stdout
    if extra.get("FAKE_SEQ") != ["gone"]:
        assert _closes(proj) == CLOSED
        assert _calls(proj)[-1] == ["pane", "get", PREV], "Nachprüfung fehlt"


def test_close_prev_works_without_own_pane_and_with_env_target(tmp_path):
    """Aufruf per ssh vom anderen Rechner: kein eigenes Pane, Beleg im Projekt."""
    proj, env = _world(tmp_path, "ssh", evidence="auftrag")
    del env["HERDR_PANE_ID"], env["HERDR_WORKSPACE_ID"]
    assert _close_prev(proj, env, PREV).stdout.startswith("CLOSED=yes")
    assert _closes(proj) == CLOSED

    proj, env = _world(tmp_path, "env", evidence="env")
    assert _close_prev(proj, env).stdout.startswith("CLOSED=yes")
    assert _closes(proj) == CLOSED


@pytest.mark.parametrize("name,evidence,extra,target,word", [
    ("working", "state", {"FAKE_SEQ": ["working"]}, PREV, "working"),
    ("blocked", "state", {"FAKE_SEQ": ["blocked"]}, PREV, "blocked"),
    ("no_evidence", None, {}, PREV, "Beleg"),
    ("own_pane", "state", {}, PANE, "eigene"),
    ("no_target", None, {}, None, "Pane"),
])
def test_close_prev_refuses(tmp_path, name, evidence, extra, target, word):
    proj, env = _world(tmp_path, name, evidence=evidence, **extra)
    res = _close_prev(proj, env, *([target] if target else []), timeout_ms="700")
    lines = res.stdout.splitlines()
    assert lines[:1] == ["CLOSED=no"] and res.returncode == 1, (res.stdout, res.stderr)
    assert lines[1].startswith("REASON=") and word in lines[1], lines
    assert _closes(proj) == []


# --- AC-1 / AC-2: Pflichtschritt im Starttext ------------------------------------------

def _step_one(prompt: str) -> str:
    steps = [l for l in prompt.splitlines() if re.match(r"\d+\. ", l)]
    assert len(steps) >= 2 and steps[0].startswith("1. "), prompt
    assert "Vorgänger" in steps[0] and "schlie" in steps[0].lower(), steps[0]
    assert "CLOSED=yes" in steps[0], steps[0]
    assert "Rückfall" not in prompt and "bleibt sie offen" not in prompt, prompt
    return steps[0]


def test_next_issue_prompt_has_mandatory_first_step(tmp_path):
    proj, env = _world(tmp_path, "next")
    env["PATH"] = _env(proj, claude=True)["PATH"]
    _, prompt = _parse(_handoff(proj, env=env).stdout)
    step = _step_one(prompt)
    m = re.search(r"`python3 (\S+)/workflow\.py handoff --close-prev (\S+)`", step)
    assert m and m.group(2) == PANE, step
    # absoluter Pfad: nur so erlaubt ihn der Sitzungsschutz im Haupt-Ordner
    assert Path(m.group(1)).is_absolute(), step


def test_same_prompt_has_mandatory_first_step():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow
    for auftrag in (None, {"issues": [{"n": 706, "status": "open"}], "autark": True}):
        prompt = workflow.handoff_same_prompt("fix-706", 706, "/50-implement #706", auftrag,
                                              "core/hooks", PREV)
        step = _step_one(prompt)
        assert f"`python3 core/hooks/workflow.py handoff --close-prev {PREV}`" in step, step
        assert prompt.index("1. ") < prompt.index("waiting --clear") < prompt.index("resume")


def test_remote_prompt_closes_over_ssh(tmp_path):
    root, proj, env, _ = _ort_setup(tmp_path)
    res = _ort_run(proj, env, "handoff", "--start")
    run = next(c for c in _remote(_ort_calls(root)) if c[2:4] == ["pane", "run"])
    sent = shlex.split(run[5])[-1]
    step = _step_one(sent)
    m = re.search(r"`(ssh [^`]+)`", step)
    assert m, (step, res.stdout)
    argv = shlex.split(m.group(1))
    inner = shlex.split(argv[-1])
    assert inner[-3:] == ["handoff", "--close-prev", env["HERDR_PANE_ID"]], inner
    # #1382: keine Variablen des alten herdr mehr im Schliess-Befehl
    assert not [a for a in inner if a.startswith(("HERDR_ENV=", "HERDR_BIN_PATH="))], inner
    assert any(a.startswith("CLAUDE_PROJECT_DIR=/") for a in inner), inner
    script = inner[inner.index("python3") + 1]
    assert Path(script).is_absolute() and script.endswith("/workflow.py"), inner
    assert re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", argv[-2]), argv


def test_source_host_from_config(monkeypatch):
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow
    ort = {"starter": "/x", "projekt": "p", "quelle": "henemm"}
    monkeypatch.setattr(workflow, "trusted_config", lambda: {"autonomy": {"handoff_ort": ort}})
    assert workflow._handoff_ort_cfg()["quelle"] == "henemm"
    for bad in ("-oProxyCommand=x", "a b", "", 7, None):
        ort["quelle"] = bad
        quelle = workflow._handoff_ort_cfg()["quelle"]
        assert quelle and quelle != bad and re.fullmatch(r"[a-z0-9][a-z0-9._-]*", quelle)
