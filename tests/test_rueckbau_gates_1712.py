"""#1712 (Epic #1709): eigenständige Edit-/Stop-/Skill-/Agent-Gates entfernt.

Geprüft wird der Nutzen, nicht nur das Fehlen:
- das Plugin registriert keines der Gates mehr (sonst liefe ein fehlendes
  Skript mit Exit 2 = Sperre bei jedem Edit),
- ein Copy-Modus-Projekt mit altem Stand verliert beim `--update` genau diese
  Einträge; eigene Hooks und die übrigen Framework-Hooks bleiben.
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

import setup as setup_py  # noqa: E402

RETIRED = ("edit_gate.py", "tdd_enforcement.py", "post_implementation_gate.py",
           "footer_gate.py", "skill_gate.py", "agent_spawn_gate.py")


def _commands(hooks: dict) -> list:
    return [h["command"] for groups in hooks.values() for g in groups for h in g["hooks"]]


def test_plugin_registriert_keine_entfernten_gates():
    hooks = json.loads((REPO_ROOT / "hooks" / "hooks.json").read_text())["hooks"]
    for cmd in _commands(hooks):
        assert not any(name in cmd for name in RETIRED), cmd
    for name in RETIRED:
        assert not (REPO_ROOT / "core" / "hooks" / name).exists(), name


def test_cloud_settings_registrieren_keine_entfernten_gates():
    settings = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text())
    for cmd in _commands(settings.get("hooks", {})):
        assert not any(name in cmd for name in RETIRED), cmd


def _hook(name, args=""):
    return {"type": "command",
            "command": f'python3 "${{CLAUDE_PROJECT_DIR}}/.claude/hooks/{name}"{args}'}


def test_copy_modus_update_entfernt_alte_gate_eintraege(tmp_path):
    hooks_dir = tmp_path / ".claude" / "hooks"
    hooks_dir.mkdir(parents=True)
    for f in (REPO_ROOT / "core" / "hooks").glob("*.py"):
        (hooks_dir / f.name).write_text("")
    for name in RETIRED:  # alte Kopien bleiben im Projekt liegen
        (hooks_dir / name).write_text("")
    eigener = {"type": "command", "command": "python3 /opt/mein/hook.py"}
    alt = {
        "permissions": {"allow": ["Bash"]},
        "hooks": {
            "PreToolUse": [
                {"matcher": "Edit|Write|MultiEdit",
                 "hooks": [_hook("worktree_write_guard.py"), _hook("edit_gate.py"),
                           _hook("tdd_enforcement.py"), _hook("post_implementation_gate.py"),
                           eigener]},
                {"matcher": "Skill", "hooks": [_hook("skill_gate.py")]},
                {"matcher": "Agent|Task", "hooks": [_hook("agent_spawn_gate.py")]},
            ],
            "Stop": [{"hooks": [_hook("footer_gate.py"), _hook("klartext_gate.py")]}],
        },
    }
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps(alt))

    setup_py.merge_missing_copy_mode_hooks(tmp_path, [])

    neu = json.loads((tmp_path / ".claude" / "settings.json").read_text())
    cmds = _commands(neu["hooks"])
    for name in RETIRED:
        assert not any(name in c for c in cmds), name
    assert "python3 /opt/mein/hook.py" in cmds
    assert any("worktree_write_guard.py" in c for c in cmds)
    assert any("klartext_gate.py" in c for c in cmds)
    assert neu["permissions"] == {"allow": ["Bash"]}
    matchers = [g.get("matcher") for g in neu["hooks"]["PreToolUse"]]
    assert "Skill" not in matchers and "Agent|Task" not in matchers
