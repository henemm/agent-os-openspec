"""Übergabe über Rechner: die Vorgängerin auf dem Quell-Rechner schließt sich selbst (Issue #766).

Spec: docs/specs/feat-766-vorgaengerin-rechner.md (AC-1 bis AC-13; AC-14 liegt in
tests/test_handoff_ort_585.py).

Schnittstellen (Spec, Implementation Details):
- `herdr_bridge.start_session_remote(..., info=None)` füllt bei Erfolg `info["pane"]`
  und `info["workspace"]`.
- `herdr_bridge.start_self_cleanup(machine, successor) -> bool`: abgelöster Runner
  `herdr_bridge.py handoff-cleanup-self --machine <m> --successor <neu>`
  (`start_new_session=True`), wirft nie, stumm.
- `workflow.py handoff --start` im Fernweg: `STARTED=yes`, direkt danach `CLEANUP=self|no`,
  dann `FOOTER=` mit ⏳; lokal, `--same`, anderer Weg: keine `CLEANUP=`-Zeile.
- Runner `herdr_bridge.py handoff-cleanup-self --machine <m> --successor <neu>
  [--timeout-ms N] [--grace S]`: Sperre `_hc_lock(<eigene Pane>)`, `_hc_settled`,
  `_hc_handed_over`, `--machine <m> pane get <neu>`, dann eigenen Arbeitsbereich
  (sonst Tab, sonst Pane) schließen. Immer Exit 0, stumm, Log `.claude/herdr_plan_pane.log`.
- `workflow._handoff_queue_add`: nur der Hook-Pfad bleibt bei `~/` unquotiert (F001).

Kein Netz: `herdr` ist ein Fake-Binary, das jeden Aufruf (inkl. `--machine`) als JSON-Zeile
protokolliert. Der Runner-Start wird über ein protokollierendes `subprocess.Popen` geprüft.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    HOOKS_DIR, PANE, REPO_ROOT, _env, _kv, _parse, _project,
)
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
from test_feat_696_handoff_same import _full_env, _wf_project  # noqa: E402
import test_handoff_ort_585 as t585  # noqa: E402

MACHINE = "iMac"
SUCC = t585.REMOTE_PANE  # neue Pane auf dem Zielrechner
OWN_WS = "w9"
OWN_TAB = "w9:t1"
OTHER_TAB = "w9:t2"
PLAN = "pane-plan-own"
FOREIGN_PLAN = "pane-plan-foreign"
OTHER = "pane-other-session"
SHELL = "pane-shell"
WAIT = "⏳ Läuft noch: Claude startet #548 aus deinem Auftrag. Du musst nichts tun."
YOU = "❗ Du: /60-validate — Tests rot"
DONE = "✅ Erledigt: #547 ausgeliefert."
VALID_MARK = {"issue": 548, "mode": "herdr", "at": "2026-12-06T10:00:00Z"}

RUNNER_TIMEOUT = 90  # Subprozess-Zeitlimit, damit kein Test hängt

FAKE_HERDR = """#!{py}
import json, os, sys, time
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
if os.environ.get("FAKE_HANG"):
    time.sleep(float(os.environ["FAKE_HANG"]))
if os.environ.get("FAKE_CRASH"):
    sys.stdout.write("kaputt{{")
    sys.exit(3)
remote = args[:1] == ["--machine"]
kind = args[2:4] if remote else args[:2]
rest = args[4:] if remote else args[2:]
def code(name):
    return int(os.environ.get(name, "0"))
if remote:
    if kind == ["pane", "get"]:
        time.sleep(float(os.environ.get("FAKE_R_GET_SLEEP", "0")))
        out = os.environ.get("FAKE_R_GET_OUT")
        print(out if out is not None else json.dumps(
            {{"result": {{"pane": {{"pane_id": rest[0] if rest else ""}}}}}}))
        sys.exit(code("FAKE_R_GET_EXIT"))
    sys.exit(0)
if kind == ["agent", "wait"]:
    sys.exit(code("FAKE_WAIT_EXIT"))
if kind == ["pane", "get"]:
    pid = rest[0] if rest else ""
    pane = {{"pane_id": pid, "tab_id": "{own_tab}", "workspace_id": "{own_ws}",
            "agent": "claude", "agent_status": os.environ.get("FAKE_STATUS", "idle")}}
    print(json.dumps({{"result": {{"pane": pane}}}}))
    sys.exit(0)
if kind == ["pane", "read"]:
    sys.stdout.write(os.environ.get("FAKE_SCREEN", ""))
    sys.exit(0)
if kind == ["pane", "list"]:
    ws = args[args.index("--workspace") + 1] if "--workspace" in args else None
    by_ws = json.loads(os.environ.get("FAKE_PANES_BY_WS") or "{{}}")
    panes = by_ws.get(ws, []) if ws is not None else [p for v in by_ws.values() for p in v]
    print(json.dumps({{"result": {{"panes": panes}}}}))
    sys.exit(code("FAKE_LIST_EXIT"))
if kind == ["workspace", "close"]:
    sys.exit(code("FAKE_WSCLOSE_EXIT"))
if kind in (["tab", "close"], ["pane", "close"]):
    sys.exit(0)
sys.exit(0)
"""

# Unterprozess-Lauf von workflow.py mit protokollierendem Popen (nur für den
# Runner `handoff-cleanup-self`; alle anderen Prozesse laufen echt).
POPEN_RUN = """
import json, os, runpy, subprocess, sys
sys.platform = {plat!r}
sys.path.insert(0, {hooks!r})
_real = subprocess.Popen
class _Rec:
    def __init__(self, args, *a, **kw):
        argv = [str(x) for x in (args if isinstance(args, (list, tuple)) else [args])]
        if "handoff-cleanup-self" in argv:
            with open({log!r}, "a") as fh:
                fh.write(json.dumps({{"argv": argv,
                                      "start_new_session": kw.get("start_new_session"),
                                      "stdout": repr(kw.get("stdout")),
                                      "stderr": repr(kw.get("stderr"))}}) + "\\n")
            if os.environ.get("POPEN_RAISE"):
                raise OSError("kein Start")
            self._p = _real([sys.executable, "-c", ""])
        else:
            self._p = _real(args, *a, **kw)
    def __getattr__(self, name):
        return getattr(self._p, name)
    def __enter__(self):
        return self._p.__enter__()
    def __exit__(self, *exc):
        return self._p.__exit__(*exc)
subprocess.Popen = _Rec
sys.argv = [{wf!r}] + {args!r}
runpy.run_path({wf!r}, run_name="__main__")
"""


# --- Helpers ---------------------------------------------------------------

def _popen_log(root: Path) -> Path:
    return root / "popen.log"


def _runner_starts(root: Path) -> list:
    log = _popen_log(root)
    return [json.loads(l) for l in log.read_text().splitlines() if l.strip()] if log.exists() else []


def _run_wf(proj: Path, root: Path, env: dict, *args: str, plat: str = "linux"):
    hooks = proj / ".claude" / "hooks"
    wf = str(hooks / "workflow.py")
    code = POPEN_RUN.format(plat=plat, hooks=str(hooks), wf=wf, args=list(args),
                            log=str(_popen_log(root)))
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          env=env, cwd=str(proj), timeout=60)


def _lines(stdout: str) -> list:
    return _parse(stdout)[0]


def _fake(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    exe = root / "herdr-fake-766"
    exe.write_text(FAKE_HERDR.format(py=sys.executable, own_ws=OWN_WS, own_tab=OWN_TAB))
    exe.chmod(0o755)
    return exe


def _entry(pid: str, tab: str, ws: str = OWN_WS, *, owner: str = "", label: str = "",
           agent: str = "") -> dict:
    entry = {"pane_id": pid, "tab_id": tab, "workspace_id": ws, "label": label,
             "tokens": {"owner": owner, "workflow": "feat-547-x", "version": "4.43.1"}
             if owner else {}}
    if agent:
        entry["agent"] = agent
    return entry


def _world(*extra) -> str:
    """Eigener Arbeitsbereich: eigene Pane + eigenes Plan-Pane im eigenen Tab (+ extra)."""
    return json.dumps({OWN_WS: [_entry(PANE, OWN_TAB, agent="claude"),
                                _entry(PLAN, OWN_TAB, owner=PANE, label="Workflow"),
                                *extra]})


def _rproj(tmp_path: Path, name: str, **kw) -> "tuple[Path, Path]":
    proj = _project(tmp_path / name, auftrag=False, **kw)
    herdr = _fake(tmp_path / name)
    return proj, herdr


def _renv(proj: Path, herdr: Path, **extra) -> dict:
    env = _env(proj, herdr=herdr, HERDR_WORKSPACE_ID=OWN_WS)
    env["FAKE_PANES_BY_WS"] = _world()
    env["FAKE_SCREEN"] = f"Übergeben.\n\n{WAIT}\n"
    env.update(extra)
    return env


def _self_runner(proj: Path, env: dict, *extra: str, machine: "str | None" = MACHINE,
                 successor: "str | None" = SUCC, timeout_ms: str = "3000",
                 timeout: float = RUNNER_TIMEOUT):
    argv = [sys.executable, str(proj / ".claude" / "hooks" / "herdr_bridge.py"),
            "handoff-cleanup-self"]
    if machine is not None:
        argv += ["--machine", machine]
    if successor is not None:
        argv += ["--successor", successor]
    argv += ["--timeout-ms", timeout_ms, "--grace", "0", *extra]
    return subprocess.run(argv, capture_output=True, text=True, env=env, cwd=str(proj),
                          timeout=timeout)


def _calls(proj: Path) -> list:
    log = proj.parent / "herdr.log"
    return [json.loads(l) for l in log.read_text().splitlines() if l.strip()] if log.exists() else []


def _local_of(calls: list, kind: str) -> list:
    return [c for c in calls if c[:1] != ["--machine"] and " ".join(c[:2]) == kind]


def _remote_gets(calls: list) -> list:
    return [c for c in calls if c[:1] == ["--machine"] and c[2:4] == ["pane", "get"]]


def _closes(proj: Path) -> list:
    calls = _calls(proj)
    return (_local_of(calls, "workspace close") + _local_of(calls, "tab close")
            + _local_of(calls, "pane close"))


def _ok_silent(res, label="") -> None:
    assert res.returncode == 0, (label, res.returncode, res.stdout, res.stderr)
    assert res.stdout == "" and res.stderr == "", (label, res.stdout, res.stderr)


def _log_lines(proj: Path) -> list:
    path = proj / ".claude" / "herdr_plan_pane.log"
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def _own_auftrag(proj: Path) -> Path:
    return proj / ".claude" / "auftrag" / f"herdr-{OWN_WS}.json"


def _write_own_auftrag(proj: Path, mark) -> Path:
    path = _own_auftrag(proj)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"issues": [{"n": 547, "status": "done"}, {"n": 548, "status": "open"}],
            "autark": True, "note": "", "created": "2026-12-06T10:00:00Z",
            "updated": "2026-12-06T10:00:00Z"}
    if mark is not None:
        data["handoff"] = mark
    path.write_text(json.dumps(data))
    return path


def _lock_file(proj: Path, pane: str = PANE) -> Path:
    return proj / ".claude" / f"herdr_handoff_cleanup_{pane}.lock"


def _bridge():
    sys.path.insert(0, str(HOOKS_DIR))
    import herdr_bridge  # noqa: PLC0415
    return herdr_bridge


# --- AC-1 -------------------------------------------------------------------

@pytest.mark.parametrize("fail", [None, "FAKE_R_RUN_EXIT", "FAKE_R_GET_EXIT"])
def test_remote_start_fills_info_only_on_success(tmp_path, monkeypatch, fail):
    """AC-1: Erfolg füllt info (pane/workspace); Misserfolg lässt info leer; ohne info wie bisher."""
    extra = {fail: "1"} if fail else {}
    bridge = t585._bridge_env(tmp_path, monkeypatch, **extra)
    info = {}
    ok, reason = bridge.start_session_remote("Bitte #9", t585.IMAC_DIR, "#9 Titel", MACHINE,
                                             info=info)
    if fail is None:
        assert ok is True, reason
        assert info == {"pane": SUCC, "workspace": t585.REMOTE_WS}, info
        ok2, _ = bridge.start_session_remote("Bitte #9", t585.IMAC_DIR, "#9 Titel", MACHINE)
        assert ok2 is True
    else:
        assert ok is False, reason
        assert info == {}, info


# --- AC-2 -------------------------------------------------------------------

def test_handoff_remote_success_starts_self_cleanup(tmp_path):
    """AC-2: Fernstart gelingt -> genau ein abgelöster Runner, STARTED=yes, CLEANUP=self, FOOTER ⏳."""
    root, proj, env, _ = t585._setup(tmp_path)
    res = _run_wf(proj, root, env, "handoff", "--start")
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines = _lines(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert t585._local(t585._calls(root)) == [], "Fernstart erwartet"
    i = lines.index("STARTED=yes")
    assert lines[i + 1] == "CLEANUP=self", lines
    footer = [l for l in lines if l.startswith("FOOTER=")]
    assert len(footer) == 1 and "⏳" in footer[0], lines
    assert lines.index(footer[0]) > i + 1, lines

    starts = _runner_starts(root)
    assert len(starts) == 1, starts
    argv = starts[0]["argv"]
    assert argv[1].endswith("herdr_bridge.py"), argv
    assert argv[2:] == ["handoff-cleanup-self", "--machine", MACHINE, "--successor", SUCC], argv
    assert starts[0]["start_new_session"] is True, starts


# --- AC-3 -------------------------------------------------------------------

def test_no_self_cleanup_on_local_or_same(tmp_path):
    """AC-3: lokaler Rückfall, anderer Weg, --same -> kein Runner, keine CLEANUP-Zeile.
    Kontrollfall: erfolgreicher Fernstart zeigt CLEANUP=self (Mitschnitt funktioniert)."""
    # Kontrolle: Fernweg erfolgreich
    root, proj, env, _ = t585._setup(tmp_path / "control")
    res = _run_wf(proj, root, env, "handoff", "--start")
    assert _kv(_lines(res.stdout), "CLEANUP") == "self", (res.stdout, res.stderr)
    assert len(_runner_starts(root)) == 1

    # Fernstart scheitert, lokaler Start gelingt
    root, proj, env, _ = t585._setup(tmp_path / "local", FAKE_R_RUN_EXIT="1")
    res = _run_wf(proj, root, env, "handoff", "--start")
    lines = _lines(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert t585._local(t585._calls(root)), "lokaler Start erwartet"
    assert not [l for l in lines if l.startswith("CLEANUP=")], lines
    assert any(l.startswith("FOOTER=") and "⏳" in l for l in lines), lines
    assert _runner_starts(root) == []

    # Weg nicht herdr (kein Pane -> inline)
    root, proj, env, _ = t585._setup(tmp_path / "inline")
    for key in ("HERDR_ENV", "HERDR_PANE_ID"):
        env.pop(key, None)
    res = _run_wf(proj, root, env, "handoff", "--start")
    lines = _lines(res.stdout)
    assert _kv(lines, "HANDOFF") != "herdr", lines
    assert not [l for l in lines if l.startswith("CLEANUP=")], lines
    assert _runner_starts(root) == []

    # --same --start
    root = tmp_path / "same"
    root.mkdir()
    starter, _ = t585._starter(root)
    proj = _wf_project(root, config=t585._cfg(starter))
    herdr = t585._fake(root)
    env = _full_env(proj, herdr)
    env["STUB_OUT"] = f"ZIEL=iMac\\nORDNER={t585.IMAC_DIR}\\n"
    res = _run_wf(proj, root, env, "handoff", "--same", "--start")
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert "CLEANUP=" not in res.stdout, res.stdout
    assert _runner_starts(root) == []


# --- AC-4 -------------------------------------------------------------------

def test_start_self_cleanup_never_raises_cleanup_no(tmp_path, monkeypatch, capsys):
    """AC-4: ungültige Eingaben, kein herdr, werfendes Popen -> False, still, kein Prozess;
    cmd_handoff meldet dann CLEANUP=no bei STARTED=yes."""
    bridge = _bridge()
    herdr = _fake(tmp_path)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.setenv("HERDR_ENV", "1")
    monkeypatch.setenv("HERDR_PANE_ID", PANE)
    monkeypatch.setenv("HERDR_BIN_PATH", str(herdr))
    started = []
    real = subprocess.Popen

    def rec(args, *a, **kw):
        argv = [str(x) for x in args] if isinstance(args, (list, tuple)) else [str(args)]
        if "handoff-cleanup-self" in argv:
            started.append((argv, kw))
            if os.environ.get("POPEN_RAISE"):
                raise OSError("kein Start")
            return real([sys.executable, "-c", ""])
        return real(args, *a, **kw)

    monkeypatch.setattr(subprocess, "Popen", rec)

    for machine, succ in [("i Mac", SUCC), ("iMac;rm", SUCC), ("", SUCC), (None, SUCC),
                          (MACHINE, "a b"), (MACHINE, "$(id)"), (MACHINE, "x" * 65),
                          (MACHINE, ""), (MACHINE, None)]:
        assert bridge.start_self_cleanup(machine, succ) is False, (machine, succ)
    assert started == []

    monkeypatch.delenv("HERDR_ENV")
    assert bridge.start_self_cleanup(MACHINE, SUCC) is False
    assert started == []
    monkeypatch.setenv("HERDR_ENV", "1")

    monkeypatch.setenv("POPEN_RAISE", "1")
    assert bridge.start_self_cleanup(MACHINE, SUCC) is False
    monkeypatch.delenv("POPEN_RAISE")
    started.clear()

    assert bridge.start_self_cleanup(MACHINE, SUCC) is True  # Kontrolle
    assert len(started) == 1 and started[0][1].get("start_new_session") is True, started
    out = capsys.readouterr()
    assert out.out == "" and out.err == "", out

    # cmd_handoff: Popen wirft -> CLEANUP=no, STARTED bleibt yes
    root, proj, env, _ = t585._setup(tmp_path / "wf", POPEN_RAISE="1")
    res = _run_wf(proj, root, env, "handoff", "--start")
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines = _lines(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert lines[lines.index("STARTED=yes") + 1] == "CLEANUP=no", lines
    assert any(l.startswith("FOOTER=") and "⏳" in l for l in lines), lines
    assert "Traceback" not in res.stderr, res.stderr


# --- AC-5 -------------------------------------------------------------------

def test_self_cleanup_closes_own_workspace(tmp_path):
    """AC-5: saubere Übergabe, bestätigte Nachfolgerin, Arbeitsbereich nur eigen -> ein
    `workspace close <eigener Arbeitsbereich>`, kein einzelnes `pane close`."""
    proj, herdr = _rproj(tmp_path, "p")
    res = _self_runner(proj, _renv(proj, herdr))
    _ok_silent(res)
    calls = _calls(proj)
    gets = _remote_gets(calls)
    assert gets and gets[0] == ["--machine", MACHINE, "pane", "get", SUCC], calls
    assert _local_of(calls, "workspace close") == [["workspace", "close", OWN_WS]], calls
    assert _local_of(calls, "pane close") == [] and _local_of(calls, "tab close") == [], calls
    assert calls.index(gets[0]) < calls.index(["workspace", "close", OWN_WS]), calls
    waits = _local_of(calls, "agent wait")
    assert waits and waits[0][2] == PANE, calls


# --- AC-6 -------------------------------------------------------------------

@pytest.mark.parametrize("mark,ws_exit,removed", [
    (VALID_MARK, "0", True),
    (None, "0", False),
    ({"issue": "x", "mode": "herdr"}, "0", False),
    (VALID_MARK, "1", False),
])
def test_own_auftrag_removed_only_with_marker_after_close(tmp_path, mark, ws_exit, removed):
    """AC-6: eigene Auftragsdatei nur mit gültigem Vermerk und nur nach erfolgreichem
    `workspace close` entfernt."""
    proj, herdr = _rproj(tmp_path, "p")
    path = _write_own_auftrag(proj, mark)
    before = path.read_text()
    res = _self_runner(proj, _renv(proj, herdr, FAKE_WSCLOSE_EXIT=ws_exit))
    _ok_silent(res)
    calls = _calls(proj)
    assert _local_of(calls, "workspace close") == [["workspace", "close", OWN_WS]], calls
    if removed:
        assert not path.exists(), "Auftragsdatei mit Vermerk hätte entfernt werden müssen"
    else:
        assert path.exists() and path.read_text() == before


# --- AC-7 -------------------------------------------------------------------

def test_self_cleanup_tab_then_pane_never_foreign(tmp_path):
    """AC-7: fremdes Pane im Arbeitsbereich (anderer Tab) -> `tab close <eigener Tab>`;
    fremdes Pane im eigenen Tab -> Plan-Pane und zuletzt eigene Pane einzeln; Fremdes nie."""
    # fremdes Pane in anderem Tab
    proj, herdr = _rproj(tmp_path, "tab")
    world = _world(_entry(OTHER, OTHER_TAB, agent="claude"))
    res = _self_runner(proj, _renv(proj, herdr, FAKE_PANES_BY_WS=world))
    _ok_silent(res, "tab")
    calls = _calls(proj)
    assert _local_of(calls, "tab close") == [["tab", "close", OWN_TAB]], calls
    assert _local_of(calls, "workspace close") == [], calls
    assert _local_of(calls, "pane close") == [], calls

    # fremde Panes im eigenen Tab: andere Sitzung, Shell, Plan-Pane eines anderen Besitzers
    proj, herdr = _rproj(tmp_path, "pane")
    world = _world(_entry(OTHER, OWN_TAB, agent="claude"), _entry(SHELL, OWN_TAB),
                   _entry(FOREIGN_PLAN, OWN_TAB, owner=OTHER, label="Workflow"))
    res = _self_runner(proj, _renv(proj, herdr, FAKE_PANES_BY_WS=world))
    _ok_silent(res, "pane")
    calls = _calls(proj)
    closes = _local_of(calls, "pane close")
    assert [c[2] for c in closes] == [PLAN, PANE], calls
    assert _local_of(calls, "tab close") == [] and _local_of(calls, "workspace close") == []
    for foreign in (OTHER, SHELL, FOREIGN_PLAN):
        assert all(foreign not in c for c in _closes(proj)), (foreign, calls)


# --- AC-8 -------------------------------------------------------------------

def test_self_cleanup_preconditions(tmp_path):
    """AC-8: nicht idle bis zur Frist, ❗, ✅ ohne Vermerk -> nichts, Log-Zeile, Exit 0;
    ✅ mit Vermerk `handoff.pane = <eigene Pane>` -> geschlossen."""
    cases = {
        "not_idle": (dict(FAKE_WAIT_EXIT="1"), "300", None),
        "working": (dict(FAKE_STATUS="working"), "600", None),
        "you": (dict(FAKE_SCREEN=f"Fertig.\n\n{YOU}\n"), "3000", None),
        "done_no_mark": (dict(FAKE_SCREEN=f"Fertig.\n\n{DONE}\n"), "3000", None),
    }
    for name, (extra, tms, _) in cases.items():
        proj, herdr = _rproj(tmp_path, name)
        res = _self_runner(proj, _renv(proj, herdr, **extra), timeout_ms=tms)
        _ok_silent(res, name)
        calls = _calls(proj)
        assert _local_of(calls, "agent wait"), (name, "Vorbedingung nicht geprüft", calls)
        assert _closes(proj) == [], (name, calls)
        assert _remote_gets(calls) == [], (name, "Nachfolgerin erst nach Vorbedingungen", calls)
        assert _log_lines(proj), (name, "Log-Zeile fehlt")

    proj, herdr = _rproj(tmp_path, "done_mark")
    _write_own_auftrag(proj, dict(VALID_MARK, pane=PANE))
    res = _self_runner(proj, _renv(proj, herdr, FAKE_SCREEN=f"Fertig.\n\n{DONE}\n"))
    _ok_silent(res, "done_mark")
    assert _local_of(_calls(proj), "workspace close") == [["workspace", "close", OWN_WS]], \
        _calls(proj)


# --- AC-9 -------------------------------------------------------------------

def test_unconfirmed_successor_closes_nothing(tmp_path):
    """AC-9: `--machine iMac pane get <neu>` Exit != 0, Zeitlimit oder Fehler -> nichts
    geschlossen, Log nennt die nicht bestätigte Nachfolgerin."""
    cases = {
        "exit": dict(FAKE_R_GET_EXIT="1"),
        "garbage_exit": dict(FAKE_R_GET_EXIT="2", FAKE_R_GET_OUT="Müll"),
        "hang": dict(FAKE_R_GET_SLEEP="40"),
    }
    for name, extra in cases.items():
        proj, herdr = _rproj(tmp_path, name)
        res = _self_runner(proj, _renv(proj, herdr, **extra))
        _ok_silent(res, name)
        calls = _calls(proj)
        assert _remote_gets(calls) == [["--machine", MACHINE, "pane", "get", SUCC]], \
            (name, calls)
        assert _closes(proj) == [], (name, calls)
        hits = [l for l in _log_lines(proj) if SUCC in l and "Nachfolgerin" in l]
        assert hits, (name, _log_lines(proj))


# --- AC-10 ------------------------------------------------------------------

def test_invalid_args_do_nothing_exit_zero(tmp_path):
    """AC-10: ungültige Argumente oder kein herdr -> kein herdr-Aufruf, Log `ABBRUCH`,
    stumm, Exit 0."""
    cases = {
        "no_machine": (dict(machine=None), {}),
        "no_successor": (dict(successor=None), {}),
        "machine_space": (dict(machine="i Mac"), {}),
        "machine_shell": (dict(machine="iMac;rm"), {}),
        "machine_long": (dict(machine="m" * 65), {}),
        "succ_space": (dict(successor="a b"), {}),
        "succ_shell": (dict(successor="$(id)"), {}),
        "succ_long": (dict(successor="p" * 65), {}),
        "succ_is_me": (dict(successor=PANE), {}),
        "no_herdr_bin": ({}, dict(HERDR_BIN_PATH="/nonexistent/herdr-766")),
        "no_herdr_env": ({}, dict(HERDR_ENV="0")),
    }
    for name, (kw, extra) in cases.items():
        proj, herdr = _rproj(tmp_path, name)
        res = _self_runner(proj, _renv(proj, herdr, **extra), **kw)
        _ok_silent(res, name)
        assert _calls(proj) == [], (name, _calls(proj))
        assert any("ABBRUCH" in l and "handoff-cleanup-self" in l for l in _log_lines(proj)), \
            (name, _log_lines(proj))


# --- AC-11 ------------------------------------------------------------------

def test_runner_always_exit_zero_and_lock(tmp_path):
    """AC-11: abstürzendes oder hängendes herdr -> Exit 0, nichts geschlossen; gehaltene Sperre
    der eigenen Pane -> kein herdr-Aufruf; eigene Sperre nach dem Lauf entfernt."""
    for name, extra, tms in [("crash", dict(FAKE_CRASH="1"), "3000"),
                             ("hang", dict(FAKE_HANG="30"), "300")]:
        proj, herdr = _rproj(tmp_path, name)
        res = _self_runner(proj, _renv(proj, herdr, **extra), timeout_ms=tms)
        _ok_silent(res, name)
        calls = _calls(proj)
        assert _local_of(calls, "agent wait"), (name, "Runner nicht gelaufen", calls)
        assert _closes(proj) == [], (name, calls)
        assert not _lock_file(proj).exists(), (name, "eigene Sperre nicht entfernt")

    # gehaltene Sperre eines lebenden Prozesses
    proj, herdr = _rproj(tmp_path, "locked")
    _lock_file(proj).write_text(str(os.getpid()))
    res = _self_runner(proj, _renv(proj, herdr))
    _ok_silent(res, "locked")
    assert _calls(proj) == [], _calls(proj)
    assert _lock_file(proj).exists(), "fremde Sperre darf nicht entfernt werden"
    assert _log_lines(proj), "Log-Zeile zur Sperre fehlt"

    # normaler Lauf: Sperre danach weg, geschlossen wurde
    proj, herdr = _rproj(tmp_path, "normal")
    res = _self_runner(proj, _renv(proj, herdr))
    _ok_silent(res, "normal")
    assert _local_of(_calls(proj), "workspace close"), _calls(proj)
    assert not _lock_file(proj).exists()


# --- AC-12 ------------------------------------------------------------------

def test_queue_add_only_hook_path_tilde_unquoted():
    """AC-12 (F001): nur der Hook-Pfad bleibt `~/'…'`, Notiz und Spur voll quotiert."""
    wf = t585._hooks_mod("workflow")
    line = wf._handoff_queue_add([5, 6], {"note": "~/geheim x", "spur": "~/s"},
                                 "~/.claude/plugins/x y/core/hooks")
    assert line.startswith("python3 ~/'.claude/plugins/x y/core/hooks/workflow.py' "), line
    assert "--note '~/geheim x'" in line, line
    assert "--spur '~/s'" in line, line
    unquoted = [m.start() for m in re.finditer(r"~/", line) if line[m.start() - 1] != "'"]
    assert len(unquoted) == 1, (unquoted, line)


# --- AC-13 ------------------------------------------------------------------

def test_changelog_mentions_766_and_docs():
    """AC-13: CHANGELOG nennt #766; Doku nennt `handoff-cleanup-self`; keine Gate-Config
    geändert (#817: Versionen prueft zentral tests/test_readme_version_195.py)."""
    assert_changelog_mentions(766)
    arch = (REPO_ROOT / "docs" / "architektur.md").read_text(encoding="utf-8")
    assert "handoff-cleanup-self" in arch
    hooks_json = (REPO_ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8")
    assert "handoff-cleanup-self" not in hooks_json, "kein neuer Hook erwartet"
    try:
        # #782 schaltet `autonomy.session_model` in config.yaml bewusst ein; geprueft
        # wird daher nur noch hooks/hooks.json (kein neuer Hook). #1383 entfernt bewusst
        # den SessionEnd-Hook `plan-pane-close`; sonst muss alles wie in HEAD sein.
        res = subprocess.run(["git", "show", "HEAD:hooks/hooks.json"],
                             cwd=str(REPO_ROOT), capture_output=True, text=True, timeout=30)
        if res.returncode == 0:
            def _ohne_plan_pane_close(doc):
                for groups in doc.get("hooks", {}).values():
                    for group in groups:
                        group["hooks"] = [h for h in group.get("hooks", [])
                                          if not h.get("command", "").endswith(
                                              "herdr_bridge.py plan-pane-close")]
                return doc
            head = _ohne_plan_pane_close(json.loads(res.stdout))
            now = _ohne_plan_pane_close(json.loads(hooks_json))
            assert now == head, "hooks/hooks.json weicht ausser plan-pane-close von HEAD ab"
    except (OSError, subprocess.SubprocessError):
        pass
