"""Auftragskette reisst nicht mehr ab (Issue #756, Epic #734).

Spec: docs/specs/fix-756-kette-reisst.md (AC-1 bis AC-13).

Vertraege aus der Spec (Implementation Details), gegen die diese Tests pruefen:
- `bash_gate.py` sperrt mit Exit 2 und dem Klartext
  „Übergabe nur aus der Hauptsitzung; Teilagenten starten keine Sitzungen“, wenn die
  Hook-Eingabe ein nicht leeres `agent_id` traegt und ein Segment `workflow.py` mit
  `handoff` + `--start` (auch `--same --start`) oder mit `chain` aufruft. Gilt ohne Workflow,
  bei `framework_disabled()` und trotz Override-Token. Ohne `agent_id` (Hauptsitzung, auch
  ueber `CLAUDE_TOOL_INPUT`) und bei harmlosen Befehlen bleibt alles erlaubt.
- `herdr_bridge.py handoff-cleanup <prev>` prueft unmittelbar vor dem Schliessen per
  `pane get <me>`, ob die Nachfolgerin noch existiert; sonst nichts schliessen und die
  Log-Zeile `handoff-cleanup: Nachfolgerin <me> existiert nicht mehr, nichts geschlossen`.
- `hook_utils.auftrag_mark_done(root, n)` hakt die eigene Kopie und alle weiteren Kopien
  (`.claude/auftrag/*.json`, `.claude/auftrag.json`) ab; in fremden Kopien aendert sich nur
  das Statusfeld; Symlinks, kaputte und fremdformatige Dateien bleiben unberuehrt.

Kein Netz: `herdr` ist ein Fake-Binary mit einer kleinen „Welt“ (JSON-Datei mit Panes,
Tabs, Arbeitsbereichen), das jeden Aufruf protokolliert. Hooks laufen als Subprozess
(cwd = tmp-Projekt).
"""

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    PANE, REPO_ROOT, WF, _calls, _env, _kv, _of, _parse, _project,
)

HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BASH_GATE = HOOKS_DIR / "bash_gate.py"

BLOCK_TEXT = "Übergabe nur aus der Hauptsitzung; Teilagenten starten keine Sitzungen"
AGENT_ID = "a1b2c3d4e5f6"
WS = "w9"
PREV = "pane-prev"
WAIT = "⏳ Läuft noch: Claude setzt #547 in einer frischen Sitzung fort. Du musst nichts tun."

START_COMMANDS = [
    'python3 "$_H/workflow.py" handoff --start',
    "python3 .claude/hooks/workflow.py handoff --same --start",
    "export OPENSPEC_ACTIVE_WORKFLOW=fix-1-x && python3 /opt/p/core/hooks/workflow.py "
    "handoff --same --start",
]
CHAIN_COMMANDS = [
    'python3 "$_H/workflow.py" chain 60-validate',
    "python3 .claude/hooks/workflow.py chain x",
    "cd /tmp && python3 core/hooks/workflow.py chain 50-implement",
]
HARMLESS_COMMANDS = [
    'python3 "$_H/workflow.py" handoff',
    'python3 "$_H/workflow.py" handoff --same',
    'python3 "$_H/workflow.py" status',
    'python3 "$_H/workflow.py" context',
]


# --- Fake-herdr mit Welt ------------------------------------------------------

FAKE_HERDR = """#!{py}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
wpath = os.environ["FAKE_WORLD"]
world = json.load(open(wpath))
panes = world.setdefault("panes", {{}})
kind = args[:2]
def save():
    with open(wpath, "w") as fh:
        json.dump(world, fh)
def opt(flag, default=None):
    return args[args.index(flag) + 1] if flag in args else default
def new_id():
    world["counter"] = world.get("counter", 0) + 1
    return world["counter"]
def entry(pid):
    p = panes[pid]
    return {{"pane_id": pid, "tab_id": p["tab"], "workspace_id": p["ws"], "label": "",
            "agent": "claude", "agent_status": p.get("status", "working"), "tokens": {{}}}}
if kind == ["workspace", "create"]:
    n = new_id()
    ws, pid = "wn%d" % n, "pane-n%d" % n
    panes[pid] = {{"tab": ws + ":t1", "ws": ws, "status": "working", "screen": ""}}
    save()
    print(json.dumps({{"result": {{"type": "workspace_created",
        "workspace": {{"workspace_id": ws, "label": "x"}}, "tab": {{"tab_id": ws + ":t1"}},
        "root_pane": {{"pane_id": pid, "workspace_id": ws}}}}}}))
    sys.exit(0)
if kind == ["workspace", "close"]:
    ws = args[2]
    for pid in [p for p, v in panes.items() if v["ws"] == ws]:
        del panes[pid]
    save()
    sys.exit(0)
if kind == ["tab", "create"]:
    n = new_id()
    ws = opt("--workspace", os.environ.get("HERDR_WORKSPACE_ID", "w0"))
    tab, pid = "%s:tn%d" % (ws, n), "pane-n%d" % n
    panes[pid] = {{"tab": tab, "ws": ws, "status": "working", "screen": ""}}
    save()
    print(json.dumps({{"result": {{"tab": {{"tab_id": tab}}, "root_pane": {{"pane_id": pid}}}}}}))
    sys.exit(0)
if kind == ["pane", "split"]:
    n = new_id()
    own = panes.get(args[2], {{"tab": "w0:t0", "ws": "w0"}})
    pid = "pane-n%d" % n
    panes[pid] = {{"tab": own["tab"], "ws": own["ws"], "status": "working", "screen": ""}}
    save()
    print(json.dumps({{"result": {{"pane": {{"pane_id": pid}}}}}}))
    sys.exit(0)
if kind == ["pane", "run"]:
    sys.exit(0 if args[2] in panes else 1)
if kind == ["agent", "wait"]:
    sys.exit(0 if args[2] in panes else 1)
if kind == ["pane", "get"]:
    pid = args[2] if len(args) > 2 else ""
    if pid in os.environ.get("FAKE_GET_EMPTY", "").split(","):
        print("{{}}")
        sys.exit(0)
    if pid not in panes:
        print(json.dumps({{"error": {{"message": "pane not found"}}}}))
        sys.exit(1)
    print(json.dumps({{"result": {{"pane": entry(pid)}}}}))
    sys.exit(0)
if kind == ["pane", "read"]:
    pid = args[2] if len(args) > 2 else ""
    if pid not in panes:
        sys.exit(1)
    sys.stdout.write(panes[pid].get("screen", ""))
    sys.exit(0)
if kind == ["pane", "list"]:
    ws = opt("--workspace")
    out = [entry(p) for p, v in panes.items() if ws is None or v["ws"] == ws]
    print(json.dumps({{"result": {{"panes": out}}}}))
    sys.exit(0)
if kind == ["pane", "close"]:
    panes.pop(args[2], None)
    save()
    sys.exit(0)
if kind == ["tab", "close"]:
    tab = args[2]
    for pid in [p for p, v in panes.items() if v["tab"] == tab]:
        del panes[pid]
    save()
    sys.exit(0)
sys.exit(0)
"""


def _fake_world_herdr(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    exe = root / "herdr-fake-756"
    exe.write_text(FAKE_HERDR.format(py=sys.executable))
    exe.chmod(0o755)
    return exe


def _world_file(proj: Path) -> Path:
    return proj.parent / "world.json"


def _set_world(proj: Path, panes: dict, counter: int = 0) -> None:
    _world_file(proj).write_text(json.dumps({"panes": panes, "counter": counter}))


def _world(proj: Path) -> dict:
    return json.loads(_world_file(proj).read_text())["panes"]


def _update_pane(proj: Path, pid: str, **fields) -> None:
    data = json.loads(_world_file(proj).read_text())
    data["panes"][pid].update(fields)
    _world_file(proj).write_text(json.dumps(data))


def _herdr_env(proj: Path, herdr: Path, pane: str, ws: str, **extra) -> dict:
    env = _env(proj, claude=True, herdr=herdr, HERDR_WORKSPACE_ID=ws,
               FAKE_WORLD=str(_world_file(proj)), **extra)
    env["HERDR_PANE_ID"] = pane
    return env


def _runner(proj: Path, env: dict, prev: str):
    return subprocess.run(
        [sys.executable, str(proj / ".claude" / "hooks" / "herdr_bridge.py"),
         "handoff-cleanup", prev, "--grace", "0", "--timeout-ms", "5000"],
        capture_output=True, text=True, env=env, cwd=str(proj), timeout=60)


def _closes(proj: Path) -> list:
    calls = _calls(proj)
    return _of(calls, "tab close") + _of(calls, "pane close") + _of(calls, "workspace close")


def _log_text(proj: Path) -> str:
    path = proj / ".claude" / "herdr_plan_pane.log"
    return path.read_text(encoding="utf-8") if path.exists() else ""


# --- Gate-Helfer ---------------------------------------------------------------

def _sandbox(root: Path, workflow: bool = False) -> Path:
    claude = root / ".claude"
    claude.mkdir(parents=True, exist_ok=True)
    (root / ".git").mkdir(exist_ok=True)
    if workflow:
        (claude / "workflows").mkdir(exist_ok=True)
        (claude / "active_workflow").write_text("sandboxwf\n")
        (claude / "workflows" / "sandboxwf.json").write_text(json.dumps({
            "name": "sandboxwf", "current_phase": "phase6_implement",
            "workflow_type": "feature"}))
    return root


def _gate_env(project_dir: Path, **extra) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("OPENSPEC_", "HERDR_", "FAKE_"))
           and k not in ("CLAUDE_TOOL_INPUT", "CLAUDE_PROJECT_DIR", "CLAUDE_PLUGIN_ROOT")}
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env.update(extra)
    return env


def _gate_stdin(command: str, project_dir: Path, agent_id=None, agent_type=None,
                gate: Path = BASH_GATE, **extra) -> subprocess.CompletedProcess:
    """bash_gate mit realer Hook-Eingabe-JSON auf stdin (wie Claude Code sie liefert)."""
    payload = {"session_id": "sid-756", "transcript_path": str(project_dir / "t.jsonl"),
               "cwd": str(project_dir), "hook_event_name": "PreToolUse",
               "tool_name": "Bash", "tool_input": {"command": command,
                                                   "description": "x"}}
    if agent_id is not None:
        payload["agent_id"] = agent_id
    if agent_type is not None:
        payload["agent_type"] = agent_type
    return subprocess.run([sys.executable, str(gate)], input=json.dumps(payload),
                          cwd=str(project_dir), env=_gate_env(project_dir, **extra),
                          capture_output=True, text=True, timeout=60)


def _gate_env_input(command: str, project_dir: Path) -> subprocess.CompletedProcess:
    """bash_gate ueber den Env-Weg `CLAUDE_TOOL_INPUT` (kein `agent_id` moeglich)."""
    env = _gate_env(project_dir, CLAUDE_TOOL_INPUT=json.dumps({"command": command}))
    return subprocess.run([sys.executable, str(BASH_GATE)], cwd=str(project_dir), env=env,
                          capture_output=True, text=True, timeout=60)


def _override_token(root: Path, name: str = "sandboxwf") -> None:
    (root / ".claude" / "user_override_token.json").write_text(json.dumps({
        "version": 2,
        "tokens": {name: {"created": datetime.now().isoformat(),
                          "granted_by": "user_prompt"}},
    }))


def _assert_blocked(res, label) -> None:
    assert res.returncode == 2, (label, res.returncode, res.stdout, res.stderr)
    assert BLOCK_TEXT in (res.stdout + res.stderr), (label, res.stdout, res.stderr)


def _assert_allowed(res, label) -> None:
    assert res.returncode == 0, (label, res.returncode, res.stdout, res.stderr)


# --- Auftrags-Helfer ---------------------------------------------------------------

def _auftrag_dir(proj: Path) -> Path:
    return proj / ".claude" / "auftrag"


def _copy_path(proj: Path, ws: str) -> Path:
    return _auftrag_dir(proj) / f"herdr-{ws}.json"


def _auftrag_data(issues, *, owner_key="", note="", handoff=None,
                  created="2026-12-06T08:00:00Z", updated="2026-12-06T08:30:00Z") -> dict:
    data = {"issues": [{"n": n, "status": s} for n, s in issues], "autark": True,
            "note": note, "spur": "", "created": created, "updated": updated}
    if owner_key:
        data["owner"] = {"key": owner_key, "pid": "424242", "boot": "boot-756"}
    if handoff is not None:
        data["handoff"] = handoff
    return data


def _write_copy(path: Path, data: dict) -> Path:
    """Im Format von `write_auftrag` (indent=2, ensure_ascii=False)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def _status(path: Path, n: int) -> str:
    data = json.loads(path.read_text(encoding="utf-8"))
    return next(e["status"] for e in data["issues"] if e["n"] == n)


def _mark(proj: Path, n, ws: "str | None" = None):
    """`auftrag_mark_done(proj, n)` in einer Sitzung mit Kennung `herdr-<ws>` (oder ohne)."""
    code = ("import sys, json; sys.path.insert(0, %r); import hook_utils; "
            "print(json.dumps(hook_utils.auftrag_mark_done(%r, %r)))"
            % (str(proj / ".claude" / "hooks"), str(proj), n))
    extra = {"HERDR_WORKSPACE_ID": ws} if ws else {}
    env = _env(proj, **extra)
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env=env, cwd=str(proj), timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "Traceback" not in res.stderr, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


# =============================================================================
# (a) Gate
# =============================================================================

# --- AC-1 -------------------------------------------------------------------

def test_subagent_handoff_start_is_blocked(tmp_path):
    """AC-1: Teilagent (agent_id gesetzt) + `workflow.py handoff [--same] --start` -> Exit 2."""
    proj = _sandbox(tmp_path / "p")
    for cmd in START_COMMANDS:
        _assert_blocked(_gate_stdin(cmd, proj, agent_id=AGENT_ID,
                                    agent_type="general-purpose"), cmd)


# --- AC-2 -------------------------------------------------------------------

def test_subagent_chain_is_blocked(tmp_path):
    """AC-2: Teilagent + `workflow.py chain 60-validate` -> Exit 2 mit demselben Klartext."""
    proj = _sandbox(tmp_path / "p")
    for cmd in CHAIN_COMMANDS:
        _assert_blocked(_gate_stdin(cmd, proj, agent_id=AGENT_ID,
                                    agent_type="general-purpose"), cmd)


# --- AC-3 -------------------------------------------------------------------

def test_block_applies_without_workflow_and_ignores_override(tmp_path):
    """AC-3: ohne Workflow, bei framework_disabled() und mit gueltigem Override-Token bleibt
    die Sperre (Exit 2)."""
    cmds = [CHAIN_COMMANDS[1], START_COMMANDS[0], START_COMMANDS[1]]

    no_wf = _sandbox(tmp_path / "ohne_workflow")
    _override_token(no_wf, "irgendein-wf")
    for cmd in cmds:
        _assert_blocked(_gate_stdin(cmd, no_wf, agent_id=AGENT_ID), ("ohne Workflow", cmd))

    off = _sandbox(tmp_path / "framework_off")
    _override_token(off, "irgendein-wf")
    for cmd in cmds:
        _assert_blocked(_gate_stdin(cmd, off, agent_id=AGENT_ID, OPENSPEC_FRAMEWORK="off"),
                        ("framework off", cmd))

    with_wf = _sandbox(tmp_path / "mit_workflow", workflow=True)
    _override_token(with_wf, "sandboxwf")
    for cmd in cmds:
        _assert_blocked(_gate_stdin(cmd, with_wf, agent_id=AGENT_ID),
                        ("Workflow + Override", cmd))


# --- AC-4 -------------------------------------------------------------------

def test_main_session_and_harmless_subagent_commands_allowed(tmp_path):
    """AC-4: Hauptsitzung (ohne agent_id, auch ueber CLAUDE_TOOL_INPUT) darf starten;
    Teilagent darf handoff ohne --start, status, context; leeres agent_id zaehlt nicht."""
    proj = _sandbox(tmp_path / "p")
    for cmd in START_COMMANDS + CHAIN_COMMANDS:
        _assert_allowed(_gate_stdin(cmd, proj), ("Hauptsitzung stdin", cmd))
        _assert_allowed(_gate_env_input(cmd, proj), ("Hauptsitzung Env", cmd))
        # `--agent`-Hauptsitzung: agent_type ohne agent_id ist kein Teilagent
        _assert_allowed(_gate_stdin(cmd, proj, agent_type="developer-agent"),
                        ("agent_type ohne agent_id", cmd))
    for cmd in HARMLESS_COMMANDS:
        _assert_allowed(_gate_stdin(cmd, proj, agent_id=AGENT_ID,
                                    agent_type="general-purpose"), ("Teilagent harmlos", cmd))
    for cmd in START_COMMANDS[:2]:
        _assert_allowed(_gate_stdin(cmd, proj, agent_id=""), ("leeres agent_id", cmd))


# --- AC-11 ------------------------------------------------------------------

def test_agent_id_detected_via_stdin_payload(tmp_path):
    """AC-11: gleiche reale Hook-Eingabe auf stdin; Hauptsitzung durch, Teilagent gesperrt."""
    proj = _sandbox(tmp_path / "p", workflow=True)
    cmd = "python3 .claude/hooks/workflow.py handoff --same --start"
    main = _gate_stdin(cmd, proj)
    sub = _gate_stdin(cmd, proj, agent_id=AGENT_ID, agent_type="general-purpose")
    _assert_allowed(main, "Hauptsitzung")
    _assert_blocked(sub, "Teilagent")


# =============================================================================
# (b) Laeufer handoff-cleanup
# =============================================================================

def _runner_world(proj: Path, *, successor: bool) -> None:
    panes = {PREV: {"tab": f"{WS}:t1", "ws": WS, "status": "idle",
                    "screen": f"Fertig.\n\n{WAIT}\n"}}
    if successor:
        panes[PANE] = {"tab": f"{WS}:t2", "ws": WS, "status": "working", "screen": ""}
    _set_world(proj, panes)


# --- AC-5 -------------------------------------------------------------------

def test_cleanup_skips_close_when_successor_missing(tmp_path):
    """AC-5: `pane get <me>` scheitert bzw. liefert `{}` -> kein Schliessen, Log-Zeile, Exit 0."""
    cases = {
        "get_fails": ({}, False),          # Nachfolgerin nicht in der Welt -> Exit 1
        "get_empty": ({"FAKE_GET_EMPTY": PANE}, True),  # Antwort `{}`
    }
    for label, (extra, successor) in cases.items():
        proj = _project(tmp_path / label, auftrag=False)
        herdr = _fake_world_herdr(tmp_path / label)
        _runner_world(proj, successor=successor)
        res = _runner(proj, _herdr_env(proj, herdr, PANE, WS, **extra), PREV)
        assert res.returncode == 0, (label, res.stdout, res.stderr)
        assert res.stdout == "" and res.stderr == "", (label, res.stdout, res.stderr)
        assert _closes(proj) == [], (label, _calls(proj))
        assert PREV in _world(proj), (label, _world(proj))
        line = f"handoff-cleanup: Nachfolgerin {PANE} existiert nicht mehr, nichts geschlossen"
        assert line in _log_text(proj), (label, _log_text(proj))


# --- AC-6 -------------------------------------------------------------------

def test_cleanup_closes_predecessor_when_successor_exists(tmp_path):
    """AC-6: Nachfolgerin vorhanden -> Vorgaengerin wird wie bisher geschlossen (hier: ihr
    Tab enthaelt nur sie), keine Log-Zeile „existiert nicht mehr“."""
    proj = _project(tmp_path / "p", auftrag=False)
    herdr = _fake_world_herdr(tmp_path / "p")
    _runner_world(proj, successor=True)
    res = _runner(proj, _herdr_env(proj, herdr, PANE, WS), PREV)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert _closes(proj) == [["tab", "close", f"{WS}:t1"]], _calls(proj)
    assert PREV not in _world(proj) and PANE in _world(proj), _world(proj)
    assert "existiert nicht mehr" not in _log_text(proj), _log_text(proj)

    # gemeinsamer Tab: genau ein `pane close <prev>`
    proj = _project(tmp_path / "shared", auftrag=False)
    herdr = _fake_world_herdr(tmp_path / "shared")
    _set_world(proj, {PREV: {"tab": f"{WS}:t1", "ws": WS, "status": "idle",
                             "screen": f"x\n{WAIT}\n"},
                      PANE: {"tab": f"{WS}:t1", "ws": WS, "status": "working", "screen": ""}})
    res = _runner(proj, _herdr_env(proj, herdr, PANE, WS), PREV)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert _closes(proj) == [["pane", "close", PREV]], _calls(proj)
    assert "existiert nicht mehr" not in _log_text(proj), _log_text(proj)


# =============================================================================
# (c) Auftrag in allen Kopien
# =============================================================================

# --- AC-7 -------------------------------------------------------------------

def test_mark_done_updates_all_copies(tmp_path):
    """AC-7: Abhaken aus Sitzung B setzt die Nummer in B und in A (Ursprung) auf done."""
    proj = _project(tmp_path / "p", auftrag=False)
    a = _write_copy(_copy_path(proj, "wA"),
                    _auftrag_data([(739, "done"), (740, "open"), (742, "open")],
                                  owner_key="herdr-wA"))
    b = _write_copy(_copy_path(proj, "wB"),
                    _auftrag_data([(740, "open"), (742, "open")], owner_key="herdr-wB"))
    assert _mark(proj, 740, ws="wB") is True
    assert _status(b, 740) == "done", b.read_text()
    assert _status(a, 740) == "done", a.read_text()
    assert _status(a, 742) == "open" and _status(b, 742) == "open"


# --- AC-8 -------------------------------------------------------------------

def test_mark_done_keeps_foreign_copy_otherwise_unchanged(tmp_path):
    """AC-8: fremde Kopie A unterscheidet sich danach nur im Status dieser einen Nummer
    (Besitzer-Vermerk, Zeitstempel, Uebergabe-Vermerk, Reihenfolge, Format unveraendert)."""
    proj = _project(tmp_path / "p", auftrag=False)
    a_data = _auftrag_data([(739, "done"), (740, "open"), (741, "open"), (742, "open")],
                           owner_key="herdr-wA", note="Kette für #739–#742 (Ü)",
                           handoff={"issue": 740, "mode": "herdr",
                                    "at": "2026-12-06T09:03:00Z", "pane": "w38:p5"},
                           created="2026-12-06T07:00:00Z", updated="2026-12-06T08:15:00Z")
    a = _write_copy(_copy_path(proj, "wA"), a_data)
    _write_copy(_copy_path(proj, "wB"),
                _auftrag_data([(740, "open"), (741, "open")], owner_key="herdr-wB"))
    before = a.read_text(encoding="utf-8")
    assert _mark(proj, 740, ws="wB") is True

    after = a.read_text(encoding="utf-8")
    expected = json.loads(before)
    next(e for e in expected["issues"] if e["n"] == 740)["status"] = "done"
    parsed = json.loads(after)
    assert parsed == expected, after
    assert list(parsed.keys()) == list(expected.keys()), after
    assert [e["n"] for e in parsed["issues"]] == [739, 740, 741, 742], after
    # byte-genau: genau eine Zeile anders, und zwar nur open -> done
    b_lines, a_lines = before.splitlines(), after.splitlines()
    assert len(b_lines) == len(a_lines), (before, after)
    diff = [(x, y) for x, y in zip(b_lines, a_lines) if x != y]
    assert len(diff) == 1, diff
    old, new = diff[0]
    assert '"open"' in old and new == old.replace('"open"', '"done"'), diff


# --- AC-9 -------------------------------------------------------------------

def test_mark_done_skips_symlink_broken_and_foreign_files(tmp_path):
    """AC-9: Symlink, kaputte und fremdformatige Datei bleiben unveraendert, gueltige Kopien
    werden abgehakt, kein Wurf; ohne Treffer False; nur Altdatei -> ebenfalls abgehakt."""
    proj = _project(tmp_path / "p", auftrag=False)
    folder = _auftrag_dir(proj)
    a = _write_copy(_copy_path(proj, "wA"),
                    _auftrag_data([(740, "open")], owner_key="herdr-wA"))
    b = _write_copy(_copy_path(proj, "wB"),
                    _auftrag_data([(740, "open")], owner_key="herdr-wB"))
    outside = _write_copy(proj / "outside-auftrag.json",
                          _auftrag_data([(740, "open")], owner_key="herdr-wX"))
    link = folder / "herdr-wLink.json"
    link.symlink_to(outside)
    broken = folder / "herdr-wBroken.json"
    broken.write_text('{"issues": [{"n": 740, "status": "open"}', encoding="utf-8")
    foreign = folder / "herdr-wForeign.json"
    foreign.write_text(json.dumps([{"n": 740, "status": "open"}]), encoding="utf-8")
    odd = folder / "herdr-wOdd.json"
    odd.write_text(json.dumps({"issues": "740 open", "status": "open"}), encoding="utf-8")
    untouched = {p: p.read_bytes() for p in (outside, broken, foreign, odd)}

    assert _mark(proj, 740, ws="wB") is True
    assert _status(b, 740) == "done", b.read_text()
    assert _status(a, 740) == "done", a.read_text()
    assert link.is_symlink() and os.readlink(link) == str(outside)
    for path, content in untouched.items():
        assert path.read_bytes() == content, path

    # ohne Treffer in irgendeiner Kopie: False, nichts veraendert
    snapshot = {p: p.read_bytes() for p in (a, b, outside, broken, foreign, odd)}
    assert _mark(proj, 999, ws="wB") is False
    for path, content in snapshot.items():
        assert path.read_bytes() == content, path

    # nur die Altdatei `.claude/auftrag.json`
    legacy_proj = _project(tmp_path / "legacy", auftrag=False)
    legacy = _write_copy(legacy_proj / ".claude" / "auftrag.json",
                         _auftrag_data([(740, "open"), (741, "open")]))
    assert _mark(legacy_proj, 740) is True
    assert _status(legacy, 740) == "done", legacy.read_text()
    assert _status(legacy, 741) == "open", legacy.read_text()


# --- AC-10 ------------------------------------------------------------------

def test_mark_done_from_session_without_own_copy(tmp_path):
    """AC-10: Sitzung ohne eigene Kopie, fremde Kopie enthaelt die Nummer -> True, abgehakt."""
    proj = _project(tmp_path / "p", auftrag=False)
    data = _auftrag_data([(740, "open"), (741, "open")], owner_key="herdr-wA")
    # fremde, laufende Sitzung: lebender Besitzer, wird nicht uebernommen (#763 AC-5)
    data["owner"] = {"key": "herdr-wA", "pid": str(os.getpid()), "boot": ""}
    a = _write_copy(_copy_path(proj, "wA"), data)
    assert not _copy_path(proj, "wC").exists()
    assert _mark(proj, 740, ws="wC") is True
    assert _status(a, 740) == "done", a.read_text()
    assert _status(a, 741) == "open", a.read_text()


# --- #764: Abschalter und Schreibfehler ---------------------------------------

def _mark_failing_write(proj: Path, n, ws: "str | None" = None):
    """Wie `_mark`, aber `hook_utils.atomic_write_text` wirft (Schreiben scheitert)."""
    code = ("import sys, json; sys.path.insert(0, %r); import hook_utils\n"
            "def _boom(*a, **k):\n"
            "    raise OSError(28, 'No space left on device')\n"
            "hook_utils.atomic_write_text = _boom\n"
            "print(json.dumps(hook_utils.auftrag_mark_done(%r, %r)))\n"
            % (str(proj / ".claude" / "hooks"), str(proj), n))
    extra = {"HERDR_WORKSPACE_ID": ws} if ws else {}
    env = _env(proj, **extra)
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         env=env, cwd=str(proj), timeout=60)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "Traceback" not in res.stderr, res.stderr
    return json.loads(res.stdout.strip().splitlines()[-1])


def test_764_disabled_auftrag_marks_nothing(tmp_path):
    """#764 AC-1: `auftrag: enabled: false` -> False, beide Kopien byte-gleich."""
    proj = _project(tmp_path / "p", auftrag=False, config="auftrag:\n  enabled: false\n")
    a = _write_copy(_copy_path(proj, "wA"),
                    _auftrag_data([(740, "open"), (741, "open")], owner_key="herdr-wA"))
    data_b = _auftrag_data([(740, "open")], owner_key="herdr-wB")
    data_b["owner"] = {"key": "herdr-wB", "pid": str(os.getpid()), "boot": ""}
    b = _write_copy(_copy_path(proj, "wB"), data_b)
    before = {p: p.read_bytes() for p in (a, b)}
    assert _mark(proj, 740, ws="wA") is False
    for path, content in before.items():
        assert path.read_bytes() == content, path.read_text()


def test_764_failed_write_reports_no_hit(tmp_path):
    """#764 AC-2: Schreiben der fremden Kopie scheitert -> kein Wurf, False, Kopie unveraendert."""
    proj = _project(tmp_path / "p", auftrag=False)
    data = _auftrag_data([(740, "open"), (741, "open")], owner_key="herdr-wA")
    data["owner"] = {"key": "herdr-wA", "pid": str(os.getpid()), "boot": ""}
    a = _write_copy(_copy_path(proj, "wA"), data)
    assert not _copy_path(proj, "wC").exists()
    before = a.read_bytes()
    assert _mark_failing_write(proj, 740, ws="wC") is False
    assert a.read_bytes() == before, a.read_text()


def test_764_foreign_copy_already_done_counts_as_hit(tmp_path):
    """#764 AC-3: fremde Kopie fuehrt die Nummer schon als done -> weiterhin True."""
    proj = _project(tmp_path / "p", auftrag=False)
    data = _auftrag_data([(740, "done"), (741, "open")], owner_key="herdr-wA")
    data["owner"] = {"key": "herdr-wA", "pid": str(os.getpid()), "boot": ""}
    a = _write_copy(_copy_path(proj, "wA"), data)
    assert not _copy_path(proj, "wC").exists()
    assert _mark(proj, 740, ws="wC") is True
    assert _status(a, 740) == "done", a.read_text()


# =============================================================================
# (d) Kette Ende zu Ende
# =============================================================================

CHAIN_CFG = "adr_gate:\n  enabled: false\npo_briefing_gate:\n  enabled: false\n"
GATE_OK = {"context_file": "docs/context/feat-547-x.md",
           "spec_file": "docs/specs/feat-547-x.md", "spec_approved": True,
           "red_test_done": True}


def _state_file(proj: Path) -> Path:
    return proj / ".claude" / "workflows" / f"{WF}.json"


def _set_state(proj: Path, **fields) -> None:
    data = json.loads(_state_file(proj).read_text())
    data.update(fields)
    data.pop("handoff_same", None)  # wie record_transition (#700)
    data.pop("waiting_on", None)
    _state_file(proj).write_text(json.dumps(data))


def _wf(proj: Path, *args: str, env: dict):
    return subprocess.run([sys.executable, str(proj / ".claude" / "hooks" / "workflow.py"),
                           *args], capture_output=True, text=True, env=env, cwd=str(proj),
                          timeout=60)


def _phase_handoff(proj: Path, herdr: Path, pane: str, ws: str, problems: list) -> str:
    """Eine Phasen-Uebergabe: Teilagent versucht zu starten (muss gesperrt sein), die
    Hauptsitzung startet die Nachfolgerin, deren Laeufer schliesst die Vorgaengerin."""
    gate_proj = proj  # Gate laeuft im echten tmp-Projekt mit aktivem Workflow
    for cmd in ("python3 .claude/hooks/workflow.py handoff --same --start",
                "python3 .claude/hooks/workflow.py chain 50-implement"):
        sub = _gate_stdin(cmd, gate_proj, agent_id=AGENT_ID, agent_type="general-purpose",
                          gate=proj / ".claude" / "hooks" / "bash_gate.py")
        if sub.returncode != 2:
            problems.append(f"Teilagent in {pane} nicht gesperrt: {cmd!r} -> Exit "
                            f"{sub.returncode}")
    main = _gate_stdin("python3 .claude/hooks/workflow.py handoff --same --start", gate_proj,
                       gate=proj / ".claude" / "hooks" / "bash_gate.py")
    assert main.returncode == 0, ("Hauptsitzung", pane, main.stdout, main.stderr)

    before = set(_world(proj))
    res = _wf(proj, "handoff", "--same", "--start", env=_herdr_env(proj, herdr, pane, ws))
    assert res.returncode == 0, (pane, res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (pane, res.stdout, res.stderr)
    new = sorted(set(_world(proj)) - before)
    assert len(new) == 1, (pane, _world(proj))
    successor = new[0]
    succ_ws = _world(proj)[successor]["ws"]
    assert succ_ws != ws, ("#763: Nachfolgerin im eigenen Arbeitsbereich", _world(proj))

    # Vorgaengerin endet mit ⏳ und ruht; Laeufer der Nachfolgerin raeumt auf
    _update_pane(proj, pane, status="idle", screen=f"Übergeben.\n\n{WAIT}\n")
    _update_pane(proj, successor, status="working")
    run = _runner(proj, _herdr_env(proj, herdr, successor, succ_ws), pane)
    assert run.returncode == 0, (run.stdout, run.stderr)
    assert pane not in _world(proj), ("Vorgaengerin nicht geschlossen", pane, _calls(proj))
    assert successor in _world(proj), ("Nachfolgerin geschlossen", successor, _calls(proj))
    return successor, succ_ws


def test_chain_two_handoffs_then_next_issue_starts(tmp_path):
    """AC-12: Issue A (#547) mit zwei Phasen-Uebergaben, dann Abschluss -> Issue B (#548)
    startet in frischer Sitzung, A ist in der Ursprungskopie abgehakt, kein Pane der
    aktuellen Sitzung geschlossen; Teilagenten konnten unterwegs nichts starten."""
    proj = _project(tmp_path / "p", auftrag=False, phase="phase5_tdd_red", config=CHAIN_CFG)
    _set_state(proj, current_phase="phase5_tdd_red", red_test_done=True)
    herdr = _fake_world_herdr(tmp_path / "p")
    ws = "w2"
    # Ursprungskopie: die Sitzung, die den Auftrag angenommen und #547 uebergeben hat (w1)
    origin_data = _auftrag_data(
        [(547, "open"), (548, "open")], owner_key="herdr-w1",
        handoff={"issue": 547, "mode": "herdr", "at": "2026-12-06T08:40:00Z",
                 "pane": "pane-origin"})
    # w1 laeuft weiter (pane-origin lebt): lebender Besitzer, nie verwaist (#763 AC-5)
    origin_data["owner"] = {"key": "herdr-w1", "pid": str(os.getpid()), "boot": ""}
    origin = _write_copy(_copy_path(proj, "w1"), origin_data)
    # eigene Kopie der Sitzung fuer #547 im Arbeitsbereich w2 (per `queue add` angelegt)
    own = _write_copy(_copy_path(proj, ws), _auftrag_data(
        [(547, "open"), (548, "open")], owner_key=f"herdr-{ws}"))
    _set_world(proj, {
        "pane-origin": {"tab": "w1:t1", "ws": "w1", "status": "idle", "screen": "x"},
        PANE: {"tab": f"{ws}:t1", "ws": ws, "status": "working", "screen": ""},
    })
    problems: list = []

    # Uebergabe 1 (phase5 -> /50-implement) und Uebergabe 2 (phase6 -> naechster Schritt)
    s1, ws1 = _phase_handoff(proj, herdr, PANE, ws, problems)
    _set_state(proj, current_phase="phase6_implement", **GATE_OK)
    s2, ws2 = _phase_handoff(proj, herdr, s1, ws1, problems)

    # Abschluss von #547 in der aktuellen Sitzung s2
    _set_state(proj, workflow_type="feature-fast", current_phase="phase7_validate",
               spec_file="docs/specs/feat-547-x.md", spec_approved=True)
    log = proj / ".claude" / "workflows" / "_log" / f"20261206100000_{WF}.yaml"
    log.write_text("outcome: success\n")
    spec = proj / "docs" / "specs" / "feat-547-x.md"
    spec.parent.mkdir(parents=True, exist_ok=True)
    spec.write_text("# Spec\n\n## Acceptance Criteria\n\n- **AC-1:** a\n")
    env_s2 = _herdr_env(proj, herdr, s2, ws2)
    done = _wf(proj, "complete", env=env_s2)
    assert done.returncode == 0, (done.stdout, done.stderr)
    assert not _state_file(proj).exists(), done.stdout
    # #763 AC-5: die verwaiste Kopie von w2 ist mit in den neuen Arbeitsbereich gewandert
    moved = _copy_path(proj, ws2)
    assert not own.exists(), "verwaiste Kopie herdr-w2 nicht uebernommen"
    assert _status(moved, 547) == "done", moved.read_text()

    # naechstes Issue #548 startet in frischer Sitzung
    before = set(_world(proj))
    res = _wf(proj, "handoff", "--start", env=env_s2)
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "NEXT") == "548", res.stdout
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    fresh = sorted(set(_world(proj)) - before)
    assert len(fresh) == 1, _world(proj)
    runs = [c for c in _of(_calls(proj), "pane run") if c[2] == fresh[0]]
    assert len(runs) == 1 and runs[0][3].startswith("exec claude "), _calls(proj)
    assert "548" in prompt, prompt

    # kein Pane der aktuellen Sitzung geschlossen
    assert s2 in _world(proj), _world(proj)
    own_tab = _world(proj)[s2]["tab"]
    for call in _closes(proj):
        assert call[2] not in (s2, own_tab, ws2), ("eigene Sitzung geschlossen", call)

    # #756: Ursprungskopie abgehakt, Teilagenten gesperrt
    if _status(origin, 547) != "done":
        problems.append("Ursprungskopie herdr-w1: #547 nicht abgehakt "
                        f"({json.loads(origin.read_text())['issues']})")
    assert not problems, "\n".join(problems)


# =============================================================================
# (e) Version
# =============================================================================

# --- AC-13 ------------------------------------------------------------------

def _ver(text: str) -> tuple:
    return tuple(int(x) for x in text.split("."))


def test_changelog_and_version_consistent():
    """AC-13: genau ein CHANGELOG-Versionsabschnitt mit #756, und zwar eine Patch-Version
    (x.y.z mit z >= 1, ohne feste Nummer: der Hauptstand kann vorher weiterziehen);
    plugin.json nennt dieselbe oder eine spaetere Version, nicht 4.37.0, gleich CLAUDE.md."""
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    sections = re.findall(r"^## \[(\d+\.\d+\.\d+)\][^\n]*\n(.*?)(?=^## \[|\Z)", changelog,
                          re.M | re.S)
    with_756 = [v for v, body in sections if "#756" in body]
    assert len(with_756) == 1, ("genau ein Versionsabschnitt mit #756 erwartet", with_756)
    fix_version = with_756[0]
    assert _ver(fix_version)[2] >= 1, ("keine Patch-Version", fix_version)

    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
    version = plugin.get("version")
    assert version and version != "4.37.0", version
    assert _ver(version) >= _ver(fix_version), (version, fix_version)
    if _ver(version) == _ver(fix_version):
        assert version == fix_version
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "**Version**: " + version in claude_md, \
        "CLAUDE.md-Versionszeile weicht von plugin.json ab"
