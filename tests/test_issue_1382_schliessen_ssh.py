"""Uebergabe ueber Rechnergrenzen: Vorgaengerin ueber die neue Herdr-App schliessen (#1382).

Spec: docs/specs/fast/fix-1382-schliessen-ssh.md (AC-1 bis AC-5; AC-6 ist ein echter Lauf).

`hc` ist immer die Attrappe aus test_herdr_app_uebergabe_1116 in einem Temp-Ordner, nie das
echte `hc`. HOME, PATH und HC_TERMINAL_ID sind isoliert; Ordner mit einem echten `hc` fliegen
aus dem PATH. Der Schliess-Befehl wird ohne ssh mit genau seiner Umgebung ausgefuehrt.
"""

import importlib
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_handoff_667 import HOOKS_DIR, _clean_path  # noqa: E402
from test_herdr_app_uebergabe_1116 import App, CLAUDE, NEU, VOR  # noqa: E402

QUELLE = "rennwienix"
OPTS = ["--timeout-ms", "900", "--grace", "0", "--retry", "0.1"]


def _path_ohne_hc() -> str:
    """PATH ohne Ordner mit `claude` oder einem echten `hc`."""
    return os.pathsep.join(d for d in _clean_path().split(os.pathsep)
                           if not os.access(os.path.join(d, "hc"), os.X_OK))


def _pybin(root: Path) -> Path:
    """`python3` = Interpreter des Testlaufs (der Befehl ruft `python3` ueber PATH)."""
    d = root / "pybin"
    d.mkdir(exist_ok=True)
    link = d / "python3"
    if not link.exists():
        link.symlink_to(sys.executable)
    return d


def _ssh_umwelt(app: App, **extra) -> dict:
    """Umgebung eines ssh-Aufrufs: kein HC_TERMINAL_ID, kein Socket, kein `hc` im PATH."""
    env = app.umwelt(NEU)
    for key in ("HC_TERMINAL_ID", "HC_TERMINAL_SOCKET"):
        env.pop(key, None)
    env["PATH"] = str(_pybin(app.root)) + os.pathsep + _path_ohne_hc()
    env.update(extra)
    return env


def _hooks(monkeypatch, app: App):
    """workflow/herdr_bridge im Testprozess; Quell-Rechner in der neuen App mit Attrappe."""
    monkeypatch.syspath_prepend(str(HOOKS_DIR))
    for key in list(os.environ):
        if key.startswith(("HERDR_", "OPENSPEC_HC")):
            monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("HOME", str(app.proj / "_home"))
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(app.proj))
    monkeypatch.setenv("HC_TERMINAL_ID", VOR)
    monkeypatch.setenv("HC_TERMINAL_SOCKET", str(app.root / "sock"))
    monkeypatch.setenv("STUB_ROOT", str(app.root))
    monkeypatch.setenv("PATH", str(app.root / "appbin") + os.pathsep + _path_ohne_hc())
    wf = importlib.import_module("workflow")
    bridge = importlib.import_module("herdr_bridge")
    monkeypatch.setattr(bridge, "_plugin_key", lambda: None)
    return wf, bridge


def _inner(cmd: str) -> list:
    outer = shlex.split(cmd)
    assert outer[0] == "ssh" and QUELLE in outer, outer
    return shlex.split(outer[-1])


def _hc_bin_wert(inner: list) -> "str | None":
    return next((t.split("=", 1)[1] for t in inner if t.startswith("OPENSPEC_HC_BIN=")), None)


def _close_cmd(monkeypatch, app: App) -> list:
    wf, _ = _hooks(monkeypatch, app)
    return _inner(wf._handoff_close_ssh(app.proj, VOR, QUELLE))


def _run(argv: list, env: dict):
    return subprocess.run(argv, capture_output=True, text=True, env=env,
                          cwd=env["CLAUDE_PROJECT_DIR"], timeout=60)


def _ruhende_vorgaengerin(tmp_path, beleg: bool = True) -> App:
    app = App(tmp_path, auftrag=False)
    app.welt({VOR: dict(CLAUDE, status={"state": "idle"}), NEU: CLAUDE})
    if beleg:
        app.feld(handed_over_panes=[VOR])
    return app


# --- AC-1 -------------------------------------------------------------------

def test_ac1_schliess_befehl_ohne_herdr_variablen_mit_hc_pfad(tmp_path, monkeypatch):
    app = App(tmp_path, auftrag=False)
    inner = _close_cmd(monkeypatch, app)
    assert not [t for t in inner if t.startswith(("HERDR_ENV=", "HERDR_BIN_PATH="))], inner
    wert = _hc_bin_wert(inner)
    assert wert is not None, inner
    assert os.path.isabs(wert), wert
    assert os.path.realpath(wert) == os.path.realpath(app.root / "appbin" / "hc"), wert
    assert inner[-3:] == ["handoff", "--close-prev", VOR], inner


# --- AC-2 -------------------------------------------------------------------

def test_ac2_befehl_schliesst_belegte_ruhende_vorgaengerin(tmp_path, monkeypatch):
    app = _ruhende_vorgaengerin(tmp_path)
    inner = _close_cmd(monkeypatch, app)
    res = _run(inner + OPTS, _ssh_umwelt(app))
    assert res.stdout.strip().startswith("CLOSED=yes"), (res.stdout, res.stderr)
    assert res.returncode == 0, (res.stdout, res.stderr)
    assert [c[2] for c in app.calls("hc", "kill")] == [VOR], app.calls()


# --- AC-3 -------------------------------------------------------------------

def test_ac3_ohne_beleg_schliesst_auch_dieser_weg_nicht(tmp_path, monkeypatch):
    app = _ruhende_vorgaengerin(tmp_path, beleg=False)
    inner = _close_cmd(monkeypatch, app)
    res = _run(inner + OPTS, _ssh_umwelt(app))
    assert "CLOSED=no" in res.stdout, (res.stdout, res.stderr)
    assert "kein Beleg" in res.stdout, (res.stdout, res.stderr)
    assert app.calls("hc", "kill") == [], app.calls()


# --- AC-4 -------------------------------------------------------------------

def _unbrauchbar(app: App, fall: str) -> "str | None":
    if fall == "ohne":
        return None
    if fall == "relativ":
        return "hc"
    if fall == "anderer_name":
        return str(app.root / "appbin" / "herdr-app")  # ausfuehrbar, Name nicht `hc`
    lahm = app.root / "lahm"
    lahm.mkdir(exist_ok=True)
    shutil.copy(app.root / "appbin" / "hc", lahm / "hc")
    (lahm / "hc").chmod(0o644)
    return str(lahm / "hc")


@pytest.mark.parametrize("fall", ["ohne", "relativ", "anderer_name", "nicht_ausfuehrbar"])
def test_ac4_ohne_oder_mit_unbrauchbarem_hc_bin_bleibt_closed_no(tmp_path, fall):
    app = _ruhende_vorgaengerin(tmp_path)
    wert = _unbrauchbar(app, fall)
    env = _ssh_umwelt(app, **({"OPENSPEC_HC_BIN": wert} if wert is not None else {}))
    env["CLAUDE_PROJECT_DIR"] = str(app.proj)
    argv = ["python3", str(HOOKS_DIR / "workflow.py"), "handoff", "--close-prev", VOR, *OPTS]
    res = _run(argv, env)
    assert "CLOSED=no" in res.stdout, (res.stdout, res.stderr)
    assert res.returncode == 1, (res.stdout, res.stderr)
    assert app.calls("hc", "kill") == [], app.calls()


# --- AC-5 -------------------------------------------------------------------

def _close_im_prompt(prompt: str) -> list:
    found = re.findall(r"`(ssh [^`]+)`", prompt)
    assert len(found) == 1, prompt
    return _inner(found[0])


def _pruefe_prompt(prompt: str, app: App) -> None:
    inner = _close_im_prompt(prompt)
    assert not [t for t in inner if t.startswith(("HERDR_ENV=", "HERDR_BIN_PATH="))], inner
    wert = _hc_bin_wert(inner)
    assert wert is not None, inner
    assert os.path.realpath(wert) == os.path.realpath(app.root / "appbin" / "hc"), wert
    assert inner[-3:] == ["handoff", "--close-prev", VOR], inner


def test_ac5_start_mac_uebergibt_neuen_schliess_befehl(tmp_path, monkeypatch):
    app = App(tmp_path, auftrag=False)
    wf, _ = _hooks(monkeypatch, app)
    herdr_app = importlib.import_module("herdr_app")
    seen = []

    def starten_ssh(maschine, ordner, prompt, label, model, plugin):
        seen.append(prompt)
        return "t9z", ""

    monkeypatch.setattr(herdr_app, "starten_ssh", starten_ssh)
    monkeypatch.setattr(wf, "_handoff_own_pane", lambda: VOR)
    monkeypatch.setattr(wf, "_handoff_own_issue", lambda: None)
    ok, why = wf._handoff_start_mac(app.proj, 548, {}, {"quelle": QUELLE},
                                    "/Users/hem/Developer/x")
    assert ok, why
    assert len(seen) == 1
    _pruefe_prompt(seen[0], app)


def test_ac5_try_remote_uebergibt_neuen_schliess_befehl(tmp_path, monkeypatch):
    app = App(tmp_path, auftrag=False)
    wf, bridge = _hooks(monkeypatch, app)
    seen = []

    def start_session_remote(prompt, cwd, label, machine, **kw):
        seen.append(prompt)
        return True, "ok"

    monkeypatch.setattr(bridge, "start_session_remote", start_session_remote)
    monkeypatch.setattr(wf, "_handoff_ort_cfg", lambda: {
        "starter": "/x/starter.sh", "projekt": "p", "maschine": "iMac", "quelle": QUELLE})
    monkeypatch.setattr(wf, "_handoff_ort_query", lambda starter, projekt: ("iMac", "/x"))
    monkeypatch.setattr(wf, "_handoff_own_pane", lambda: VOR)
    monkeypatch.setattr(wf, "_handoff_own_issue", lambda: None)
    monkeypatch.setattr(sys, "platform", "linux")
    ok, why = wf._handoff_try_remote(app.proj, 548, {})
    assert ok, why
    assert len(seen) == 1
    _pruefe_prompt(seen[0], app)
