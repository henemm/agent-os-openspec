"""Chronik-Dateien machen den Dialog-Nachweis nicht ungültig (Issue #1456).

Spec: docs/specs/fast/fix-1456-chronik-stempel.md (AC-1 bis AC-6).

Alle Szenarien laufen in echten temporären Git-Repos; `adversary_dialog.py` läuft als
echter Unterprozess mit cwd im Test-Repo und bereinigter Umgebung.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HOOKS_DIR = Path(__file__).resolve().parent.parent / "core" / "hooks"
AD_PY = HOOKS_DIR / "adversary_dialog.py"
WF = "fix-1456-chronik-test"
DIALOG_REL = f"docs/artifacts/{WF}/adversary-dialog.md"
CHRONICLE = '  chronicle_paths: ["stand.md"]\n'
CHANGED = "Prüfling seit dem Dialog geändert"

DIALOG = f"""# Adversary Dialog — {WF}
Spec: docs/specs/feat-x.md

## Checkliste
- [x] AC-1: Verhalten belegt — Beweis: Testlauf
  Code reference: app.py:1
- [x] AC-2: Chronik belegt — Beweis: Testlauf
  Code reference: stand.md:1

## Dialog

### Runde 1
**Adversary:** Angriff 1
**Implementierer:** Beweis 1

### Runde 2
**Adversary:** Angriff 2
**Implementierer:** Beweis 2

## Verdict
**VERIFIED**
"""

PROBE = f"""
import json, sys
sys.path.insert(0, {str(HOOKS_DIR)!r})
import adversary_dialog as ad
wf = json.load(open(".claude/workflows/{WF}.json"))
deviating, rebase = ad._deviating_entries(wf)
print(json.dumps({{"deviating": [rel for _h, rel in deviating],
                  "base": bool(rebase), "due": ad.recheck_due(wf)}}))
"""


def _env(proj: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("GIT_", "CLAUDE_", "OPENSPEC_", "HERDR_"))
           and k != "PYTHONPATH"}
    env.update(CLAUDE_PROJECT_DIR=str(proj), OPENSPEC_ACTIVE_WORKFLOW=WF,
               HOME=str(proj / "_home"), OPENSPEC_ISSUE_CLAIM="0")
    return env


def _run(proj: Path, *cmd: str) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(proj), env=_env(proj), capture_output=True,
                          text=True, timeout=60)


def _git(proj: Path, *args: str) -> None:
    res = _run(proj, "git", "-c", "user.email=t@example.invalid", "-c", "user.name=T",
               "-c", "commit.gpgsign=false", *args)
    assert res.returncode == 0, f"git {args}: {res.stdout}{res.stderr}"


def _validate(proj: Path) -> "tuple[bool, str]":
    res = _run(proj, sys.executable, str(AD_PY), "validate", DIALOG_REL)
    return res.returncode == 0, res.stdout + res.stderr


def _probe(proj: Path) -> dict:
    res = _run(proj, sys.executable, "-c", PROBE)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout)


def _project(proj: Path, chronicle: str = "") -> Path:
    """Repo mit app.py (eigene Änderung auf `feature`) und stand.md, Dialog gestempelt."""
    _git(proj, "init", "-q", "-b", "main")
    (proj / "_home").mkdir()
    (proj / ".gitignore").write_text(".claude/\n_home/\n")
    (proj / "openspec.yaml").write_text(
        "adversary_coverage_gate:\n  enabled: true\n" + chronicle)
    (proj / "app.py").write_text("x = 1\n")
    (proj / "stand.md").write_text("Chronik 41\n")
    _git(proj, "add", "-A")
    _git(proj, "commit", "-q", "-m", "base")
    _git(proj, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(proj, "checkout", "-q", "-b", "feature")
    (proj / "app.py").write_text("x = 2\n")

    workflows = proj / ".claude" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / f"{WF}.json").write_text(json.dumps({
        "name": WF, "workflow_type": "feature", "current_phase": "phase7_validate",
        "created": "2026-12-16T09:00:00", "adversary_verdict": "VERIFIED",
        "adversary_results": [{"at": "2026-12-16T10:00:00", "verdict": "VERIFIED",
                               "source": "qa_gate"}],
        "test_artifacts": [{"type": "adversary_dialog", "path": DIALOG_REL,
                            "description": "Adversary Dialog Protokoll",
                            "phase": "phase6b_adversary"}],
    }))
    (proj / ".claude" / "active_workflow").write_text(WF)

    artifact = proj / DIALOG_REL
    artifact.parent.mkdir(parents=True)
    artifact.write_text(DIALOG)
    res = _run(proj, sys.executable, str(AD_PY), "stamp", DIALOG_REL)
    assert res.returncode == 0, res.stdout + res.stderr
    _git(proj, "add", "-A")
    _git(proj, "commit", "-q", "-m", "Arbeit und Nachweis")
    ok, msg = _validate(proj)
    assert ok, f"frischer Nachweis muss gelten: {msg}"
    return proj


def _assert_changed(proj: Path, rel: str) -> None:
    ok, msg = _validate(proj)
    assert not ok and f"{CHANGED}: {rel}" in msg, msg


def test_ac1_named_chronicle_change_keeps_evidence_valid(tmp_path):
    proj = _project(tmp_path, CHRONICLE)
    (proj / "stand.md").write_text("Chronik 42\n")
    ok, msg = _validate(proj)
    assert ok, msg


@pytest.mark.parametrize("chronicle", ["", "  chronicle_paths: []\n"])
def test_ac2_without_value_change_needs_new_dialog(tmp_path, chronicle):
    proj = _project(tmp_path, chronicle)
    (proj / "stand.md").write_text("Chronik 42\n")
    _assert_changed(proj, "stand.md")


def test_ac3_code_file_is_never_exempt(tmp_path):
    proj = _project(tmp_path, '  chronicle_paths: ["*"]\n')
    (proj / "stand.md").write_text("Chronik 42\n")
    ok, msg = _validate(proj)
    assert ok, f"das Muster muss für stand.md greifen: {msg}"
    (proj / "app.py").write_text("x = 3\n")
    _assert_changed(proj, "app.py")
    assert _probe(proj)["deviating"] == ["app.py"]


def test_ac3_chronicle_link_to_code_file_is_not_exempt(tmp_path):
    proj = _project(tmp_path, CHRONICLE)
    (proj / "stand.md").unlink()
    (proj / "stand.md").symlink_to("app.py")
    _assert_changed(proj, "stand.md")


@pytest.mark.parametrize("unreadable", [False, True], ids=["deleted", "unreadable"])
def test_ac4_missing_chronicle_invalidates_evidence(tmp_path, unreadable):
    proj = _project(tmp_path, CHRONICLE)
    (proj / "stand.md").unlink()
    if unreadable:  # Ordner statt Datei: Lesefehler, auch wenn der Test als root läuft
        (proj / "stand.md").mkdir()
    _assert_changed(proj, "stand.md")
    assert _probe(proj)["deviating"] == ["stand.md"]


def test_ac5_chronicle_is_no_deviation_for_recheck(tmp_path):
    proj = _project(tmp_path, CHRONICLE)
    (proj / "stand.md").write_text("Chronik 42\n")
    assert _probe(proj) == {"deviating": [], "base": True, "due": False}


def test_ac5_without_value_recheck_is_due(tmp_path):
    proj = _project(tmp_path)
    (proj / "stand.md").write_text("Chronik 42\n")
    assert _probe(proj) == {"deviating": ["stand.md"], "base": True, "due": True}


@pytest.mark.parametrize("value", ['"stand.md"', "{stand.md: true}", "42",
                                   '["stand.md", 42]', '["stand.md", null]'])
def test_ac6_invalid_value_exempts_nothing(tmp_path, value):
    proj = _project(tmp_path, f"  chronicle_paths: {value}\n")
    (proj / "stand.md").write_text("Chronik 42\n")
    _assert_changed(proj, "stand.md")
    assert _probe(proj)["deviating"] == ["stand.md"]
