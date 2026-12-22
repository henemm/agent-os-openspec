"""Tests fuer Fix #1031: Fremder Workflow im Haupt-Ordner.

Spec: docs/specs/fix-1031-fremder-workflow-im-hauptordner.md (AC-1 bis AC-12).

Kernaussage: Im Haupt-Ordner (kein Worktree) bekommt jeder Workflow eine
Besitzerin (Zeiger je Sitzung `.claude/active_workflows/<key>.json`). Eine
fremde Sitzung loest den Workflow nicht mehr auf, die Besitzerin und ihre
Nachfolgerin (nach `/clear` oder `handoff --same --start`) weiterhin.

Isolation: jedes Szenario laeuft in einem eigenen tmp-Projekt (git init, kein
Worktree). Identitaetsvariablen (`CLAUDE_CODE_SESSION_ID`, `CLAUDE_PID`,
`HERDR_*`, `OPENSPEC_*` ausser den Schutzschaltern aus conftest,
`CLAUDE_PROJECT_DIR`) werden vor jedem Test entfernt und je Sitzung gezielt
gesetzt. herdr ist eine Attrappe (Shell-Skript, das seine Argumente
protokolliert), `gh` ist eine Attrappe, die immer scheitert. `start_session`
wird in-process durch einen Stub ersetzt. Alle Namen sind erfunden.

Positivkontrollen: Jeder "bekommt nichts"-Test prueft auch, dass die
Besitzerin denselben Workflow bekommt, damit ein kaputtes Fixture weder einen
falschen Erfolg noch einen falschen Fehlschlag erzeugt.
"""

from __future__ import annotations

import contextlib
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
PHASE_LISTENER = HOOKS_DIR / "phase_listener.py"
SESSION_BANNER = HOOKS_DIR / "session_banner.py"
sys.path.insert(0, str(HOOKS_DIR))

import herdr_bridge  # noqa: E402
import hook_utils  # noqa: E402
import workflow as wf_module  # noqa: E402

# Schutzschalter aus tests/conftest.py bleiben stehen; alle anderen OPENSPEC_* fallen weg.
_KEEP_OPENSPEC = ("OPENSPEC_ISSUE_CLAIM", "OPENSPEC_SIM_CLEANUP", "OPENSPEC_KAPAZITAET",
                  "OPENSPEC_DIRIGENT_MELDEN", "OPENSPEC_TEST_TIMEOUT_FACTOR")
_SCRUB_EXACT = ("CLAUDE_CODE_SESSION_ID", "CLAUDE_PID", "CLAUDE_PROJECT_DIR",
                "CLAUDE_PLUGIN_ROOT", "CLAUDE_CODE_REMOTE", "STUB_LOG")
_IDENT_VARS = ("CLAUDE_CODE_SESSION_ID", "CLAUDE_PID", "HERDR_ENV", "HERDR_PANE_ID",
               "HC_TERMINAL_ID", "OPENSPEC_KONTEXT_LEEREN",
               "HERDR_WORKSPACE_ID", "HERDR_BIN_PATH", "HERDR_SOCKET_PATH",
               "OPENSPEC_HANDOFF_PREV_PANE", "OPENSPEC_ACTIVE_WORKFLOW", "STUB_LOG")

WF_X = "fix-4242-demo-widget"
WF_Y = "feat-4243-demo-gadget"
NEXT_CMD = "/40-tdd-red"

STUB_SCRIPT = """#!/bin/bash
# herdr-Attrappe (#1031): protokolliert die Argumente, eine Zeile je Aufruf.
if [ -n "$STUB_LOG" ]; then
  fmt=''
  for _ in "$@"; do fmt+='%s\\0'; done
  printf "${fmt}\\n" "$@" >> "$STUB_LOG"
fi
# #1386: als `hc` kennt `get` kein Terminal (ein Aufraeum-Laeufer endet sofort)
if [ "$(basename "$0")" = hc ] && [ "$1" = get ]; then
  echo '{"error": {"kind": "not_found"}}' >&2; exit 3
fi
exit 0
"""

GH_FAKE = "#!/bin/sh\nexit 1\n"

# Arbeitsverzeichnis der simulierten Sitzung. Gewechselt wird nur innerhalb von
# `_session`, damit pytest Tracebacks relativ zum Repo meldet (keine tmp-Pfade).
_CWD: dict = {}


def _scrub(env: dict) -> dict:
    out = {}
    for k, v in env.items():
        if k in _SCRUB_EXACT or k.startswith(("HERDR_", "STUB_")):
            continue
        if k.startswith("OPENSPEC_") and k not in _KEEP_OPENSPEC:
            continue
        out[k] = v
    return out


@pytest.fixture(autouse=True)
def _isolated_env(monkeypatch, tmp_path):
    """Geerbte Identitaet entfernen; nie das echte .claude dieses Repos."""
    for k in list(os.environ):
        if k not in _scrub({k: os.environ[k]}):
            monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("OPENSPEC_ISSUE_CLAIM", "0")
    monkeypatch.setenv("HOME", str(tmp_path / "_home"))
    (tmp_path / "_home").mkdir(exist_ok=True)
    fake_bin = tmp_path / "_bin"
    fake_bin.mkdir(exist_ok=True)
    gh = fake_bin / "gh"
    gh.write_text(GH_FAKE)
    gh.chmod(gh.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}")
    _CWD.clear()
    _CWD["dir"] = tmp_path


@pytest.fixture
def live_pid():
    """Fabrik fuer PIDs lebender Hilfsprozesse (stehen fuer laufende Claude-Prozesse)."""
    procs = []

    def make() -> str:
        proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"],
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL)
        procs.append(proc)
        return str(proc.pid)

    yield make
    for proc in procs:
        proc.kill()
        proc.wait(timeout=5)


def _dead_pid() -> str:
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait(timeout=30)
    return str(proc.pid)


def _make_stub(base: Path) -> Path:
    """Attrappe als `hc` der neuen App (#1386: eine eigene Sitzung gibt es nur noch dort)."""
    stub = base / "hcbin" / "hc"
    stub.parent.mkdir(parents=True, exist_ok=True)
    stub.write_text(STUB_SCRIPT)
    stub.chmod(stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return stub


def _main_folder(base: Path) -> Path:
    """Haupt-Ordner: echtes git-Repo (`.git` ist ein Verzeichnis), kein Worktree."""
    base.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(base)], check=True, capture_output=True)
    (base / ".claude" / "workflows" / "_log").mkdir(parents=True, exist_ok=True)
    return base


def _bind(monkeypatch, root: Path, worktree: "Path | None" = None) -> None:
    """Aufloesung deterministisch auf root verankern (Stil wie
    tests/test_workflow_resolution_consolidation.py)."""
    monkeypatch.setattr(wf_module, "find_project_root", lambda: root)
    monkeypatch.setattr(hook_utils, "find_project_root", lambda: root)
    monkeypatch.setattr(hook_utils, "_find_worktree_root", lambda: worktree)
    monkeypatch.setattr(wf_module, "_worktree_root_if_any", lambda: worktree)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    _CWD["dir"] = worktree or root


def _write_workflow(root: Path, name: str, phase: str = "phase1_context") -> Path:
    path = root / ".claude" / "workflows" / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"name": name, "workflow_type": "feature",
                                "current_phase": phase, "phase_transitions": [],
                                "phase_log": []}))
    return path


def _ident(sid: "str | None", pid: "str | None", *,
           pane: "str | None" = None, prev: "str | None" = None,
           stub: "Path | None" = None, log: "Path | None" = None) -> dict:
    out = {}
    if sid:
        out["CLAUDE_CODE_SESSION_ID"] = sid
    if pid:
        out["CLAUDE_PID"] = pid
    if pane:
        out["HC_TERMINAL_ID"] = pane
        if stub is not None:
            out["PATH"] = str(stub.parent) + os.pathsep + os.environ.get("PATH", "")
            out["OPENSPEC_KONTEXT_LEEREN"] = "0"  # kein Selbst-Leeren (#1178) im Test
    if prev:
        out["OPENSPEC_HANDOFF_PREV_PANE"] = prev
    if log is not None:
        out["STUB_LOG"] = str(log)
    return out


@contextlib.contextmanager
def _session(ident: dict):
    """os.environ voruebergehend auf genau diese Sitzungsidentitaet stellen."""
    saved = dict(os.environ)
    prev_cwd = os.getcwd()
    for var in _IDENT_VARS:
        os.environ.pop(var, None)
    os.environ.update(ident)
    if _CWD.get("dir"):
        os.chdir(_CWD["dir"])
    try:
        yield
    finally:
        os.chdir(prev_cwd)
        os.environ.clear()
        os.environ.update(saved)


def _resolve(ident: dict) -> "tuple[str, str]":
    with _session(ident):
        return hook_utils.resolve_active_workflow()


def _start(root: Path, ident: dict, name: str, phase: str = "phase1_context") -> None:
    """Schreibweg von `workflow.py start` in-process: State anlegen, `_set_active`."""
    _write_workflow(root, name, phase)
    with _session(ident):
        wf_module._set_active(name)


def _register(root: Path, sid: str, pid: str, alive: bool = True) -> None:
    """Eintrag im Session-Register `.claude/session-locks/<sid>.json`."""
    locks = root / ".claude" / "session-locks"
    locks.mkdir(parents=True, exist_ok=True)
    now = time.time()
    seen = now if alive else now - 10 ** 7
    (locks / f"{sid}.json").write_text(json.dumps(
        {"session_id": sid, "pid": int(pid), "started_at": seen, "last_seen": seen,
         "cwd": str(root)}))


def _pointers_naming(root: Path, name: str) -> "list[Path]":
    folder = root / ".claude" / "active_workflows"
    found = []
    if not folder.is_dir():
        return found
    for path in sorted(folder.glob("*.json")):
        try:
            if json.loads(path.read_text()).get("name") == name:
                found.append(path)
        except Exception:
            continue
    return found


def _own_pointer(root: Path, ident: dict) -> Path:
    with _session(ident):
        key = hook_utils.auftrag_owner_key()
    assert key, "Fixture: Identitaet ohne Kennung"
    return root / ".claude" / "active_workflows" / f"{key}.json"


def _shared_file(root: Path) -> str:
    path = root / ".claude" / "active_workflow"
    return path.read_text().strip() if path.exists() else ""


# --------------------------------------------------------------------------
# AC-1: echte Hook-Prozesse, zwei Sitzungen im selben Haupt-Ordner
# --------------------------------------------------------------------------

def _proc_env(root: Path, ident: dict) -> dict:
    env = _scrub(dict(os.environ))
    env["CLAUDE_PROJECT_DIR"] = str(root)
    env["OPENSPEC_ISSUE_CLAIM"] = "0"
    env.update(ident)
    return env


def _run(argv, env, cwd, stdin: str = ""):
    res = subprocess.run(argv, input=stdin, capture_output=True, text=True, env=env,
                         cwd=str(cwd), timeout=60)
    assert "Traceback" not in res.stderr, _san(res.stderr, Path(cwd).parent)
    return res


def _calls(log: Path) -> list:
    if not log.exists():
        return []
    out = []
    for line in log.read_bytes().decode("utf-8", "replace").split("\n")[:-1]:
        if line:
            out.append([a for a in line.split("\0") if a != ""])
    return out


def _wait_calls(log: Path, pred, timeout: float = 8.0) -> list:
    deadline = time.monotonic() + timeout
    calls = _calls(log)
    while not pred(calls) and time.monotonic() < deadline:
        time.sleep(0.05)
        calls = _calls(log)
    return calls


def _san(text: str, base: Path) -> str:
    """tmp-Pfade aus Meldungen entfernen (Artefakte ohne absolute Pfade)."""
    for prefix in {str(base), os.path.realpath(base)}:
        text = text.replace(prefix, "<tmp>")
    return text


def _mentions(calls: list, needle: str) -> bool:
    return any(needle in arg for call in calls for arg in call)


def test_fremde_sitzung_bekommt_nichts_echte_hooks(tmp_path, live_pid):
    """AC-1: B bekommt weder Pflicht-Schritt noch Uebergabe-Datei, herdr nicht das Issue von A."""
    root = _main_folder(tmp_path / "haupt")
    stub = _make_stub(tmp_path)
    log_start, log_a, log_b = tmp_path / "log-start", tmp_path / "log-a", tmp_path / "log-b"
    pid_a, pid_b = live_pid(), live_pid()
    ident_a = _ident("sid-alpha", pid_a, pane="pane-alpha", stub=stub)
    ident_b = _ident("sid-beta", pid_b, pane="pane-beta", stub=stub)
    _register(root, "sid-alpha", pid_a)
    _register(root, "sid-beta", pid_b)

    res = _run([sys.executable, str(WORKFLOW_PY), "start", WF_X],
               _proc_env(root, {**ident_a, "STUB_LOG": str(log_start)}), root)
    assert res.returncode == 0, _san(res.stderr, tmp_path)
    marker = "Uebergabe-Marker-Alpha-1031"
    handoff = root / ".claude" / "workflows" / "_handoff" / f"{WF_X}.md"
    handoff.parent.mkdir(parents=True, exist_ok=True)
    handoff.write_text(f"# Uebergabe {WF_X}\n\n{marker}\n")

    # Sitzung B: frisch gestartet, settings.local.json hat A's Namen als Env eingefroren.
    env_b = _proc_env(root, {**ident_b, "STUB_LOG": str(log_b),
                             "OPENSPEC_ACTIVE_WORKFLOW": WF_X})
    banner_b = _run([sys.executable, str(SESSION_BANNER)], env_b, root, json.dumps(
        {"session_id": "sid-beta", "source": "startup", "cwd": str(root),
         "hook_event_name": "SessionStart"}))
    listener_b = _run([sys.executable, str(PHASE_LISTENER)], env_b, root, json.dumps(
        {"session_id": "sid-beta", "prompt": "Wie ist der Stand?", "cwd": str(root),
         "hook_event_name": "UserPromptSubmit"}))
    calls_b = _wait_calls(log_b, lambda c: len(c) >= 1)
    time.sleep(0.7)  # ueberzaehlige, detacht gestartete Aufrufe einsammeln
    calls_b = _calls(log_b)

    # Positivkontrolle: Sitzung A bekommt alles.
    env_a = _proc_env(root, {**ident_a, "STUB_LOG": str(log_a)})
    banner_a = _run([sys.executable, str(SESSION_BANNER)], env_a, root, json.dumps(
        {"session_id": "sid-alpha", "source": "startup", "cwd": str(root),
         "hook_event_name": "SessionStart"}))
    listener_a = _run([sys.executable, str(PHASE_LISTENER)], env_a, root, json.dumps(
        {"session_id": "sid-alpha", "prompt": "Wie ist der Stand?", "cwd": str(root),
         "hook_event_name": "UserPromptSubmit"}))
    calls_a = _wait_calls(log_a, lambda c: _mentions(c, "4242"))

    assert marker in banner_a.stdout, (
        f"Fixture: A bekommt die Uebergabe nicht: {_san(banner_a.stdout, tmp_path)!r}")
    assert "Pflicht-Schritt" in listener_a.stdout and WF_X in listener_a.stdout, (
        f"Fixture: A bekommt den Pflicht-Schritt nicht: {_san(listener_a.stdout, tmp_path)!r}")
    assert _mentions(calls_a, "4242"), (
        f"Fixture: herdr-Attrappe sah A's Issue nicht: {_san(str(calls_a), tmp_path)}")
    assert calls_b, "Fixture: herdr-Attrappe wurde fuer B gar nicht aufgerufen"

    assert marker not in banner_b.stdout and WF_X not in banner_b.stdout, (
        f"B bekommt A's Uebergabe-Datei: {_san(banner_b.stdout, tmp_path)!r}")
    assert "Pflicht-Schritt" not in listener_b.stdout and WF_X not in listener_b.stdout, (
        f"B bekommt A's Pflicht-Schritt: {_san(listener_b.stdout, tmp_path)!r}")
    assert not _mentions(calls_b, "4242"), (
        f"herdr-Attrappe bekam fuer B A's Issue: {_san(str(calls_b), tmp_path)}")


# --------------------------------------------------------------------------
# AC-2: fremder Name nur in settings.local.json bzw. nur in der Env
# --------------------------------------------------------------------------

def test_fremder_name_ueber_settings_und_env_wird_uebersprungen(monkeypatch, tmp_path,
                                                               live_pid):
    """AC-2: B bekommt ("", "none"), A behaelt X."""
    root = _main_folder(tmp_path / "haupt")
    _bind(monkeypatch, root)
    pid_a, pid_b = live_pid(), live_pid()
    ident_a = _ident("sid-alpha", pid_a)
    ident_b = _ident("sid-beta", pid_b)
    _register(root, "sid-alpha", pid_a)
    _register(root, "sid-beta", pid_b)
    _start(root, ident_a, WF_X)

    # Nur settings.local.json traegt X (gemeinsame Datei entfernt).
    (root / ".claude" / "active_workflow").unlink()
    settings = json.loads((root / ".claude" / "settings.local.json").read_text())
    assert settings["env"]["OPENSPEC_ACTIVE_WORKFLOW"] == WF_X, "Fixture: settings ohne X"
    assert _resolve(ident_a)[0] == WF_X, "Fixture: Besitzerin A loest X nicht auf"
    assert _resolve(ident_b) == ("", "none"), "B bekommt X ueber settings.local.json"

    # Nur die eingefrorene Env-Variable traegt X.
    (root / ".claude" / "settings.local.json").write_text("{}")
    assert _resolve({**ident_a, "OPENSPEC_ACTIVE_WORKFLOW": WF_X})[0] == WF_X
    assert _resolve({**ident_b, "OPENSPEC_ACTIVE_WORKFLOW": WF_X}) == ("", "none"), (
        "B bekommt X ueber die eingefrorene Env-Variable")


# --------------------------------------------------------------------------
# AC-3: zwei Workflows parallel
# --------------------------------------------------------------------------

def test_zwei_workflows_parallel_stoeren_sich_nicht(monkeypatch, tmp_path, live_pid):
    """AC-3: A erhaelt X, B erhaelt Y, keine nimmt der anderen den Workflow."""
    root = _main_folder(tmp_path / "haupt")
    _bind(monkeypatch, root)
    pid_a, pid_b = live_pid(), live_pid()
    ident_a = _ident("sid-alpha", pid_a)
    ident_b = _ident("sid-beta", pid_b)
    _register(root, "sid-alpha", pid_a)
    _register(root, "sid-beta", pid_b)

    _start(root, ident_a, WF_X)
    assert _resolve(ident_a)[0] == WF_X, "Fixture: A loest X nach Start nicht auf"
    _start(root, ident_b, WF_Y)

    assert _resolve(ident_b)[0] == WF_Y
    assert _resolve(ident_a)[0] == WF_X, "Start von Y durch B nimmt A den Workflow X"


# --------------------------------------------------------------------------
# AC-4: /clear (#1386: Kennung nur noch aus Sitzungs-Id und CLAUDE_PID)
# --------------------------------------------------------------------------

def test_clear_behaelt_workflow(monkeypatch, tmp_path, live_pid):
    """AC-4: Nachfolgerin nach /clear (gleicher CLAUDE_PID) behaelt X."""
    root = _main_folder(tmp_path / "p")
    _bind(monkeypatch, root)
    pid_a, pid_b = live_pid(), live_pid()
    ident_a = _ident("sid-alpha", pid_a)
    ident_a_clear = _ident("sid-alpha-nach-clear", pid_a)
    ident_b = _ident("sid-beta", pid_b)
    _register(root, "sid-alpha", pid_a)
    _register(root, "sid-beta", pid_b)
    _start(root, ident_a, WF_X)
    _register(root, "sid-alpha-nach-clear", pid_a)

    assert _resolve(ident_a_clear)[0] == WF_X, "Nachfolgerin verliert X"
    # Kontrolle: die Weitergabe kommt aus der Besitzerschaft, nicht aus fehlendem Schutz.
    assert _resolve(ident_b) == ("", "none"), "fremde Sitzung B bekommt X"


# --------------------------------------------------------------------------
# AC-5 bis AC-7: Uebergabe ueber den echten handoff-Code, start_session gestubbt
# --------------------------------------------------------------------------

def _handoff_setup(monkeypatch, tmp_path, live_pid):
    root = _main_folder(tmp_path / "haupt")
    _bind(monkeypatch, root)
    stub = _make_stub(tmp_path)
    log = tmp_path / "herdr-log"
    pid_a, pid_c, pid_s = live_pid(), live_pid(), live_pid()
    ident_a = _ident("sid-alpha", pid_a, pane="pane-alpha", stub=stub, log=log)
    ident_c = _ident("sid-gamma", pid_c, pane="pane-gamma", stub=stub, log=log)
    ident_s = _ident("sid-sigma", pid_s, pane="pane-sigma",
                     prev="pane-alpha", stub=stub, log=log)
    _register(root, "sid-alpha", pid_a)
    _register(root, "sid-gamma", pid_c)
    _start(root, ident_a, WF_X, phase="phase4_approved")
    monkeypatch.setattr(wf_module, "_worktree_toplevel", lambda: str(root))
    assert _resolve(ident_a)[0] == WF_X, "Fixture: A loest X nicht auf"
    return root, ident_a, ident_c, ident_s


def _read_state(root: Path, name: str) -> dict:
    return json.loads((root / ".claude" / "workflows" / f"{name}.json").read_text())


def test_handoff_same_start_gibt_weiter_auch_vor_befehlsende(monkeypatch, tmp_path,
                                                            live_pid):
    """AC-5: SessionStart der Nachfolgerin laeuft waehrend start_session; sie bekommt X."""
    root, ident_a, ident_c, ident_s = _handoff_setup(monkeypatch, tmp_path, live_pid)
    seen: dict = {}

    def fake_start(prompt, cwd, label=None, workspace=False, info=None, model=None,
                   track=True, handoff=True):
        seen["nachfolgerin"] = _resolve(ident_s)
        seen["fremd"] = _resolve(ident_c)
        if isinstance(info, dict):
            info["pane"] = "pane-sigma"
        return True, ""

    monkeypatch.setattr(herdr_bridge, "start_session", fake_start)
    with _session(ident_a):
        started, reason = wf_module._handoff_same_start(
            WF_X, _read_state(root, WF_X), NEXT_CMD, "Startauftrag (Test)")

    assert (started, reason) == ("yes", ""), "Fixture: start_session-Stub nicht erreicht"
    assert seen["nachfolgerin"][0] == WF_X, (
        f"Nachfolgerin bekommt X vor Befehlsende nicht: {seen['nachfolgerin']}")
    assert seen["fremd"] == ("", "none"), f"fremde Sitzung C bekommt X: {seen['fremd']}"
    assert _resolve(ident_s)[0] == WF_X, "Nachfolgerin verliert X nach Befehlsende"


def test_fehlstart_nimmt_vermerk_zurueck(monkeypatch, tmp_path, live_pid):
    """AC-6: Start scheitert -> Vermerk zurueck, PREV_PANE allein gibt X nicht weiter."""
    root, ident_a, ident_c, ident_s = _handoff_setup(monkeypatch, tmp_path, live_pid)
    seen: dict = {}

    def fake_start(prompt, cwd, label=None, workspace=False, info=None, model=None,
                   track=True, handoff=True):
        seen["waehrend"] = _resolve(ident_s)
        return False, "Attrappe: kein Start"

    monkeypatch.setattr(herdr_bridge, "start_session", fake_start)
    with _session(ident_a):
        started, _reason = wf_module._handoff_same_start(
            WF_X, _read_state(root, WF_X), NEXT_CMD, "Startauftrag (Test)")

    assert started == "no", "Fixture: Fehlstart nicht erreicht"
    assert seen["waehrend"][0] == WF_X, "Vermerk stand nicht vor dem Start"
    assert _resolve(ident_s) == ("", "none"), (
        "Nach Fehlstart bekommt eine Sitzung mit OPENSPEC_HANDOFF_PREV_PANE noch X")
    assert _resolve(ident_a)[0] == WF_X, "Besitzerin A verliert X durch den Fehlstart"


def test_normales_handoff_gibt_nicht_weiter(monkeypatch, tmp_path, live_pid, capsys):
    """AC-7: `handoff --start` fuer ein anderes Issue setzt keinen Weitergabe-Vermerk."""
    root, ident_a, _ident_c, ident_s = _handoff_setup(monkeypatch, tmp_path, live_pid)
    auftrag = {"issues": [{"n": 4243, "status": "open"}], "autark": True}
    monkeypatch.setattr(wf_module, "handoff_route", lambda: ("herdr", 4243, auftrag))
    monkeypatch.setattr(wf_module, "_handoff_try_remote", lambda *a, **k: (False, ""))
    monkeypatch.setattr(wf_module, "_handoff_mark", lambda *a, **k: None)
    seen: dict = {}

    def fake_start(prompt, cwd, label=None, workspace=False, info=None, model=None,
                   track=True, handoff=True):
        seen["neu"] = _resolve(ident_s)
        seen["besitzerin"] = _resolve(ident_a)
        return True, ""

    monkeypatch.setattr(herdr_bridge, "start_session", fake_start)
    with _session(ident_a):
        wf_module.cmd_handoff(["--start"])
    out = capsys.readouterr().out  # Startauftrag nennt absolute Hook-Pfade: nicht ins Artefakt
    assert "STARTED=yes" in out, "Fixture: handoff --start lief nicht bis zum Start"

    assert "neu" in seen, "Fixture: start_session-Stub nicht erreicht"
    assert seen["besitzerin"][0] == WF_X, "Fixture: Besitzerin A loest X nicht auf"
    assert seen["neu"] == ("", "none"), (
        f"neue Sitzung (nur PREV_PANE) bekommt X der Vorgaengerin: {seen['neu']}")
    assert _resolve(ident_s) == ("", "none")


# --------------------------------------------------------------------------
# AC-8: Abschluss/Abbruch raeumt nur eigene Zeiger
# --------------------------------------------------------------------------

def test_abschluss_laesst_fremden_zeiger_und_hinterlaesst_keine_waisen(monkeypatch, tmp_path,
                                                                     live_pid):
    """AC-8: B behaelt Y; kein Zeiger auf X bleibt; gemeinsamer Zeiger nur bei Namen X weg."""
    def setup(label: str, x_last: bool):
        root = _main_folder(tmp_path / label)
        _bind(monkeypatch, root)
        pid_a, pid_b = live_pid(), live_pid()
        ident_a, ident_b = _ident("sid-alpha", pid_a), _ident("sid-beta", pid_b)
        _register(root, "sid-alpha", pid_a)
        _register(root, "sid-beta", pid_b)
        order = [(ident_b, WF_Y), (ident_a, WF_X)] if x_last else \
            [(ident_a, WF_X), (ident_b, WF_Y)]
        for ident, name in order:
            _start(root, ident, name)
        return root, ident_a, ident_b

    # complete, gemeinsamer Zeiger traegt X -> wird geloescht
    root, ident_a, ident_b = setup("complete", x_last=True)
    assert _shared_file(root) == WF_X, "Fixture: gemeinsamer Zeiger traegt nicht X"
    with _session(ident_a):
        wf_module._finalize_archive(_read_state(root, WF_X), WF_X)
    assert _resolve(ident_b)[0] == WF_Y, "complete von X nimmt B den Workflow Y"
    assert _shared_file(root) != WF_X, "gemeinsamer Zeiger zeigt nach complete noch auf X"
    assert _pointers_naming(root, WF_X) == [], "Zeiger auf archivierten Namen X bleibt"

    # abandon, gemeinsamer Zeiger traegt Y -> bleibt stehen
    root, ident_a, ident_b = setup("abandon", x_last=False)
    assert _shared_file(root) == WF_Y, "Fixture: gemeinsamer Zeiger traegt nicht Y"
    with _session(ident_a):
        wf_module._release_and_archive(_read_state(root, WF_X), WF_X)
    assert _shared_file(root) == WF_Y, "abandon von X loescht den gemeinsamen Zeiger auf Y"
    assert _resolve(ident_b)[0] == WF_Y, "abandon von X nimmt B den Workflow Y"
    assert _pointers_naming(root, WF_X) == [], "Zeiger auf archivierten Namen X bleibt"

    # clear_active=False: Zeiger auf X verschwinden trotzdem
    root, ident_a, ident_b = setup("ohne-clear", x_last=False)
    assert _pointers_naming(root, WF_X), "Fixture: kein Zeiger je Sitzung auf X angelegt"
    with _session(ident_a):
        wf_module._finalize_archive(_read_state(root, WF_X), WF_X, clear_active=False)
    assert _pointers_naming(root, WF_X) == [], "clear_active=False laesst Zeiger auf X zurueck"
    assert _resolve(ident_b)[0] == WF_Y


# --------------------------------------------------------------------------
# AC-9: resume/switch machen zur Besitzerin
# --------------------------------------------------------------------------

def test_resume_und_switch_machen_zur_besitzerin(monkeypatch, tmp_path, live_pid, capsys):
    """AC-9: Nach `switch X` bzw. `resume X` loest die Sitzung X auf und besitzt einen Zeiger."""
    root = _main_folder(tmp_path / "haupt")
    _bind(monkeypatch, root)
    pid_a, pid_b, pid_c = live_pid(), live_pid(), live_pid()
    ident_a = _ident("sid-alpha", pid_a)
    ident_b = _ident("sid-beta", pid_b)
    ident_c = _ident("sid-gamma", pid_c)
    for sid, pid in (("sid-alpha", pid_a), ("sid-beta", pid_b), ("sid-gamma", pid_c)):
        _register(root, sid, pid)
    _start(root, ident_a, WF_X)
    assert _resolve(ident_a)[0] == WF_X, "Fixture: A loest X nicht auf"

    assert _resolve(ident_b) == ("", "none"), "Vor switch: B (nicht Besitzerin) bekommt X"
    with _session(ident_b):
        wf_module.cmd_switch([WF_X])
    assert _resolve(ident_b)[0] == WF_X, "Nach switch loest B X nicht auf"
    pointer_b = _own_pointer(root, ident_b)
    assert pointer_b.is_file() and json.loads(pointer_b.read_text()).get("name") == WF_X, (
        "switch macht B nicht zur Besitzerin (kein eigener Zeiger)")

    assert _resolve(ident_c) == ("", "none"), "Vor resume: C (nicht Besitzerin) bekommt X"
    with _session(ident_c):
        wf_module.cmd_resume([WF_X])
    capsys.readouterr()
    assert _resolve(ident_c)[0] == WF_X, "Nach resume loest C X nicht auf"
    pointer_c = _own_pointer(root, ident_c)
    assert pointer_c.is_file() and json.loads(pointer_c.read_text()).get("name") == WF_X, (
        "resume macht C nicht zur Besitzerin (kein eigener Zeiger)")


# --------------------------------------------------------------------------
# AC-10: Neustart ohne herdr bei anderer lebender Sitzung
# --------------------------------------------------------------------------

def test_neustart_ohne_herdr_mit_lebender_anderer_sitzung_braucht_resume(monkeypatch, tmp_path,
                                                                        live_pid, capsys):
    """AC-10: neue Sitzungs- und Prozess-ID, andere Sitzung lebt -> nichts; nach resume X."""
    root = _main_folder(tmp_path / "haupt")
    _bind(monkeypatch, root)
    pid_old = _dead_pid()
    pid_new, pid_c = live_pid(), live_pid()
    ident_old = _ident("sid-alpha", pid_old)
    ident_new = _ident("sid-alpha-neustart", pid_new)
    _register(root, "sid-alpha", pid_old, alive=False)
    _register(root, "sid-gamma", pid_c)
    _register(root, "sid-alpha-neustart", pid_new)
    _start(root, ident_old, WF_X)
    assert _resolve(ident_old)[0] == WF_X, "Fixture: alte Sitzung loest X nicht auf"

    assert _resolve(ident_new) == ("", "none"), (
        "Neustart bekommt X automatisch, obwohl eine andere Sitzung lebt")
    with _session(ident_new):
        wf_module.cmd_resume([WF_X])
    capsys.readouterr()
    assert _resolve(ident_new)[0] == WF_X, "Nach resume bekommt der Neustart X nicht"


# --------------------------------------------------------------------------
# AC-11: Altbestand, Sitzung ohne Kennung, Einzelsitzung wie bisher
# --------------------------------------------------------------------------

def test_altbestand_ohne_kennung_und_einzelsitzung_wie_bisher(monkeypatch, tmp_path, live_pid):
    """AC-11: Kette Datei, settings, env wie vor dem Fix."""
    pid_a, pid_c = live_pid(), live_pid()
    ident_a = _ident("sid-alpha", pid_a)

    # Altbestand ohne Besitzer: gemeinsame Datei, auch neben einer anderen lebenden Sitzung.
    root = _main_folder(tmp_path / "alt-datei")
    _bind(monkeypatch, root)
    _write_workflow(root, WF_X)
    (root / ".claude" / "active_workflow").write_text(WF_X)
    _register(root, "sid-gamma", pid_c)
    assert _resolve(ident_a) == (WF_X, "file")

    # Altbestand nur in settings.local.json.
    root = _main_folder(tmp_path / "alt-settings")
    _bind(monkeypatch, root)
    _write_workflow(root, WF_X)
    (root / ".claude" / "settings.local.json").write_text(
        json.dumps({"env": {"OPENSPEC_ACTIVE_WORKFLOW": WF_X}}))
    assert _resolve(ident_a) == (WF_X, "settings")

    # `export`-Weg: nur die Env-Variable, ohne Besitzer.
    root = _main_folder(tmp_path / "alt-env")
    _bind(monkeypatch, root)
    _write_workflow(root, WF_X)
    assert _resolve({**ident_a, "OPENSPEC_ACTIVE_WORKFLOW": WF_X}) == (WF_X, "env")

    # Sitzung ohne Kennung: unveraendert die Kette, auch wenn X eine Besitzerin hat.
    root = _main_folder(tmp_path / "ohne-kennung")
    _bind(monkeypatch, root)
    _register(root, "sid-alpha", pid_a)
    _start(root, ident_a, WF_X)
    assert _resolve({}) == (WF_X, "file")

    # Einzelsitzungs-Projekt: Besitzer tot, keine andere lebende Sitzung -> gilt.
    root = _main_folder(tmp_path / "einzel")
    _bind(monkeypatch, root)
    pid_old = _dead_pid()
    _register(root, "sid-alpha", pid_old, alive=False)
    _start(root, _ident("sid-alpha", pid_old), WF_X)
    pid_new = live_pid()
    _register(root, "sid-alpha-neustart", pid_new)
    assert _resolve(_ident("sid-alpha-neustart", pid_new))[0] == WF_X


# --------------------------------------------------------------------------
# AC-12: Worktree-Aufloesung (#58) unveraendert
# --------------------------------------------------------------------------

def test_worktree_aufloesung_unveraendert(monkeypatch, tmp_path, live_pid):
    """AC-12: Arbeitskopie: nur worktree-lokale Quellen, Env nicht, Haupt-Zeiger nicht."""
    main = _main_folder(tmp_path / "haupt")
    wt = tmp_path / "arbeitskopie"
    (wt / ".claude").mkdir(parents=True)
    (wt / ".git").write_text("gitdir: /nirgendwo\n")
    pid_a = live_pid()
    ident_a = _ident("sid-alpha", pid_a)
    _register(main, "sid-alpha", pid_a)

    # A legt im Haupt-Ordner X an (eigener Zeiger dort), dann Arbeitskopie-Sitzung.
    _bind(monkeypatch, main)
    _start(main, ident_a, WF_X)
    _write_workflow(main, WF_Y)
    _bind(monkeypatch, main, worktree=wt)

    assert _resolve({**ident_a, "OPENSPEC_ACTIVE_WORKFLOW": WF_X}) == ("", "none"), (
        "Arbeitskopie nutzt Env oder Haupt-Ordner-Zeiger")
    (wt / ".claude" / "settings.local.json").write_text(
        json.dumps({"env": {"OPENSPEC_ACTIVE_WORKFLOW": WF_Y}}))
    assert _resolve({**ident_a, "OPENSPEC_ACTIVE_WORKFLOW": WF_X}) == (WF_Y, "settings")
    (wt / ".claude" / "active_workflow").write_text(WF_Y)
    assert _resolve({**ident_a, "OPENSPEC_ACTIVE_WORKFLOW": WF_X}) == (WF_Y, "file")


# --------------------------------------------------------------------------
# Befunde der Gegenpruefung (F001 bis F004)
# --------------------------------------------------------------------------

def test_f001_abschluss_durch_fremde_sitzung_raeumt_gemeinsame_ablagen(monkeypatch, tmp_path,
                                                                     live_pid):
    """F001 (AC-8): clear_active=False durch eine Nicht-Besitzerin laesst keinen
    besitzerlosen gemeinsamen Zeiger auf den archivierten Namen zurueck."""
    root = _main_folder(tmp_path / "haupt")
    _bind(monkeypatch, root)
    pid_a, pid_b = live_pid(), live_pid()
    ident_a, ident_b = _ident("sid-alpha", pid_a), _ident("sid-beta", pid_b)
    _register(root, "sid-alpha", pid_a)
    _register(root, "sid-beta", pid_b)
    _start(root, ident_a, WF_X, phase="phase8_complete")
    assert _shared_file(root) == WF_X, "Fixture: gemeinsamer Zeiger traegt nicht X"
    with _session(ident_b):
        wf_module._finalize_archive(_read_state(root, WF_X), WF_X, clear_active=False)
    assert _pointers_naming(root, WF_X) == []
    assert _shared_file(root) != WF_X, "gemeinsamer Zeiger bleibt besitzerlos auf X"
    settings = json.loads((root / ".claude" / "settings.local.json").read_text())
    assert (settings.get("env") or {}).get("OPENSPEC_ACTIVE_WORKFLOW") != WF_X, (
        "settings.local.json behaelt den archivierten Namen X")
    assert _resolve(_ident("sid-gamma", live_pid())) == ("", "none")


def test_f002_clear_ohne_herdr_mehrfach_nur_ein_zeiger_je_prozess(monkeypatch, tmp_path,
                                                                 live_pid):
    """F002: ohne herdr start X, /clear, start Y, /clear -> Nachfolgerin bekommt Y."""
    root = _main_folder(tmp_path / "haupt")
    _bind(monkeypatch, root)
    pid = live_pid()
    for sid in ("sid-eins", "sid-zwei", "sid-drei"):
        _register(root, sid, pid)
    _start(root, _ident("sid-eins", pid), WF_X)
    _start(root, _ident("sid-zwei", pid), WF_Y)
    assert _pointers_naming(root, WF_X) == [], "alter Zeiger desselben Prozesses bleibt stehen"
    assert _resolve(_ident("sid-drei", pid))[0] == WF_Y


def test_f003_abbruch_waehrend_start_laesst_keinen_vermerk(monkeypatch, tmp_path, live_pid):
    """F003: Ausnahme in start_session -> kein Vermerk, Wiederholung startet erneut;
    ein liegengebliebener vorlaeufiger Vermerk (SIGKILL) verfaellt."""
    root, ident_a, _ident_c, ident_s = _handoff_setup(monkeypatch, tmp_path, live_pid)

    def boom(*a, **k):
        raise KeyboardInterrupt

    monkeypatch.setattr(herdr_bridge, "start_session", boom)
    with _session(ident_a), pytest.raises(KeyboardInterrupt):
        wf_module._handoff_same_start(WF_X, _read_state(root, WF_X), NEXT_CMD, "Auftrag")
    assert _resolve(ident_s) == ("", "none"), "Vermerk bleibt nach Abbruch stehen"
    assert "pane-alpha" not in (_read_state(root, WF_X).get("handed_over_panes") or [])

    monkeypatch.setattr(herdr_bridge, "start_session", lambda *a, **k: (True, ""))
    with _session(ident_a):
        started, _r = wf_module._handoff_same_start(
            WF_X, _read_state(root, WF_X), NEXT_CMD, "Auftrag")
    assert started == "yes", "Wiederholung nach Abbruch meldet nicht yes"

    state_path = root / ".claude" / "workflows" / f"{WF_X}.json"
    state = _read_state(root, WF_X)
    state["handed_over_panes"] = []
    state["handover_pending"] = {"pane": "pane-alpha", "at": time.time() - 10 ** 5}
    state_path.write_text(json.dumps(state))
    assert _resolve(ident_s) == ("", "none"), "veralteter vorlaeufiger Vermerk gilt noch"


def test_f004_zeigerordner_vom_git_ausgeschlossen(monkeypatch, tmp_path, live_pid):
    """F004: Zeigerordner traegt eine eigene .gitignore; das Repo ignoriert ihn."""
    root = _main_folder(tmp_path / "haupt")
    _bind(monkeypatch, root)
    _start(root, _ident("sid-alpha", live_pid()), WF_X)
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"],
                            cwd=str(root), capture_output=True, text=True, check=True).stdout
    assert "active_workflows" not in status, "Zeigerordner taucht im git status auf"
    assert ".claude/active_workflows/" in (REPO_ROOT / ".gitignore").read_text().splitlines()
