"""Tests für Config-API und Status-Anzeige (Issue #14)."""

import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))


# --- Scope Config ---

class TestScopeConfig:
    def test_defaults_without_config(self, tmp_path, monkeypatch):
        import config_loader
        monkeypatch.setattr(config_loader, "load_config", lambda: {})
        max_loc, excludes = config_loader.get_scope_loc_config()
        assert max_loc == 250
        assert excludes == config_loader.DEFAULT_LOC_EXCLUDE_PATTERNS

    def test_reads_from_yaml_config(self, tmp_path, monkeypatch):
        import config_loader
        monkeypatch.setattr(config_loader, "load_config", lambda: {
            "scope_guard": {
                "max_loc_delta": 400,
                "loc_exclude_patterns": [r"\.po$", r"\.strings$"],
            }
        })
        max_loc, excludes = config_loader.get_scope_loc_config()
        assert max_loc == 400
        assert r"\.po$" in excludes

    def test_ac6_test_loc_defaults_without_config(self, tmp_path, monkeypatch):
        """AC-6: get_scope_test_loc_config() liefert Defaults ohne Projekt-Config."""
        import re as _re
        import config_loader

        def _matches(patterns, path):
            return any(_re.search(p, path) for p in patterns)

        # a) Gar keine Config
        monkeypatch.setattr(config_loader, "load_config", lambda: {})
        max_test_loc, test_patterns = config_loader.get_scope_test_loc_config()
        assert max_test_loc == 500
        assert test_patterns, "Default-Testpfad-Patterns duerfen nicht leer sein"

        # b) Bestehende Config mit scope_guard, aber ohne die neuen Keys
        #    (z.B. gregor_zwanzig-Stand) → ebenfalls Defaults
        monkeypatch.setattr(config_loader, "load_config", lambda: {
            "scope_guard": {"max_loc_delta": 250, "loc_exclude_patterns": [r"\.po$"]}
        })
        max_test_loc2, test_patterns2 = config_loader.get_scope_test_loc_config()
        assert max_test_loc2 == 500
        assert test_patterns2 == test_patterns

        # Default-Patterns erkennen uebliche Testpfade ...
        for path in ("tests/test_foo.py", "pkg/foo_test.py",
                     "app/__tests__/foo.js", "src/bar.test.ts", "src/bar.spec.ts"):
            assert _matches(test_patterns, path), f"{path} sollte als Testpfad gelten"

        # ... und lassen Produktivcode in Ruhe
        for path in ("src/foo.py", "core/hooks/edit_gate.py", "src/latest.ts"):
            assert not _matches(test_patterns, path), f"{path} ist kein Testpfad"


# --- Status mit loc_limit_override ---

class TestStatusLocOverride:
    def test_status_shows_override(self, tmp_path):
        wf_dir = tmp_path / ".claude" / "workflows"
        wf_dir.mkdir(parents=True)
        log_dir = tmp_path / ".claude" / "workflows" / "_log"
        log_dir.mkdir(parents=True)
        wf_data = {
            "name": "test-wf",
            "workflow_type": "feature",
            "current_phase": "phase6_implement",
            "spec_file": None,
            "spec_approved": False,
            "context_file": None,
            "affected_files": [],
            "test_artifacts": [],
            "is_new_ui": False,
            "red_test_done": False,
            "ui_test_red_done": False,
            "green_approved": False,
            "adversary_verdict": None,
            "phase_transitions": [],
            "fix_loop_iterations": 0,
            "phase_log": [],
            "loc_delta_current": "+312",
            "loc_limit_override": "500",
        }
        (wf_dir / "test-wf.json").write_text(json.dumps(wf_data))
        env = dict(os.environ)
        env["CLAUDE_PROJECT_DIR"] = str(tmp_path)
        env["OPENSPEC_ACTIVE_WORKFLOW"] = "test-wf"
        result = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "workflow.py"), "status"],
            capture_output=True, text=True, env=env, cwd=str(tmp_path),
        )
        assert result.returncode == 0
        assert "/500" in result.stdout
        assert "override" in result.stdout
