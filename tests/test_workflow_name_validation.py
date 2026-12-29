"""Tests für Workflow-Namen-Validierung (Issue #14)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import workflow as wf_module


# --- _validate_name ---

class TestValidateName:
    def test_traversal_rejected(self):
        with pytest.raises(SystemExit):
            wf_module._validate_name("../../etc/x")

    def test_glob_star_rejected(self):
        with pytest.raises(SystemExit):
            wf_module._validate_name("feat*")

    def test_glob_question_rejected(self):
        with pytest.raises(SystemExit):
            wf_module._validate_name("feat?")

    def test_empty_name_rejected(self):
        with pytest.raises(SystemExit):
            wf_module._validate_name("")

    def test_too_long_rejected(self):
        with pytest.raises(SystemExit):
            wf_module._validate_name("a" * 65)

    def test_valid_names_accepted(self):
        # Darf NICHT werfen
        wf_module._validate_name("my-feature-01")
        wf_module._validate_name("FEAT_001")
        wf_module._validate_name("a")
        wf_module._validate_name("a" * 64)

    def test_slash_rejected(self):
        with pytest.raises(SystemExit):
            wf_module._validate_name("foo/bar")

    def test_dot_dot_rejected(self):
        with pytest.raises(SystemExit):
            wf_module._validate_name("..foo")


class TestCmdStartCallsValidate(object):
    """Subprocess-Test: cmd_start ruft _validate_name auf."""

    def test_start_traversal_exits(self, tmp_path):
        env = dict(os.environ)
        env["CLAUDE_PROJECT_DIR"] = str(tmp_path)
        (tmp_path / ".git").mkdir()
        result = subprocess.run(
            [sys.executable, str(HOOKS_DIR / "workflow.py"), "start", "../../etc/x"],
            capture_output=True, text=True, env=env,
        )
        assert result.returncode != 0
        assert "INVALID" in result.stderr
