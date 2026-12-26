"""Uebergabe und Start neuer Sitzungen in der neuen Herdr-App (Issue #1116, Epic #1112).

Spec: docs/specs/fast/feat-1116-herdr-app-uebergabe.md (AC-1 bis AC-8; AC-9 ist ein
Beleg in der echten App).

`hc` und `herdr-app` sind EIN Stub im PATH: er protokolliert jeden Aufruf und fuehrt die
Terminals in `welt.json` (`hc get` liest sie, `hc kill` beendet sie, Start legt `t77` an,
mit `cwd` und `created_ms`; `hc ls --json` listet alle Terminals mit Ordner).
Modus `STUB_APP`: `ok`, `fehler` (nichts angelegt), `fehler_angelegt` (#1504: Exit 1, Terminal
trotzdem angelegt), `haengt`.
"""

import re
import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import (  # noqa: E402
    HOOKS_DIR, WF, _env, _handoff, _kv, _parse, _project,
)

ICH, VOR, NEU = "t5", "t4", "t77"
ENV_KEY = "OPENSPEC_HANDOFF_PREV_PANE"
CLAUDE = {"state": "live", "foreground": {"argv": ["claude", "x"]},
          "status": {"app": "claude-code", "state": "working"}, "labels": {}}
SHELL = {"state": "live", "foreground": {"argv": ["/bin/zsh", "-li"]}, "status": None,
         "labels": {}}

STUB = r'''#!{py}
import json, os, sys, time
root = os.environ["STUB_ROOT"]
name, args = os.path.basename(sys.argv[0]), sys.argv[1:]
with open(root + "/calls.log", "a") as f:
    f.write(json.dumps([name] + args) + "\n")
path = root + "/welt.json"
welt = json.load(open(path))
mode = os.environ.get("STUB_APP", "ok")
def speichern():
    json.dump(welt, open(path, "w"))
def neu(argv, cwd):
    welt["{neu}"] = dict(welt["_neu"], argv=argv, labels={{}}, cwd=cwd,
                         created_ms=int(time.time() * 1000))
    speichern()
if name == "herdr-app":
    if mode == "fehler":
        print(json.dumps({{"error": "no window"}})); sys.exit(1)
    if mode == "haengt":
        time.sleep(30)
    auftrag = json.loads(args[2])
    neu(auftrag["argv"], auftrag["folder"])
    if mode == "fehler_angelegt":  # #1504: Fehler gemeldet, Bereich trotzdem angelegt
        print(json.dumps({{"error": "no window"}})); sys.exit(1)
    print(json.dumps({{"space": "sp2", "tab": "tb2", "terminal": "{neu}"}})); sys.exit(0)
if args[0] == "run":
    neu(args[args.index("--") + 1:], args[args.index("--cwd") + 1])
    print(json.dumps({{"address": "{neu}", "state": "live"}})); sys.exit(0)
if args[0] == "ls":
    print(json.dumps({{"terminals": [
        {{"address": k, "cwd": v["cwd"], "state": v.get("state")}}
        for k, v in welt.items() if not k.startswith("_") and v.get("cwd")]}}))
    sys.exit(0)
if args[0] in ("get", "kill", "read"):
    t = next(a for a in args[1:] if a in welt or a.startswith("t"))
    if t not in welt:
        print(json.dumps({{"error": {{"kind": "not_found"}}}}), file=sys.stderr); sys.exit(3)
    if args[0] == "kill":
        welt[t]["state"] = "finished"; speichern()
    if args[0] == "read":
        print(welt[t].get("text", "")); sys.exit(0)
    print(json.dumps(welt[t]))
sys.exit(0)
'''


class App:
    """Projekt mit laufendem Workflow, Stub-Programme, Terminal-Welt."""

    def __init__(self, root: Path, **kw):
        kw.setdefault("phase", "phase5_tdd_red")
        root.mkdir(parents=True, exist_ok=True)
        self.root, self.proj = root, _project(root, **kw)
        for name in ("hc", "herdr-app"):
            exe = root / "appbin" / name
            exe.parent.mkdir(exist_ok=True)
            exe.write_text(STUB.format(py=sys.executable, neu=NEU))
            exe.chmod(0o755)
        (root / "sock").write_text("")
        self.state = self.proj / ".claude" / "workflows" / f"{WF}.json"
        self.welt({ICH: dict(CLAUDE, labels={"herdr.space": "sp1"})})

    def welt(self, data: dict) -> None:
        """Terminals setzen; atomar, weil der Hintergrund-Laeufer parallel liest."""
        tmp = self.root / "welt.tmp"
        tmp.write_text(json.dumps({"_neu": CLAUDE, **data}))
        tmp.replace(self.root / "welt.json")

    def umwelt(self, me=ICH, **extra) -> dict:
        # #1178: Selbst-Leeren aus; sonst nimmt `handoff --same --start` den Helfer-Weg,
        # sobald der Testlauf unter einem interaktiven `claude` laeuft (Geraet erkannt)
        out = _env(self.proj, claude=True, STUB_ROOT=str(self.root), HC_TERMINAL_ID=me,
                   HC_TERMINAL_SOCKET=str(self.root / "sock"), OPENSPEC_ISSUE_CLAIM="0",
                   OPENSPEC_KONTEXT_LEEREN="0", **extra)
        out["PATH"] = str(self.root / "appbin") + os.pathsep + out["PATH"]
        return out

    def calls(self, name=None, sub=None) -> list:
        log = self.root / "calls.log"
        rows = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
        rows = [r for r in rows if r[:2] != ["herdr-app", "ls"]]  # #1073: Namensabfrage
        return [r for r in rows if (name is None or r[0] == name)
                and (sub is None or r[1:2] == [sub])]

    def feld(self, **fields) -> dict:
        data = json.loads(self.state.read_text())
        if fields:
            data.update(fields)
            self.state.write_text(json.dumps(data))
        return data

    def starts(self) -> list:
        return self.calls("herdr-app") + self.calls("hc", "run")


def _same_app(root: Path) -> App:
    app = App(root, auftrag=False)
    app.feld(red_test_done=True)
    return app


@pytest.fixture
def bridge(monkeypatch, tmp_path):
    """herdr_bridge im Testprozess, Umgebung der neuen App."""
    app = App(tmp_path / "p", auftrag=False)
    for key, value in app.umwelt().items():
        monkeypatch.setenv(key, value)
    for key in ("HERDR_WORKSPACE_ID", ENV_KEY):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.syspath_prepend(str(HOOKS_DIR))
    mod = importlib.import_module("herdr_bridge")
    return app, mod, importlib.import_module("herdr_app")


# --- AC-1 -------------------------------------------------------------------

def test_same_startet_einen_bereich_mit_vollem_auftrag(tmp_path):
    app = _same_app(tmp_path)
    res = _handoff(app.proj, "--same", "--start", env=app.umwelt())
    lines, prompt = _parse(res.stdout)
    assert _kv(lines, "HANDOFF") == "herdr", (res.stdout, res.stderr)
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert len(app.starts()) == 1, app.calls()
    call = app.calls("herdr-app")[0]
    assert call[1:3] == ["do", "space.new"], call
    arg = json.loads(call[3])
    assert arg["focus"] is False and os.path.samefile(arg["folder"], app.proj), arg
    assert arg["argv"][:2] == ["env", f"{ENV_KEY}={ICH}"], arg
    assert arg["argv"][2] == "claude" and arg["argv"][-1] == prompt, arg
    assert f"--close-prev {ICH}" in prompt, prompt
    data = app.feld()
    assert data["handed_over_panes"] == [ICH], data
    assert data["handoff_same"]["pane"] == ICH and data["handoff_same"]["to"] == NEU, data
    assert app.calls("hc", "send") == []  # nie nachtraeglich tippen


def test_same_zweiter_aufruf_startet_nicht_noch_einmal(tmp_path):
    app = _same_app(tmp_path)
    _handoff(app.proj, "--same", "--start", env=app.umwelt())
    res = _handoff(app.proj, "--same", "--start", env=app.umwelt())
    assert "STARTED=already" in res.stdout, res.stdout
    assert len(app.starts()) == 1, app.calls()


def test_modell_steht_im_startbefehl(bridge):
    app, mod, _ = bridge
    assert mod.start_session("Auftrag", app.proj, "x", workspace=True, model="opus",
                             track=False)[0]
    argv = json.loads(app.calls("herdr-app")[0][3])["argv"]
    assert argv[2:] == ["claude", "--model", "opus", "Auftrag"], argv


def test_start_ohne_uebergabe_traegt_keinen_vorgaenger(bridge):
    app, mod, _ = bridge
    assert mod.start_session("Auftrag", app.proj, "x", track=False, handoff=False)[0]
    assert ENV_KEY not in app.calls("herdr-app")[0][3]


# --- AC-2 -------------------------------------------------------------------

def test_naechstes_issue_startet_in_eigenem_bereich(tmp_path):
    app = App(tmp_path, phase="phase8_complete")
    res = _handoff(app.proj, "--start", env=app.umwelt())
    lines, _prompt = _parse(res.stdout)
    assert (_kv(lines, "HANDOFF"), _kv(lines, "NEXT")) == ("herdr", "548"), res.stdout
    assert _kv(lines, "STARTED") == "yes", (res.stdout, res.stderr)
    assert json.loads(app.calls("herdr-app")[0][3])["name"].startswith("#548")
    mark = json.loads((app.proj / ".claude" / "auftrag.json").read_text())["handoff"]
    assert mark["issue"] == 548 and mark["pane"] == ICH, mark
    again = _handoff(app.proj, "--start", env=app.umwelt())
    assert "STARTED=already" in again.stdout, again.stdout
    assert len(app.starts()) == 1, app.calls()


# --- AC-3 -------------------------------------------------------------------

def test_rueckfall_ohne_fenster_im_eigenen_bereich(bridge, monkeypatch):
    app, mod, _ = bridge
    monkeypatch.setenv("STUB_APP", "fehler")
    info = {}
    ok, reason = mod.start_session("Auftrag", app.proj, "x", info=info, track=False)
    assert ok, reason
    run = app.calls("hc", "run")
    assert len(run) == 1, app.calls()
    assert {"--bg", "--no-parent", "--keep"} <= set(run[0]), run
    # #1312/#1218: eigener Bereich (frische Kennung), nie der der Vorgaengerin (sp1)
    labels = [a for a in run[0] if a.startswith("herdr.space=")]
    assert len(labels) == 1 and labels[0] != "herdr.space=sp1", run
    assert re.fullmatch(r"herdr\.space=sp[0-9a-f]{32}", labels[0]), labels
    rest = run[0][run[0].index("--") + 1:]  # #1673: PATH= steht direkt hinter env
    assert rest[1].startswith("PATH=/opt/homebrew/bin:")
    assert rest[:1] + rest[2:] == ["env", f"{ENV_KEY}={ICH}", "claude", "Auftrag"]
    assert info["pane"] == NEU, info


def test_zeitlimit_startet_nicht_doppelt(bridge, monkeypatch):
    app, mod, happ = bridge
    monkeypatch.setenv("STUB_APP", "haengt")
    monkeypatch.setattr(happ, "START_TIMEOUT_S", 1.0)
    ok, reason = mod.start_session("Auftrag", app.proj, "x", track=False)
    assert not ok and "Zeitlimit" in reason, reason
    assert app.calls("hc", "run") == [], app.calls()
    assert app.calls("hc", "ls") == [], app.calls()  # #1504 AC-4: keine Suche


# --- #1504: Fehler gemeldet, Terminal trotzdem angelegt ----------------------

AUFTRAG_ARGV = ["env", f"{ENV_KEY}={ICH}", "claude", "Auftrag"]


def test_fehler_aber_angelegt_wird_uebernommen(bridge, monkeypatch):
    """AC-1: space.new meldet Exit 1, hat das Terminal aber angelegt: kein zweiter Start."""
    app, mod, _ = bridge
    monkeypatch.setenv("STUB_APP", "fehler_angelegt")
    info = {}
    ok, reason = mod.start_session("Auftrag", app.proj, "x", info=info, track=False)
    assert ok, reason
    assert len(app.calls("herdr-app")) == 1, app.calls()
    assert app.calls("hc", "run") == [], app.calls()
    assert info["pane"] == NEU, info


def test_erfolg_sucht_nicht(bridge):
    """AC-4: Erfolgsweg unveraendert, keine Suche per `hc ls`."""
    app, mod, _ = bridge
    info = {}
    ok, reason = mod.start_session("Auftrag", app.proj, "x", info=info, track=False)
    assert ok, reason
    assert app.calls("hc", "run") == [] and app.calls("hc", "ls") == [], app.calls()
    assert info["pane"] == NEU, info


@pytest.mark.parametrize("fall", ["passend", "auftrag", "ordner", "beendet", "aelter"])
def test_fremdes_terminal_wird_nicht_uebernommen(bridge, monkeypatch, fall):
    """AC-3: nur ein lebendes Terminal im selben Ordner, mit dem Auftrag im Startbefehl und
    nach dem Aufruf angelegt, gilt als angelegt. `passend` ist die Gegenprobe (AC-1)."""
    app, mod, _ = bridge
    jetzt = int(time.time() * 1000)
    fremd = dict(CLAUDE, labels={}, argv=list(AUFTRAG_ARGV), cwd=str(app.proj),
                 created_ms=jetzt + 60_000)
    if fall == "auftrag":
        fremd["argv"] = AUFTRAG_ARGV[:-1] + ["Anderer Auftrag"]
    elif fall == "ordner":
        fremd["cwd"] = str(app.root / "anderer-ordner")
    elif fall == "beendet":
        fremd["state"] = "finished"
    elif fall == "aelter":
        fremd["created_ms"] = jetzt - 60_000
    app.welt({ICH: dict(CLAUDE, labels={"herdr.space": "sp1"}), "t66": fremd})
    monkeypatch.setenv("STUB_APP", "fehler")
    info = {}
    ok, reason = mod.start_session("Auftrag", app.proj, "x", info=info, track=False)
    assert ok, reason
    if fall == "passend":
        assert app.calls("hc", "run") == [] and info["pane"] == "t66", (info, app.calls())
    else:
        assert len(app.calls("hc", "run")) == 1, app.calls()
        assert info["pane"] == NEU, info


# --- AC-4 -------------------------------------------------------------------

def test_start_ohne_claude_wird_beendet(bridge, monkeypatch):
    app, mod, happ = bridge
    app.welt({ICH: CLAUDE, "_neu": SHELL})
    monkeypatch.setattr(happ, "READY_WAIT_S", 0.5)
    ok, reason = mod.start_session("Auftrag", app.proj, "x", track=False)
    assert not ok and "Claude" in reason, reason
    assert [c[2] for c in app.calls("hc", "kill")] == [NEU], app.calls()


# --- AC-5, AC-6 -------------------------------------------------------------

def _close(app: App, *args, me=NEU, **extra):
    return _handoff(app.proj, "--close-prev", *args, "--timeout-ms", "900", "--grace", "0",
                    "--retry", "0.1", env=app.umwelt(me, **extra))


@pytest.mark.parametrize("wort", ["idle", "done"])
def test_close_prev_beendet_nur_die_vorgaengerin(tmp_path, wort):
    app = App(tmp_path, auftrag=False)
    ruht = dict(CLAUDE, status={"state": wort})
    app.welt({VOR: ruht, NEU: CLAUDE, "t9": ruht})
    app.feld(handed_over_panes=[VOR])
    res = _close(app, VOR)
    assert res.stdout.strip() == "CLOSED=yes" and res.returncode == 0, res.stdout
    assert [c[2] for c in app.calls("hc", "kill")] == [VOR], app.calls()


def test_close_prev_nach_beendetem_claude(tmp_path):
    app = App(tmp_path, auftrag=False)
    app.welt({VOR: SHELL, NEU: CLAUDE})
    res = _close(app, **{ENV_KEY: VOR})
    assert "CLOSED=yes" in res.stdout, res.stdout


@pytest.mark.parametrize("terminal", [None, dict(CLAUDE, state="finished")])
def test_close_prev_schon_weg(tmp_path, terminal):
    app = App(tmp_path, auftrag=False)
    app.welt({NEU: CLAUDE, **({VOR: terminal} if terminal else {})})
    assert "CLOSED=yes" in _close(app, VOR).stdout
    assert app.calls("hc", "kill") == []


@pytest.mark.parametrize("fall", ["working", "blocked", "error", "ohne_status", "kein_beleg",
                                  "selbst"])
def test_close_prev_schliesst_nicht(tmp_path, fall):
    app = App(tmp_path, auftrag=False)
    status = None if fall == "ohne_status" else {
        "state": fall if fall in ("working", "blocked", "error") else "idle"}
    app.welt({VOR: dict(CLAUDE, status=status), NEU: CLAUDE})
    if fall != "kein_beleg":
        app.feld(handed_over_panes=[VOR])
    res = _close(app, VOR, me=VOR if fall == "selbst" else NEU)
    assert "CLOSED=no" in res.stdout and "REASON=" in res.stdout, res.stdout
    assert "HERDR_BIN_PATH" not in res.stdout, res.stdout  # Grund aus der App, nicht „kein herdr“
    assert res.returncode == 1
    assert app.calls("hc", "kill") == [], app.calls()


# --- AC-7 -------------------------------------------------------------------

def _auftrag(ordner: Path, name: str, pane: str) -> None:
    ordner.mkdir(exist_ok=True)
    (ordner / name).write_text(json.dumps({
        "issues": [{"n": 548, "status": "open"}], "autark": True,
        "handoff": {"issue": 548, "mode": "herdr", "at": "2026-12-17T10:00:00Z",
                    "pane": pane}}))


def test_hintergrund_laeufer_schliesst_und_raeumt_auftrag(tmp_path):
    app = App(tmp_path, auftrag=False)
    app.welt({VOR: CLAUDE, NEU: CLAUDE})
    ordner = app.proj / ".claude" / "auftrag"
    _auftrag(ordner, "session-alt.json", VOR)
    _auftrag(ordner, "session-fremd.json", "t9")
    hooks = app.proj / ".claude" / "hooks"
    code = (f"import sys; sys.path.insert(0, {str(hooks)!r}); import herdr_bridge; "
            "print(herdr_bridge.start_predecessor_cleanup())")
    res = subprocess.run([sys.executable, "-c", code], env=app.umwelt(NEU, **{ENV_KEY: VOR}),
                         cwd=str(app.proj), capture_output=True, text=True, timeout=30)
    assert res.stdout.strip() == "True", (res.stdout, res.stderr)
    time.sleep(1.5)
    assert app.calls("hc", "kill") == []  # sie arbeitet noch
    app.welt({VOR: dict(CLAUDE, status={"state": "done"}), NEU: CLAUDE})
    ende = time.monotonic() + 40
    while (ordner / "session-alt.json").exists() and time.monotonic() < ende:
        time.sleep(0.2)
    assert [c[2] for c in app.calls("hc", "kill")] == [VOR], app.calls()
    assert sorted(p.name for p in ordner.glob("*.json")) == ["session-fremd.json"]


# --- AC-8 -------------------------------------------------------------------

def test_ausserhalb_bleibt_alles_wirkungslos(tmp_path):
    app = _same_app(tmp_path)
    umwelt = app.umwelt()
    umwelt.pop("HC_TERMINAL_ID")
    res = _handoff(app.proj, "--same", "--start", env=umwelt)
    assert "HANDOFF=none" in res.stdout and "STARTED=no" in res.stdout, res.stdout
    assert "CLOSED=no" in _handoff(app.proj, "--close-prev", VOR, env=umwelt).stdout
    assert app.calls() == []


def test_zeiger_im_haupt_ordner_nennt_das_terminal(bridge, monkeypatch):
    app, _mod, _ = bridge
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", "sid-1116")
    workflow = importlib.import_module("workflow")
    workflow._write_own_pointer(app.proj, WF)
    data = json.loads(next((app.proj / ".claude" / "active_workflows").glob("*.json")).read_text())
    assert data["pane"] == ICH, data
