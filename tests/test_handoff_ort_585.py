"""Übergabe wählt den Rechner: Start der Folgesitzung auf dem iMac (Issue #585).

Spec: docs/specs/fast/feat-585-imac-ort.md (AC-1 bis AC-6; AC-6 liegt in
tests/test_herdr_sidebar_466.py).

Schnittstellen:
- `workflow._parse_ort(stdout)` -> ("iMac", ordner) | None (pure).
- `workflow._handoff_ort_query(starter, projekt)` ruft `<starter> --ort <projekt>`
  (Zeitlimit `workflow.ORT_TIMEOUT_S`), Rückgabe wie `_parse_ort`, None bei Fehler.
- `herdr_bridge.start_session_remote(prompt, cwd, label, machine, model=None)`.
- `workflow.py handoff --start` mit `autonomy.handoff_ort: {starter, projekt, maschine}`.

Die Übergabe-Tests starten `workflow.py` in einem Unterprozess, der vorher
`sys.platform = "linux"` setzt (die Tests laufen auch auf macOS, wo der Fernstart
absichtlich nie greift). Fake-herdr protokolliert jeden Aufruf samt `--machine`.
"""

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    HOOKS_DIR, NEW_PANE, PANE, _auftrag_any, _env, _kv, _parse, _project,
)
from test_feat_696_handoff_same import _full_env, _wf_project  # noqa: E402

REMOTE_WS = "imac-w7"
REMOTE_PANE = "imac-p7"
IMAC_DIR = "/Users/hem/Developer/agent-os-openspec"

FAKE_HERDR = """#!{py}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
remote = args[:1] == ["--machine"]
kind = args[2:4] if remote else args[:2]
pre = "FAKE_R_" if remote else "FAKE_L_"
def code(name):
    return int(os.environ.get(pre + name, "0"))
if kind == ["workspace", "create"]:
    ws, pane = ("{rws}", "{rpane}") if remote else ("w10", "{new}")
    print(os.environ.get(pre + "WS_OUT") or json.dumps({{"result": {{
        "workspace": {{"workspace_id": ws}}, "root_pane": {{"pane_id": pane}}}}}}))
    sys.exit(code("WS_EXIT"))
if kind == ["pane", "run"]:
    sys.exit(code("RUN_EXIT"))
if kind == ["pane", "get"]:
    print(json.dumps({{"result": {{"pane": {{"pane_id": args[-1]}}}}}}))
    sys.exit(code("GET_EXIT"))
if kind == ["agent", "list"]:  # #918: Erfolg erst mit Claude-Agent in der neuen Pane
    print(json.dumps({{"result": {{"agents": [{{"pane_id": "{rpane}", "agent": "claude"}},
                                              {{"pane_id": "{new}", "agent": "claude"}}]}}}}))
    sys.exit(0)
sys.exit(0)
"""

STARTER = """#!/bin/sh
echo "$@" >> "{log}"
[ -n "$STUB_SLEEP" ] && sleep "$STUB_SLEEP"
printf '%b' "$STUB_OUT"
exit ${{STUB_EXIT:-0}}
"""

LINUX_RUN = ("import runpy, sys; sys.platform = {plat!r}; sys.path.insert(0, {hooks!r}); "
             "sys.argv = [{wf!r}] + {args!r}; runpy.run_path({wf!r}, run_name='__main__')")


# --- Helpers ---------------------------------------------------------------

def _hooks_mod(name: str):
    sys.path.insert(0, str(HOOKS_DIR))
    return __import__(name)


def _fake(root: Path) -> Path:
    exe = root / "herdr-fake-585"
    exe.write_text(FAKE_HERDR.format(py=sys.executable, rws=REMOTE_WS, rpane=REMOTE_PANE,
                                     new=NEW_PANE))
    exe.chmod(0o755)
    return exe


def _starter(root: Path) -> "tuple[Path, Path]":
    log = root / "starter.log"
    exe = root / "starter-585.sh"
    exe.write_text(STARTER.format(log=log))
    exe.chmod(0o755)
    return exe, log


def _cfg(starter: Path, projekt: str = "agent-os-openspec", extra: str = "") -> str:
    return (f"autonomy:\n  handoff_ort:\n    starter: {starter}\n"
            f"    projekt: {projekt}\n    maschine: iMac\n{extra}")


def _calls(root: Path) -> list:
    log = root / "herdr.log"
    return [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []


def _run(proj: Path, env: dict, *args: str, plat: str = "linux"):
    hooks = proj / ".claude" / "hooks"
    wf = str(hooks / "workflow.py")
    code = LINUX_RUN.format(plat=plat, hooks=str(hooks), wf=wf, args=list(args))
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                          env=env, cwd=str(proj), timeout=60)


def _setup(tmp_path, *, cfg=True, out="ZIEL=iMac\\nORDNER=" + IMAC_DIR + "\\n", **extra):
    root = tmp_path / "p"
    root.mkdir(parents=True)
    starter, slog = _starter(root)
    proj = _project(root, config=_cfg(starter) if cfg else None)
    herdr = _fake(root)
    extra.setdefault("STUB_OUT", out)
    env = _env(proj, claude=True, herdr=herdr, HERDR_WORKSPACE_ID="w1", **extra)
    return root, proj, env, slog


def _remote(calls: list) -> list:
    return [c for c in calls if c[:1] == ["--machine"]]


def _local(calls: list) -> list:
    return [c for c in calls if c[:1] != ["--machine"]]


# --- AC-1: Parser und Starter-Aufruf ----------------------------------------

def test_parse_ort_cases():
    wf = _hooks_mod("workflow")
    assert wf._parse_ort(f"ZIEL=iMac\nORDNER={IMAC_DIR}\n") == ("iMac", IMAC_DIR)
    assert wf._parse_ort(f"ORDNER={IMAC_DIR}\nZIEL=iMac") == ("iMac", IMAC_DIR)
    for bad in ("ZIEL=Server\nORDNER=/home/hem/x\n", "ZIEL=keins\nORDNER=\n",
                "ZIEL=iMac\nORDNER=relativ/pfad\n", "ZIEL=iMac\nORDNER=\n", "ZIEL=iMac\n",
                "Müll", "", None, 42):
        assert wf._parse_ort(bad) is None, bad


def test_ort_query_exit_timeout_error(tmp_path, monkeypatch):
    wf = _hooks_mod("workflow")
    starter, log = _starter(tmp_path)
    monkeypatch.setenv("STUB_OUT", f"ZIEL=iMac\\nORDNER={IMAC_DIR}\\n")
    assert wf._handoff_ort_query(str(starter), "agent-os-openspec") == ("iMac", IMAC_DIR)
    assert log.read_text().split() == ["--ort", "agent-os-openspec"]
    monkeypatch.setenv("STUB_EXIT", "1")
    assert wf._handoff_ort_query(str(starter), "agent-os-openspec") is None
    monkeypatch.setenv("STUB_EXIT", "0")
    monkeypatch.setenv("STUB_SLEEP", "3")
    monkeypatch.setattr(wf, "ORT_TIMEOUT_S", 0.3)
    assert wf._handoff_ort_query(str(starter), "agent-os-openspec") is None
    assert wf._handoff_ort_query(str(tmp_path / "fehlt.sh"), "x") is None
    monkeypatch.delenv("STUB_SLEEP")
    monkeypatch.setenv("STUB_OUT", "ZIEL=Server\\nORDNER=/home/hem/agent-os-openspec\\n")
    assert wf._handoff_ort_query(str(starter), "agent-os-openspec") is None


# --- AC-2: start_session_remote --------------------------------------------

def _bridge_env(tmp_path, monkeypatch, **extra):
    herdr = _fake(tmp_path)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    monkeypatch.setenv("HERDR_BIN_PATH", str(herdr))
    monkeypatch.setenv("FAKE_HERDR_LOG", str(tmp_path / "herdr.log"))
    for key, value in extra.items():
        monkeypatch.setenv(key, value)
    bridge = _hooks_mod("herdr_bridge")
    monkeypatch.setattr(bridge, "SS_VERIFY_DELAY_S", 0)
    # #981: ohne Plugin-Schluessel (sonst haengt der Befehl an der echten Registry)
    monkeypatch.setattr(bridge, "_plugin_key", lambda: None)
    return bridge


def test_remote_call_order(tmp_path, monkeypatch):
    bridge = _bridge_env(tmp_path, monkeypatch)
    ok, reason = bridge.start_session_remote("Bitte #9", IMAC_DIR, "#9 Titel", "iMac",
                                             model="sonnet")
    assert ok, reason
    calls = _calls(tmp_path)
    assert [c[:4] for c in calls] == [["--machine", "iMac", "workspace", "create"],
                                      ["--machine", "iMac", "pane", "get"],
                                      ["--machine", "iMac", "pane", "run"],
                                      ["--machine", "iMac", "agent", "list"]], calls
    ws = calls[0]
    assert ws[ws.index("--cwd") + 1] == IMAC_DIR and "--no-focus" in ws, ws
    assert ws[ws.index("--label") + 1] == "#9 Titel", ws
    assert "--env" not in ws, ws
    run = calls[2]
    assert run[4] == REMOTE_PANE, run
    assert shlex.split(run[5]) == ["taskpolicy", "-b", "claude", "--model", "sonnet",
                                   "Bitte #9"], run
    assert calls[1][4] == REMOTE_PANE, calls  # #918: agent list ohne Pane-Argument


@pytest.mark.parametrize("key", ["FAKE_R_RUN_EXIT", "FAKE_R_GET_EXIT"])
def test_remote_failure_closes_workspace(tmp_path, monkeypatch, key):
    bridge = _bridge_env(tmp_path, monkeypatch, **{key: "1"})
    ok, reason = bridge.start_session_remote("x", IMAC_DIR, "#9", "iMac")
    assert ok is False, reason
    calls = _calls(tmp_path)
    assert calls[-1] == ["--machine", "iMac", "workspace", "close", REMOTE_WS], calls


def test_remote_create_failure_and_bad_machine(tmp_path, monkeypatch):
    bridge = _bridge_env(tmp_path, monkeypatch, FAKE_R_WS_EXIT="1")
    ok, _ = bridge.start_session_remote("x", IMAC_DIR, "#9", "iMac")
    assert ok is False
    assert [c[2:4] for c in _calls(tmp_path)] == [["workspace", "create"]]
    ok, _ = bridge.start_session_remote("x", IMAC_DIR, "#9", "i Mac; rm")
    assert ok is False
    assert len(_calls(tmp_path)) == 1


# --- AC-3 / AC-5: handoff --start -------------------------------------------

def test_handoff_starts_remote_and_marks(tmp_path):
    root, proj, env, slog = _setup(tmp_path)
    res = _run(proj, env, "handoff", "--start")
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert slog.read_text().split() == ["--ort", "agent-os-openspec"]
    calls = _calls(root)
    assert _local(calls) == [], calls
    remote = _remote(calls)
    assert remote[0][remote[0].index("--cwd") + 1] == IMAC_DIR, remote
    auftrag = _auftrag_any(proj, "w1")
    assert auftrag["handoff"]["issue"] == 548 and auftrag["handoff"]["mode"] == "herdr"

    run = next(c for c in remote if c[2:4] == ["pane", "run"])
    sent = shlex.split(run[5])[-1]
    assert "queue add" in sent, sent
    assert "python3 .claude/hooks/workflow.py queue add 548 549 --autark" in sent, sent
    # #706: Pfade und Pane des Quell-Rechners nur im ssh-Schließbefehl (läuft dort)
    m = re.search(r"`ssh -o [^`]+ handoff --close-prev [^`]+`", sent)
    assert m and PANE in m.group(0), sent
    rest = sent.replace(m.group(0), "").replace(f"Vorgängerin {PANE},", "")
    assert str(proj) not in rest and os.path.realpath(proj) not in rest, sent
    assert str(HOOKS_DIR) not in rest, sent
    assert "handoff-cleanup" not in sent and PANE not in rest, sent


@pytest.mark.parametrize("extra", [
    {"STUB_OUT": "ZIEL=Server\\nORDNER=/home/hem/agent-os-openspec\\n"},
    {"STUB_OUT": "ZIEL=keins\\n"},
    {"STUB_EXIT": "2"},
    {"FAKE_R_RUN_EXIT": "1"},
])
def test_handoff_falls_back_local(tmp_path, extra):
    root, proj, env, slog = _setup(tmp_path, **extra)
    res = _run(proj, env, "handoff", "--start")
    assert res.returncode == 0, (res.stdout, res.stderr)
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert slog.exists(), "Starter nicht gefragt"
    local = _local(_calls(root))
    assert local[0][:2] == ["workspace", "create"], local
    run = [c for c in local if c[:2] == ["pane", "run"]][0]
    assert run[3].startswith("exec claude "), run
    assert f"handoff --close-prev {PANE}`" in prompt and "ssh " not in prompt, prompt


# --- AC-4: kein Starter-Aufruf ----------------------------------------------

def test_no_setting_no_starter(tmp_path):
    root, proj, env, slog = _setup(tmp_path, cfg=False)
    res = _run(proj, env, "handoff", "--start")
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)
    assert not slog.exists()
    assert _remote(_calls(root)) == []


def test_darwin_no_starter(tmp_path):
    root, proj, env, slog = _setup(tmp_path)
    res = _run(proj, env, "handoff", "--start", plat="darwin")
    assert _kv(_parse(res.stdout)[0], "STARTED") == "yes", (res.stdout, res.stderr)
    assert not slog.exists()
    assert _remote(_calls(root)) == []


def test_same_no_starter(tmp_path):
    root = tmp_path / "s"
    root.mkdir()
    starter, slog = _starter(root)
    proj = _wf_project(root, config=_cfg(starter))
    herdr = _fake(root)
    env = _full_env(proj, herdr)
    env["STUB_OUT"] = f"ZIEL=iMac\\nORDNER={IMAC_DIR}\\n"
    res = _run(proj, env, "handoff", "--same", "--start")
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert not slog.exists()
    assert _remote(_calls(root)) == []


# --- Tilde im queue add -----------------------------------------------------

def test_queue_add_tilde_unquoted_rest_quoted():
    wf = _hooks_mod("workflow")
    line = wf._handoff_queue_add([5], {"note": ""}, "~/.claude/plugins/x y/core/hooks")
    assert line.startswith("python3 ~/'.claude/plugins/x y/core/hooks/workflow.py' "), line
    # #766 F001: nur der Hook-Pfad bleibt bei `~/` unquotiert, jedes andere Argument nicht
    noted = wf._handoff_queue_add([5], {"note": "~/x", "spur": "~/s"},
                                  "~/.claude/plugins/x y/core/hooks")
    assert noted.startswith("python3 ~/'.claude/plugins/x y/core/hooks/workflow.py' "), noted
    assert noted.endswith("--note '~/x' --spur '~/s'"), noted
    assert noted.count("~/") == 3 and noted.count(" ~/") == 1, noted
    plain =wf._handoff_queue_add([5], {"note": ""}, ".claude/hooks")
    assert plain == "python3 .claude/hooks/workflow.py queue add 5 --autark", plain
    absolute = wf._handoff_queue_add([5], {"note": ""}, "/opt/a b/hooks")
    assert absolute.startswith("python3 '/opt/a b/hooks/workflow.py' "), absolute


def test_remote_hooks_path(tmp_path, monkeypatch):
    wf = _hooks_mod("workflow")
    (tmp_path / "core" / "hooks").mkdir(parents=True)
    (tmp_path / "core" / "hooks" / "workflow.py").write_text("")
    assert wf._handoff_remote_hooks(tmp_path) == "core/hooks"
    other = tmp_path / "o"
    other.mkdir()
    monkeypatch.setenv("HOME", str(Path(wf.__file__).resolve().parent.parent))
    assert wf._handoff_remote_hooks(other) == "~/hooks"


# --- #1251: ZIEL=MacBook per ssh und herdr-app -------------------------------

def test_parse_ort_macbook_1251():
    wf = _hooks_mod("workflow")
    assert wf._parse_ort("ZIEL=MacBook\nORDNER=/Users/hem/Developer/x\n") == (
        "MacBook", "/Users/hem/Developer/x")
    assert wf._parse_ort("ZIEL=MacBook\nORDNER=rel\n") is None


def test_starten_ssh_baut_space_new_per_ssh_1251(monkeypatch):
    app = _hooks_mod("herdr_app")
    calls = []

    class R:
        def __init__(self, out):
            self.returncode, self.stdout = 0, out

    def fake_run(argv, **kw):
        calls.append(argv)
        return R('{"terminal": "t9z"}' if "space.new" in argv[-1]
                 else '{"terminals": [{"address": "t9z"}]}')

    monkeypatch.setattr(app.subprocess, "run", fake_run)
    ident, why = app.starten_ssh("MacBook", "/Users/hem/Developer/x", "Auftrag", "#1 T",
                                 ["--model", "sonnet"])
    assert (ident, why) == ("t9z", "")
    assert calls[0][-2] == "mbp" and "herdr-app do space.new" in calls[0][-1]
    assert '"folder": "/Users/hem/Developer/x"' in calls[0][-1]
    assert app.starten_ssh("Server", "/x", "p", "l", [])[0] is None


def test_ort_default_ohne_config_1251(tmp_path, monkeypatch):
    wf = _hooks_mod("workflow")
    home = tmp_path / "home"
    (home / "henemm-infra" / "scripts").mkdir(parents=True)
    starter = home / "henemm-infra" / "scripts" / "sitzung-starten.sh"
    starter.write_text("#!/bin/sh\n")
    repo = tmp_path / "mein-repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    monkeypatch.setenv("HOME", str(home))
    cfg = wf._handoff_ort_default(repo)
    assert cfg["starter"] == str(starter) and cfg["projekt"] == "mein-repo"
    starter.unlink()
    assert wf._handoff_ort_default(repo) is None
