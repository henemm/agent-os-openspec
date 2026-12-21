"""Abbruch entfernt die Uebergabe-Datei (Issue #752).

Spec: docs/specs/fast/fix-752-abandon-uebergabe-datei.md (AC-1, AC-2; AC-3 ist Doku).

- `abandon` entfernt `.claude/workflows/_handoff/<workflow>.md` des eigenen Workflows,
  Uebergabe-Dateien anderer Workflows bleiben liegen, der Workflow wird archiviert.
- `closed-elsewhere` entfernt die Uebergabe-Datei ebenfalls.
- Ein Fehler beim Entfernen haelt den Abbruch nicht an.

In-Process wie tests/test_closed_elsewhere_755.py: State und Archiv in tmp_path,
gh-Abgleich und Claim-Freigabe gemockt.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WF_NAME = "fix-752-abandon-wf"
OTHER_NAME = "feat-999-anderer-wf"


def _wf():
    if str(HOOKS_DIR) not in sys.path:
        sys.path.insert(0, str(HOOKS_DIR))
    import workflow  # noqa: PLC0415
    return workflow


@pytest.fixture
def proj(tmp_path, monkeypatch):
    root = tmp_path / "proj"
    (root / ".git").mkdir(parents=True)
    wf_dir = root / ".claude" / "workflows"
    (wf_dir / "_archive").mkdir(parents=True)
    (wf_dir / "_log").mkdir()
    handoff_dir = wf_dir / "_handoff"
    handoff_dir.mkdir()
    data = {
        "name": WF_NAME,
        "workflow_type": "bug",
        "current_phase": "phase6_implement",
        "spec_file": "docs/specs/x.md",
        "spec_approved": True,
        "test_artifacts": [],
        "red_test_done": True,
        "phase_transitions": [],
        "phase_log": [],
        "issue_claim": {"status": "aktiv", "comment_id": 1},
    }
    (wf_dir / f"{WF_NAME}.json").write_text(json.dumps(data))
    (wf_dir / ".active").symlink_to(f"{WF_NAME}.json")
    own = handoff_dir / f"{WF_NAME}.md"
    other = handoff_dir / f"{OTHER_NAME}.md"
    own.write_text("# Uebergabe eigen\n")
    other.write_text("# Uebergabe fremd\n")
    for key in ("HERDR_PANE_ID", "HERDR_SOCKET_PATH"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", WF_NAME)
    monkeypatch.setenv("HOME", str(tmp_path / "_home"))
    monkeypatch.chdir(root)
    wf = _wf()
    monkeypatch.setattr(wf, "_reconcile_spec_in_main", lambda *a, **k: "nein")
    monkeypatch.setattr(wf, "_herdr", lambda *a, **k: None)
    monkeypatch.setattr(wf, "_claim_release",
                        lambda data, name: data.update(issue_claim={"status": "freigegeben"}))
    return root, wf, own, other


def _archive_file(root):
    return root / ".claude" / "workflows" / "_archive" / f"{WF_NAME}.json"


def _state_file(root):
    return root / ".claude" / "workflows" / f"{WF_NAME}.json"


def _call(wf, name, args, capsys):
    fn = wf.COMMANDS[name]
    code = 0
    try:
        fn(args)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    out = capsys.readouterr()
    return code, out.out, out.err


# --- AC-1 ------------------------------------------------------------------

def test_ac1_abandon_removes_own_handoff(proj, capsys):
    root, wf, own, other = proj
    code, out, err = _call(wf, "abandon", ["--reason", "Test #752"], capsys)
    assert code == 0, err
    assert not own.exists(), "Uebergabe-Datei des abgebrochenen Workflows liegt noch"
    assert other.exists(), "Uebergabe-Datei eines anderen Workflows wurde entfernt"
    assert not _state_file(root).exists()
    archived = json.loads(_archive_file(root).read_text())
    assert archived["status"] == "abandoned"


def test_ac1_abandon_survives_remove_error(proj, monkeypatch, capsys):
    root, wf, own, _ = proj
    import handoff_file  # noqa: PLC0415

    def boom(name):
        raise OSError("kaputt")

    monkeypatch.setattr(handoff_file, "remove_handoff", boom)
    code, out, err = _call(wf, "abandon", ["--reason", "Test #752"], capsys)
    assert code == 0, err
    assert json.loads(_archive_file(root).read_text())["status"] == "abandoned"
    assert not _state_file(root).exists()


# --- AC-2 ------------------------------------------------------------------

def test_ac2_closed_elsewhere_removes_handoff(proj, monkeypatch, capsys):
    root, wf, own, other = proj
    monkeypatch.setattr(wf, "_reconcile_issue_closed", lambda *a, **k: "ja", raising=False)
    monkeypatch.setattr(wf, "_reconcile_pr_merged", lambda *a, **k: "ja")
    code, out, err = _call(wf, "closed-elsewhere", [], capsys)
    assert code == 0, err
    assert not own.exists(), "Uebergabe-Datei nach closed-elsewhere noch vorhanden"
    assert other.exists()
    archived = json.loads(_archive_file(root).read_text())
    assert archived["status"] == "completed_elsewhere"
