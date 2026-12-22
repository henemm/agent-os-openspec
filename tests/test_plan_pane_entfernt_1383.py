"""Plan-Anzeige des alten herdr entfernt (#1383, Epic #1217).

Prueft, dass der Plan-Pane-Mechanismus (Fenster "Workflow", `plan --watch`)
entfernt ist, die geteilten Helfer aber bleiben und die alten CLI-Modi
weiterhin still mit Exit 0 enden.
"""
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = ROOT / "core" / "hooks"
BRIDGE = HOOKS_DIR / "herdr_bridge.py"

ENTFERNT = [
    "open_plan_pane",
    "open_plan_pane_for_active",
    "plan_pane_enabled",
    "run_plan_pane",
    "run_plan_pane_close",
    "_pp_open",
    "_pp_sweep",
    "_pp_spawn_watcher",
]
BLEIBT = [
    "_pp_log",
    "_pp_call",
    "_pp_flock",
    "_pp_quick",
    "_pp_store",
    "_pp_list",
    "_pp_tokens",
    "plan_pane_settings",
]


@pytest.fixture(scope="module")
def bridge():
    sys.path.insert(0, str(HOOKS_DIR))
    try:
        return importlib.import_module("herdr_bridge")
    finally:
        sys.path.remove(str(HOOKS_DIR))


@pytest.mark.parametrize("name", ENTFERNT)
def test_ac1_plan_pane_teile_entfernt(bridge, name):
    assert not hasattr(bridge, name), f"herdr_bridge.{name} ist noch vorhanden"


@pytest.mark.parametrize("name", BLEIBT)
def test_ac2_geteilte_helfer_bleiben(bridge, name):
    assert callable(getattr(bridge, name, None)), f"herdr_bridge.{name} fehlt"


def test_ac2_machines_bleibt(bridge):
    assert "machines" in bridge.plan_pane_settings()


def _clean_env(tmp_path):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("HERDR", "CLAUDE", "OPENSPEC"))}
    env["PATH"] = "/usr/bin:/bin"
    env["HOME"] = str(tmp_path)
    return env


@pytest.mark.parametrize("mode", ["plan-pane", "plan-pane-close"])
def test_ac1_alte_cli_modi_still_exit0(tmp_path, mode):
    proc = subprocess.run(
        [sys.executable, str(BRIDGE), mode],
        cwd=tmp_path, env=_clean_env(tmp_path),
        capture_output=True, text=True, timeout=30,
    )
    assert proc.returncode == 0
    assert proc.stdout == ""
    assert proc.stderr == ""
    # Keine Wirkung: keine Datei im Arbeitsverzeichnis/HOME angelegt.
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("datei", ["workflow.py", "session_banner.py"])
def test_ac3_kein_plan_pane_aufruf(datei):
    text = (HOOKS_DIR / datei).read_text(encoding="utf-8")
    assert "open_plan_pane" not in text
    assert "_queue_open_plan_pane" not in text


def test_ac3_kein_plan_watch():
    text = (HOOKS_DIR / "workflow.py").read_text(encoding="utf-8")
    assert "_plan_watch" not in text


@pytest.mark.parametrize("datei", ["hooks/hooks.json", ".claude/settings.json"])
def test_ac4_session_end_hook_entfernt(datei):
    text = (ROOT / datei).read_text(encoding="utf-8")
    data = json.loads(text)
    assert "plan-pane-close" not in text
    # Andere SessionEnd-Hooks bleiben.
    assert data.get("hooks", {}).get("SessionEnd"), "SessionEnd-Hooks fehlen ganz"


def test_ac5_config_plan_pane_aufgeraeumt():
    yaml = pytest.importorskip("yaml")
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    pp = cfg["herdr"]["plan_pane"]
    assert "enabled" not in pp
    assert "ratio" not in pp
    assert "machines" in pp


def test_ac5_e2e_skript_entfernt():
    assert not (ROOT / "scripts" / "e2e_plan_pane.sh").exists()
