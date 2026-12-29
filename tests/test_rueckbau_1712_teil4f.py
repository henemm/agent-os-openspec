"""Rückbau #1712, Teil 4f: workflow.py liest keinen Workflow-State mehr.

- `base-ref` meldet den Standardzweig von origin (`origin/HEAD`), sonst `origin/main`,
  auch wenn ein alter Workflow-State einen anderen `base_branch` nennt.
- `_handoff_own_issue` nimmt das Sitzungsregister, sonst die führende Nummer im
  Ordnernamen der Arbeitskopie.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))

import claim_issue  # noqa: E402
import workflow  # noqa: E402


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True,
                   stdin=subprocess.DEVNULL)


def _base_ref(proj: Path) -> str:
    res = subprocess.run([sys.executable, str(HOOKS_DIR / "workflow.py"), "base-ref", "77"],
                         cwd=str(proj), capture_output=True, text=True, timeout=30,
                         env={"PATH": "/usr/bin:/bin", "HOME": str(proj)})
    assert res.returncode == 0, res.stderr
    return res.stdout.strip()


def _proj(tmp_path: Path) -> Path:
    proj = tmp_path / "proj"
    proj.mkdir()
    _git(proj, "init", "-q", ".")
    wf = proj / ".claude" / "workflows"
    wf.mkdir(parents=True)  # alter State mit anderem Basiszweig: wird nicht mehr gelesen
    (wf / "feat-77-x.json").write_text(json.dumps({"name": "feat-77-x", "issue": 77,
                                                   "base_branch": "origin/alt"}))
    return proj


def test_base_ref_without_origin_head_is_main(tmp_path):
    assert _base_ref(_proj(tmp_path)) == "BASE_REF=origin/main"


def test_base_ref_follows_origin_head(tmp_path):
    proj = _proj(tmp_path)
    _git(proj, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")
    assert _base_ref(proj) == "BASE_REF=origin/develop"


@pytest.mark.parametrize("register,name,expected", [
    ("42", "1712-rueckbau-teil4", 42),
    (None, "1712-rueckbau-teil4", 1712),
    (None, "1712", 1712),
    (None, "agent-os-openspec", None),
    (None, "0-null", None),
    (None, "feat-547-x", None),
])
def test_own_issue_from_register_or_folder(monkeypatch, register, name, expected):
    monkeypatch.setattr(claim_issue, "issue_from_register", lambda: register)
    monkeypatch.setattr(claim_issue, "session_name", lambda: name)
    assert workflow._handoff_own_issue() == expected


def test_own_issue_never_raises(monkeypatch):
    def kaputt():
        raise RuntimeError("Register unlesbar")
    monkeypatch.setattr(claim_issue, "issue_from_register", kaputt)
    assert workflow._handoff_own_issue() is None
