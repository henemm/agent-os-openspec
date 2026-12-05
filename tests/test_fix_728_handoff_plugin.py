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
- `start_session` ruft `ensure_plugin_enabled(cwd)` vor `tab create` bzw. `pane split`.

Isolation: HOME zeigt auf tmp_path (Path.home() folgt), Prozess-cwd und CLAUDE_PROJECT_DIR
auf ein tmp-Projekt; das echte ~/.claude wird nie gelesen oder geschrieben. herdr ist ein
Fake-Binary, das jeden Aufruf als JSON-Zeile in FAKE_HERDR_LOG protokolliert.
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

KEY = "agent-os-openspec@m"
PLUGIN_ROOT = Path(herdr_bridge.__file__).resolve().parents[2]
PANE = "pane-own"
NEW_PANE = "pane-new"
NEW_TAB = "w1:t2"
WS = "w1"
REAL_HOME = Path(pwd.getpwuid(os.getuid()).pw_dir)

FAKE_HERDR = """#!{py}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_HERDR_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
kind = args[:2]
if kind == ["tab", "create"]:
    print(json.dumps({{"result": {{"tab": {{"tab_id": "{tab}"}},
                                   "root_pane": {{"pane_id": "{new}"}}}}}}))
    sys.exit(0)
if kind == ["pane", "split"]:
    print(json.dumps({{"result": {{"pane": {{"pane_id": "{new}"}}}}}}))
    sys.exit(0)
sys.exit(0)
"""


# --- Fixtures / Helpers ------------------------------------------------------

@pytest.fixture
def env(tmp_path, monkeypatch):
    """Isoliertes HOME, tmp-Projekt als Prozess-cwd, gefälschtes herdr."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    proj = tmp_path / "proj"
    (proj / ".git").mkdir(parents=True)
    (proj / ".claude").mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(proj))
    monkeypatch.chdir(proj)
    fake = tmp_path / "bin" / "herdr-fake-728"
    fake.parent.mkdir()
    fake.write_text(FAKE_HERDR.format(py=sys.executable, tab=NEW_TAB, new=NEW_PANE))
    fake.chmod(0o755)
    log = tmp_path / "herdr_calls.log"
    monkeypatch.setenv("FAKE_HERDR_LOG", str(log))
    monkeypatch.setenv("HERDR_ENV", "1")
    monkeypatch.setenv("HERDR_PANE_ID", PANE)
    monkeypatch.setenv("HERDR_BIN_PATH", str(fake))
    monkeypatch.delenv("HERDR_WORKSPACE_ID", raising=False)
    monkeypatch.delenv("OPENSPEC_HANDOFF_PREV_PANE", raising=False)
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
    assert any(c[:2] == ["pane", "run"] for c in _calls(env["log"])), _calls(env["log"])


# --- AC-9 --------------------------------------------------------------------

def test_start_session_calls_ensure_for_tab_and_split(env, monkeypatch):
    seen = []

    def recorder(cwd):
        # Zum Zeitpunkt des Aufrufs darf noch kein tab create / pane split gelaufen sein.
        kinds = [c[:2] for c in _calls(env["log"])]
        seen.append((str(cwd), list(kinds)))
        return "test"

    monkeypatch.setattr(herdr_bridge, "ensure_plugin_enabled", recorder, raising=False)
    x = _target(env["tmp"], "x")
    y = _target(env["tmp"], "y")

    # Tab-Weg
    monkeypatch.setenv("HERDR_WORKSPACE_ID", WS)
    ok, _ = herdr_bridge.start_session("p", str(x))
    assert ok is True
    tabs = [c for c in _calls(env["log"]) if c[:2] == ["tab", "create"]]
    assert len(tabs) == 1 and tabs[0][tabs[0].index("--cwd") + 1] == str(x)
    assert len(seen) == 1, seen
    assert seen[0][0] == str(x)
    assert ["tab", "create"] not in seen[0][1]

    # Split-Weg
    env["log"].unlink()
    seen.clear()
    monkeypatch.delenv("HERDR_WORKSPACE_ID")
    ok, _ = herdr_bridge.start_session("p", str(y))
    assert ok is True
    splits = [c for c in _calls(env["log"]) if c[:2] == ["pane", "split"]]
    assert len(splits) == 1 and splits[0][splits[0].index("--cwd") + 1] == str(y)
    assert len(seen) == 1, seen
    assert seen[0][0] == str(y)
    assert ["pane", "split"] not in seen[0][1]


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
