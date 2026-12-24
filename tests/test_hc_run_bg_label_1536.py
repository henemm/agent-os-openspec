"""Starts ohne Fenster tragen das Label herdr.space — #1536.

Spec: docs/specs/fast/hc-run-bg-label-1536.md (AC-1 bis AC-5).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
BASH_GATE = HOOKS_DIR / "bash_gate.py"
sys.path.insert(0, str(HOOKS_DIR))

import herdr_env  # noqa: E402

LABELS = ("--label herdr.space=sp<neu>", '--label where="<Name> / 1"')
RICHTIG = ('hc run --bg --no-parent --keep --label herdr.space=sp1 '
           '--label where="x / 1" --cwd /tmp claude "Auftrag"')


def test_ac1_hinweis_nennt_beide_labels(monkeypatch):
    monkeypatch.setenv("HC_TERMINAL_ID", "t11")
    monkeypatch.delenv("HERDR_ENV", raising=False)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", "/x/" + "y" * 200)
    text = herdr_env.start_hinweis()
    for teil in LABELS:
        assert teil in text, teil
    assert "hc run --bg --no-parent" in text
    assert len(text) <= 800, len(text)


def test_ac2_leitstand_nennt_beide_labels():
    text = (REPO_ROOT / "core" / "agents" / "leitstand.md").read_text(encoding="utf-8")
    for teil in LABELS:
        assert teil in text, teil


def _gate(command: str, tmp_path: Path) -> subprocess.CompletedProcess:
    (tmp_path / ".git").mkdir(exist_ok=True)
    (tmp_path / ".claude").mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items()
           if k not in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK")}
    env["CLAUDE_PROJECT_DIR"] = str(tmp_path)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    return subprocess.run([sys.executable, str(BASH_GATE)], cwd=str(tmp_path), env=env,
                          capture_output=True, text=True, timeout=60)


def test_ac3_ohne_label_wird_abgelehnt(tmp_path):
    for cmd in ('hc run --bg --no-parent --cwd /tmp claude "Auftrag"',
                'cd /tmp && hc run --bg claude "x"'):
        proc = _gate(cmd, tmp_path)
        assert proc.returncode == 2, (cmd, proc.stderr)
        assert "herdr.space=" in proc.stderr and "--label" in proc.stderr, proc.stderr


def test_ac4_ssh_form_wird_abgelehnt(tmp_path):
    proc = _gate("ssh mbp 'hc run --bg --no-parent --cwd /tmp claude \"x\"'", tmp_path)
    assert proc.returncode == 2, proc.stderr
    assert "herdr.space=" in proc.stderr


def test_ac5_mit_label_und_erwaehnungen_frei(tmp_path):
    for cmd in (RICHTIG, "ssh mbp '" + RICHTIG.replace('"', '\\"') + "'",
                'echo "hc run --bg claude"',
                'git commit --allow-empty -m "hc run --bg claude ohne Label"',
                'gh issue comment 1 --body "hc run --bg claude"'):
        proc = _gate(cmd, tmp_path)
        assert proc.returncode == 0, (cmd, proc.stderr)
