"""#1656: Die Startprüfung für Teilagenten bekommt auch unter hoher Last genug Zeit."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _hook_timeout() -> int:
    hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text())["hooks"]
    treffer = [
        hook["timeout"]
        for eintrag in hooks["PreToolUse"]
        for hook in eintrag["hooks"]
        if hook["command"].endswith("/agent_spawn_gate.py")
    ]
    assert len(treffer) == 1
    return treffer[0]


def test_ac1_zeitgrenze_betraegt_30_sekunden():
    assert _hook_timeout() == 30


def test_ac2_nach_der_zaehl_kappe_bleiben_20_sekunden_reserve():
    quelle = (ROOT / "core" / "hooks" / "agent_spawn_gate.py").read_text()
    kappe = float(re.search(r"^RECORD_TIMEOUT_S\s*=\s*([\d.]+)", quelle, re.M).group(1))
    assert _hook_timeout() - kappe >= 20
