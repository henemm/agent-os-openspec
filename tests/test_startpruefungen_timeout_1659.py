"""#1659: Egress- und Singleton-Prüfung bekommen unter hoher Last genug Zeit."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _grenzen(datei, skript, argument=None):
    hooks = json.loads(datei.read_text())["hooks"]["PreToolUse"]
    treffer = []
    for eintrag in hooks:
        for hook in eintrag["hooks"]:
            teile = hook["command"].replace('"', "").split(skript)
            if len(teile) == 2 and (argument is None or teile[1].strip().endswith(argument)):
                treffer.append(hook["timeout"])
    assert treffer
    return treffer


def test_plugin_egress_guard_30s():
    assert _grenzen(ROOT / "hooks" / "hooks.json", "secret_egress_guard.py") == [30]


def test_plugin_singleton_guard_30s():
    assert _grenzen(ROOT / "hooks" / "hooks.json", "session_singleton_guard.py", "guard") == [30]


def test_cloud_egress_guard_30s():
    assert _grenzen(ROOT / ".claude" / "settings.json", "secret_egress_guard.py") == [30]


def test_cloud_singleton_guard_30s():
    assert _grenzen(ROOT / ".claude" / "settings.json", "session_singleton_guard.py", "guard") == [30]
