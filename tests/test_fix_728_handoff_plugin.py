"""Übergabe-Sitzung startet mit freigeschaltetem Plugin (Issue #728).

Spec: docs/specs/fix-728-handoff-plugin.md (AC-1 bis AC-12; AC-12 nur der automatische Teil,
AC-13 ist ein Echtlauf in phase7).

Vertrag (Spec, Implementation Details):
- `herdr_bridge.ensure_plugin_enabled(cwd) -> str` wirft nie, liefert den Grund.
- Schlüssel aus `~/.claude/plugins/installed_plugins.json` (`plugins` -> `agent-os-openspec@…`
  -> Liste von Einträgen mit `installPath`); bevorzugt der Eintrag, dessen `installPath` der
  aufgelösten Plugin-Wurzel (`Path(herdr_bridge.__file__).resolve().parents[2]`) entspricht.
- Entschieden ist der Schlüssel, wenn er in `~/.claude/settings.json`,
  `<cwd>/.claude/settings.json` oder `<cwd>/.claude/settings.local.json` unter
  `enabledPlugins` steht (true oder false); sonst Merge `enabledPlugins[key] = true` in
  `<cwd>/.claude/settings.local.json`.
- `start_session` ruft `ensure_plugin_enabled(cwd)` vor dem Start in der Herdr-App
  (`herdr-app do space.new`; #1385: der alte Weg `tab create`/`pane split` ist entfernt).

Isolation: HOME zeigt auf tmp_path (Path.home() folgt), Prozess-cwd und CLAUDE_PROJECT_DIR
auf ein tmp-Projekt; das echte ~/.claude wird nie gelesen oder geschrieben. `hc` und
`herdr-app` sind der Stub aus tests/test_herdr_app_uebergabe_1116.py, der jeden Aufruf als
JSON-Zeile in `<STUB_ROOT>/calls.log` protokolliert.
"""

import builtins
import io
import json
import os
import pwd
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import herdr_bridge  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_herdr_app_uebergabe_1116 import CLAUDE, ICH, NEU, STUB  # noqa: E402

KEY = "agent-os-openspec@m"
PLUGIN_ROOT = Path(herdr_bridge.__file__).resolve().parents[2]
REAL_HOME = Path(pwd.getpwuid(os.getuid()).pw_dir)

# --- Fixtures / Helpers ------------------------------------------------------

@pytest.fixture
def env(tmp_path, monkeypatch):
    """Isoliertes HOME, tmp-Projekt als Prozess-cwd, Stub der neuen Herdr-App."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude").mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.chdir(proj)
    for name in ("hc", "herdr-app"):
        exe = tmp_path / "appbin" / name
        exe.parent.mkdir(exist_ok=True)
        exe.write_text(STUB.format(py=sys.executable, neu=NEU))
        exe.chmod(0o755)
    (tmp_path / "sock").write_text("")
    (tmp_path / "welt.json").write_text(json.dumps({"_neu": CLAUDE, ICH: CLAUDE}))
    log = tmp_path / "calls.log"
    monkeypatch.setenv("STUB_ROOT", str(tmp_path))
    monkeypatch.setenv("HC_TERMINAL_ID", ICH)
    monkeypatch.setenv("HC_TERMINAL_SOCKET", str(tmp_path / "sock"))
    monkeypatch.setenv("PATH", str(tmp_path / "appbin") + os.pathsep + os.environ["PATH"])
    for key in ("HERDR_ENV", "HERDR_PANE_ID", "HERDR_BIN_PATH", "HERDR_WORKSPACE_ID",
                "STUB_APP", "OPENSPEC_HANDOFF_PREV_PANE"):
        monkeypatch.delenv(key, raising=False)
    assert Path.home() == home
    return {"home": home, "proj": proj, "log": log, "tmp": tmp_path}


def _registry(home: Path, plugins) -> Path:
    """Registry im Format von installed_plugins.json (v2) schreiben."""
    path = home / ".claude" / "plugins" / "installed_plugins.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"version": 2, "plugins": {
        key: [{"scope": "user", "installPath": str(install), "version": "4.32.3"}]
        for key, install in plugins.items()}}
    path.write_text(json.dumps(data))
    return path


def _target(tmp: Path, name: str = "target") -> Path:
    """Leerer Zielordner (Worktree-artig: `.git` als Datei)."""
    target = tmp / name
    target.mkdir()
    (target / ".git").write_text("gitdir: /nowhere/.git/worktrees/x\n")
    return target


def _local(target: Path) -> Path:
    return target / ".claude" / "settings.local.json"


def _write_json(path: Path, data) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))
    return path


def _snapshot(paths) -> dict:
    snap = {}
    for p in paths:
        if p.exists():
            snap[p] = (p.read_bytes(), p.stat().st_mtime_ns)
    return snap


def _calls(log: Path) -> list:
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text().splitlines() if line.strip()]


def _space_new(log: Path) -> list:
    """Starts in der App: Aufrufe `herdr-app do space.new <json>`."""
    return [c for c in _calls(log) if c[:3] == ["herdr-app", "do", "space.new"]]


def _settings_paths(home: Path, target: Path) -> list:
    return [home / ".claude" / "settings.json",
            target / ".claude" / "settings.json",
            _local(target)]


# --- AC-1 --------------------------------------------------------------------

def test_enables_in_empty_target(env):
    _registry(env["home"], {KEY: PLUGIN_ROOT})
    target = _target(env["tmp"])
    reason = herdr_bridge.ensure_plugin_enabled(str(target))
    assert isinstance(reason, str)
    data = json.loads(_local(target).read_text())
    assert data["enabledPlugins"][KEY] is True


# --- AC-2 --------------------------------------------------------------------

def test_merge_preserves_existing_keys(env):
    _registry(env["home"], {KEY: PLUGIN_ROOT})
    target = _target(env["tmp"])
    before = {"env": {"OPENSPEC_ACTIVE_WORKFLOW": "x", "OTHER": "y"},
              "permissions": {"allow": ["Bash(ls:*)"]},
              "enabledPlugins": {"other@z": False}}
    _write_json(_local(target), before)
    herdr_bridge.ensure_plugin_enabled(str(target))
    after = json.loads(_local(target).read_text())
    assert after["env"] == before["env"]
    assert after["permissions"] == before["permissions"]
    assert after["enabledPlugins"]["other@z"] is False
    assert after["enabledPlugins"][KEY] is True
    assert set(after) == set(before)


# --- AC-3 --------------------------------------------------------------------

@pytest.mark.parametrize("where", ["user", "project", "local"])
def test_explicit_false_is_respected(env, where):
    _registry(env["home"], {KEY: PLUGIN_ROOT})
    target = _target(env["tmp"])
    paths = _settings_paths(env["home"], target)
    chosen = paths[["user", "project", "local"].index(where)]
    _write_json(chosen, {"enabledPlugins": {KEY: False}})
    before = _snapshot(paths)
    reason = herdr_bridge.ensure_plugin_enabled(str(target))
    assert isinstance(reason, str)
    assert _snapshot(paths) == before
    assert json.loads(chosen.read_text())["enabledPlugins"][KEY] is False
    if where != "local":
        assert not _local(target).exists()


# --- AC-4 --------------------------------------------------------------------

@pytest.mark.parametrize("where", ["user", "project", "local"])
def test_already_true_no_change(env, where):
    _registry(env["home"], {KEY: PLUGIN_ROOT})
    target = _target(env["tmp"])
    paths = _settings_paths(env["home"], target)
    chosen = paths[["user", "project", "local"].index(where)]
    _write_json(chosen, {"enabledPlugins": {KEY: True}})
    before = _snapshot(paths)
    reason = herdr_bridge.ensure_plugin_enabled(str(target))
    assert isinstance(reason, str)
    assert _snapshot(paths) == before
    if where != "local":
        assert not _local(target).exists()


# --- AC-5 --------------------------------------------------------------------

def test_no_registry_or_entry_writes_nothing(env):
    target = _target(env["tmp"])
    # (a) keine Registry
    reason = herdr_bridge.ensure_plugin_enabled(str(target))
    assert isinstance(reason, str)
    assert not _local(target).exists()
    # (b) Registry ohne agent-os-openspec@-Schlüssel
    _registry(env["home"], {"other-plugin@m": PLUGIN_ROOT})
    reason = herdr_bridge.ensure_plugin_enabled(str(target))
    assert isinstance(reason, str)
    assert not _local(target).exists()


# --- AC-6 --------------------------------------------------------------------

def test_ambiguous_keys_do_nothing_and_installpath_wins(env):
    target = _target(env["tmp"])
    # (a) zwei Schlüssel, keiner mit passendem installPath -> nichts
    _registry(env["home"], {"agent-os-openspec@x": env["tmp"] / "nope-a",
                            "agent-os-openspec@y": env["tmp"] / "nope-b"})
    reason = herdr_bridge.ensure_plugin_enabled(str(target))
    assert isinstance(reason, str)
    assert not _local(target).exists()
    # (b) genau einer mit installPath == Plugin-Wurzel -> dieser Schlüssel
    target2 = _target(env["tmp"], "target2")
    _registry(env["home"], {"agent-os-openspec@x": env["tmp"] / "nope-a",
                            "agent-os-openspec@y": PLUGIN_ROOT})
    herdr_bridge.ensure_plugin_enabled(str(target2))
    plugins = json.loads(_local(target2).read_text())["enabledPlugins"]
    assert plugins.get("agent-os-openspec@y") is True
    assert "agent-os-openspec@x" not in plugins


# --- AC-7 --------------------------------------------------------------------

@pytest.mark.parametrize("content", [b"{ kaputt", b'["liste", 1]'])
def test_broken_json_left_untouched(env, content):
    _registry(env["home"], {KEY: PLUGIN_ROOT})
    target = _target(env["tmp"])
    local = _local(target)
    local.parent.mkdir(parents=True)
    local.write_bytes(content)
    reason = herdr_bridge.ensure_plugin_enabled(str(target))
    assert isinstance(reason, str)
    assert local.read_bytes() == content


# --- AC-8 --------------------------------------------------------------------

def test_never_raises_and_start_continues(env, monkeypatch):
    # (a) Registry unlesbar (Ordner statt Datei) -> kein Fehler, nichts geschrieben
    reg = env["home"] / ".claude" / "plugins" / "installed_plugins.json"
    reg.mkdir(parents=True)
    target = _target(env["tmp"])
    reason = herdr_bridge.ensure_plugin_enabled(str(target))
    assert isinstance(reason, str)
    assert not _local(target).exists()
    # (b) Zielordner nicht beschreibbar -> kein Fehler
    reg.rmdir()
    _registry(env["home"], {KEY: PLUGIN_ROOT})
    locked = _target(env["tmp"], "locked")
    (locked / ".claude").mkdir()
    (locked / ".claude").chmod(0o500)
    try:
        reason = herdr_bridge.ensure_plugin_enabled(str(locked))
        assert isinstance(reason, str)
    finally:
        (locked / ".claude").chmod(0o700)
    # (c) start_session fängt eine Ausnahme aus ensure_plugin_enabled ab
    seen = []

    def boom(cwd):
        seen.append(str(cwd))
        raise RuntimeError("kaputt")

    monkeypatch.setattr(herdr_bridge, "ensure_plugin_enabled", boom, raising=False)
    ok, _ = herdr_bridge.start_session("weiter", str(target))
    assert seen == [str(target)], "start_session ruft ensure_plugin_enabled nicht auf"
    assert ok is True
    assert len(_space_new(env["log"])) == 1, _calls(env["log"])


# --- AC-9 --------------------------------------------------------------------

def test_start_session_calls_ensure_before_app_start(env, monkeypatch):
    seen = []

    def recorder(cwd):
        # Zum Zeitpunkt des Aufrufs darf noch kein Start in der App gelaufen sein.
        seen.append((str(cwd), len(_space_new(env["log"]))))
        return "test"

    monkeypatch.setattr(herdr_bridge, "ensure_plugin_enabled", recorder, raising=False)
    x = _target(env["tmp"], "x")
    ok, _ = herdr_bridge.start_session("p", str(x))
    assert ok is True
    starts = _space_new(env["log"])
    assert len(starts) == 1 and json.loads(starts[0][3])["folder"] == str(x), starts
    assert seen == [(str(x), 0)], seen


# --- AC-10 -------------------------------------------------------------------

def test_log_line_written(env):
    _registry(env["home"], {KEY: PLUGIN_ROOT})
    target = _target(env["tmp"])
    ok, _ = herdr_bridge.start_session("p", str(target))
    assert ok is True
    log = env["proj"] / ".claude" / herdr_bridge.PP_LOG_FILE
    assert log.exists()
    lines = [line.split(" ", 1)[1] for line in log.read_text().splitlines() if " " in line]
    plugin_lines = [line for line in lines
                    if line.startswith("handoff:") and "Plugin" in line]
    assert plugin_lines, lines
    assert any(KEY in line and "eingeschaltet" in line for line in plugin_lines), plugin_lines


# --- AC-11 -------------------------------------------------------------------

def test_home_is_isolated(env):
    assert Path.home() == env["home"]
    assert os.environ["HOME"] == str(env["home"])
    assert REAL_HOME != env["home"]
    _registry(env["home"], {KEY: PLUGIN_ROOT})
    target = _target(env["tmp"])

    touched = []
    real_open, real_io_open, real_os_open = builtins.open, io.open, os.open

    def rec_open(file, *a, **k):
        touched.append(str(file))
        return real_open(file, *a, **k)

    def rec_io_open(file, *a, **k):
        touched.append(str(file))
        return real_io_open(file, *a, **k)

    def rec_os_open(path, *a, **k):
        touched.append(str(path))
        return real_os_open(path, *a, **k)

    builtins.open, io.open, os.open = rec_open, rec_io_open, rec_os_open
    try:
        herdr_bridge.ensure_plugin_enabled(str(target))
    finally:
        builtins.open, io.open, os.open = real_open, real_io_open, real_os_open
    real_claude = str(REAL_HOME / ".claude")
    leaks = [p for p in touched if p.startswith(real_claude)]
    assert not leaks, leaks
    # Registry wurde unter dem tmp-HOME gelesen und das Ziel unter tmp geschrieben.
    assert json.loads(_local(target).read_text())["enabledPlugins"][KEY] is True
    assert str(_local(target)).startswith(str(env["tmp"]))


# --- AC-12 (automatischer Teil) ----------------------------------------------

def test_real_enabled_state_in_settings_file(env):
    """Realistische Registry (Marketplace-Schlüssel, Projekt-Scope) und Worktree ohne
    Freischaltung, mit vorhandener Workflow-Zeile in settings.local.json."""
    real_key = "agent-os-openspec@agent-os-openspec"
    path = env["home"] / ".claude" / "plugins" / "installed_plugins.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({"version": 2, "plugins": {
        real_key: [{"scope": "project", "projectPath": str(env["tmp"] / "anderes"),
                    "installPath": str(PLUGIN_ROOT), "version": "4.32.3"}],
        "anderes-plugin@m": [{"scope": "user", "installPath": "/x", "version": "1"}],
    }}))
    worktree = _target(env["tmp"], "worktree")
    _write_json(_local(worktree), {"env": {"OPENSPEC_ACTIVE_WORKFLOW": "fix-728"}})
    reason = herdr_bridge.ensure_plugin_enabled(str(worktree))
    assert isinstance(reason, str) and reason
    data = json.loads(_local(worktree).read_text())
    assert data["enabledPlugins"] == {real_key: True}
    assert data["env"]["OPENSPEC_ACTIVE_WORKFLOW"] == "fix-728"
