"""#1445: `setup.py --plugin-mode` räumt alte `${CLAUDE_PLUGIN_ROOT}`-Hook-Einträge weg."""

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import setup as setup_py  # noqa: E402

ROOT = "${CLAUDE_PLUGIN_ROOT}/core/hooks"


def _alt(cmd):
    return {"type": "command", "command": cmd}


def _alte_settings():
    eigener = _alt("python3 /opt/mein/hook.py")
    return {
        "permissions": {"allow": ["Bash"], "deny": [], "ask": []},
        "env": {"X": "1"},
        "enabledPlugins": {"anderes@m": True},
        "hooks": {
            "PreToolUse": [
                {"matcher": "Bash", "hooks": [_alt(f"python3 {ROOT}/bash_gate.py"),
                                             _alt(f"{ROOT}/edit_gate.py --x 1")]},
                {"matcher": "Edit", "hooks": [_alt(f"python3 {ROOT}/edit_gate.py"), eigener]},
            ],
            "Stop": [{"hooks": [_alt(f"python3 {ROOT}/stop.py")]}],
        },
    }


def _lauf(tmp_path, settings):
    claude = tmp_path / ".claude"
    claude.mkdir(exist_ok=True)
    (claude / "settings.json").write_text(json.dumps(settings))
    setup_py.install_plugin_mode(tmp_path, [])
    return claude / "settings.json"


def test_alte_eintraege_weg_eigene_und_rest_bleiben(tmp_path, capsys):
    path = _lauf(tmp_path, _alte_settings())
    capsys.readouterr()
    raw = path.read_text()
    assert "CLAUDE_PLUGIN_ROOT" not in raw
    data = json.loads(raw)
    # AC-2: leere Gruppen/Ereignisse fallen weg, Projekt-Hook bleibt in gemischter Gruppe
    assert data["hooks"] == {"PreToolUse": [{"matcher": "Edit",
                                             "hooks": [_alt("python3 /opt/mein/hook.py")]}]}
    # AC-3
    assert data["permissions"] == {"allow": ["Bash"], "deny": [], "ask": []}
    assert data["env"] == {"X": "1"}
    assert data["enabledPlugins"]["anderes@m"] is True
    assert data["enabledPlugins"]["agent-os-openspec@henemm-private"] is True


def test_leerer_hooks_schluessel_faellt_weg(tmp_path, capsys):
    s = _alte_settings()
    s["hooks"] = {"Stop": s["hooks"]["Stop"]}
    data = json.loads(_lauf(tmp_path, s).read_text())
    capsys.readouterr()
    assert "hooks" not in data


def test_zweiter_lauf_aendert_nichts(tmp_path, capsys):
    path = _lauf(tmp_path, _alte_settings())
    erst = path.read_text()
    mtime = path.stat().st_mtime_ns
    setup_py.install_plugin_mode(tmp_path, [])
    capsys.readouterr()
    assert path.read_text() == erst
    assert path.stat().st_mtime_ns == mtime


def test_nicht_lesbare_datei_bleibt(tmp_path, capsys):
    claude = tmp_path / ".claude"
    claude.mkdir()
    (claude / "settings.json").write_text("{kaputt")
    setup_py.install_plugin_mode(tmp_path, [])
    capsys.readouterr()
    assert (claude / "settings.json").read_text() == "{kaputt"


def test_als_prozess(tmp_path):
    claude = tmp_path / ".claude"
    claude.mkdir()
    (claude / "settings.json").write_text(json.dumps(_alte_settings()))
    r = subprocess.run([sys.executable, str(REPO_ROOT / "setup.py"), "--plugin-mode",
                        str(tmp_path)], capture_output=True, text=True, timeout=60)
    assert "CLAUDE_PLUGIN_ROOT" not in (claude / "settings.json").read_text(), r.stdout + r.stderr
