"""ship.py setzt im Direkt-Weg den Spec-Gate-Trailer selbst (#789) — AC-1 bis AC-5.

Spec: docs/specs/fast/fix-789-direkt-spec-gate.md

Echtes Git-Repo im tmp-Ordner, `origin/main` als Remote-Ref; nur die Auflösung des
ausgelieferten Workflow-States (`_shipping_workflow`) wird ersetzt bzw. für AC-4 über
echte State-Dateien geprüft.
"""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ship = _load("ship_789", "scripts/ship.py")
gate = _load("ci_spec_gate_789", "scripts/ci_spec_gate.py")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                          text=True).stdout


@pytest.fixture
def repo(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "t@example.com")
    _git(tmp_path, "config", "user.name", "t")
    (tmp_path / "a.py").write_text("x = 1\n")
    _git(tmp_path, "add", "a.py")
    _git(tmp_path, "commit", "-q", "-m", "base")
    _git(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(tmp_path, "switch", "-q", "-c", "feat")
    (tmp_path / "a.py").write_text("x = 2\n")
    _git(tmp_path, "commit", "-qam", "fix: kleine Aenderung")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _log(repo: Path) -> str:
    return _git(repo, "log", "--format=%B", "origin/main..HEAD")


def _count(repo: Path) -> int:
    return int(_git(repo, "rev-list", "--count", "origin/main..HEAD").strip())


def test_ac1_direct_sets_trailer(repo, monkeypatch):
    monkeypatch.setattr(ship, "_shipping_workflow",
                        lambda: {"name": "d", "workflow_type": "direct", "issue": 42})
    ship.ensure_direct_trailer("main")
    log = _log(repo)
    assert "Spec-Gate: skip Direkt-Weg #42" in log
    m = gate.TRAILER_RE.search(log)
    assert m and "Direkt-Weg #42" in m.group(1)
    assert _count(repo) == 2


def test_ac2_existing_trailer_no_extra_commit(repo, monkeypatch):
    monkeypatch.setattr(ship, "_shipping_workflow",
                        lambda: {"name": "d", "workflow_type": "direct", "issue": 42})
    ship.ensure_direct_trailer("main")
    ship.ensure_direct_trailer("main")
    assert _count(repo) == 2


@pytest.mark.parametrize("wf_type", ["feature-fast", "feature"])
def test_ac3_other_types_untouched(repo, monkeypatch, wf_type):
    monkeypatch.setattr(ship, "_shipping_workflow",
                        lambda: {"name": "f", "workflow_type": wf_type, "issue": 7})
    ship.ensure_direct_trailer("main")
    assert _count(repo) == 1
    assert "Spec-Gate" not in _log(repo)


def test_ac1b_without_issue_uses_name(repo, monkeypatch):
    monkeypatch.setattr(ship, "_shipping_workflow",
                        lambda: {"name": "mini-doku", "workflow_type": "direct"})
    ship.ensure_direct_trailer("main")
    assert "Spec-Gate: skip Direkt-Weg mini-doku" in _log(repo)


def test_ac4_archived_direct_with_open_ship(repo, monkeypatch):
    """Kein aktiver Workflow, aber archivierter Direkt-Workflow mit offener Auslieferung."""
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    _git(repo, "branch", "-m", "worktree-d-789")  # F002: Workflow nur mit passendem Branch
    _archive(repo, "d-789", "direct", 789)
    wf = ship._shipping_workflow()
    assert wf and wf.get("workflow_type") == "direct" and wf.get("issue") == 789
    ship.ensure_direct_trailer("main")
    assert "Spec-Gate: skip Direkt-Weg #789" in _log(repo)


def _archive(repo: Path, name: str, wf_type: str, issue: int, mtime: "float | None" = None):
    arch = repo / ".claude" / "workflows" / "_archive"  # wie workflow._archive_dir
    arch.mkdir(parents=True, exist_ok=True)
    f = arch / f"{name}.json"
    f.write_text(json.dumps({"name": name, "workflow_type": wf_type, "issue": issue,
                             "phase": "phase8_complete", "ship_status": "open"}))
    if mtime is not None:
        import os
        os.utime(f, (mtime, mtime))


def test_ac6_foreign_newer_direct_archive_ignored(repo, monkeypatch):
    """F002: fremdes, juengeres Direkt-Archiv + eigener Feature-Branch -> kein Vermerk."""
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    _git(repo, "branch", "-m", "worktree-feature-500-gross")
    _archive(repo, "feature-500-gross", "feature-fast", 500, mtime=1_000_000)
    _archive(repo, "fremd-600", "direct", 600, mtime=2_000_000)
    wf = ship._shipping_workflow()
    assert wf and wf.get("name") == "feature-500-gross"
    ship.ensure_direct_trailer("main")
    assert _count(repo) == 1 and "Spec-Gate" not in _log(repo)


def _active(repo: Path, name: str, wf_type: str, issue: int):
    d = repo / ".claude" / "workflows"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps({"name": name, "workflow_type": wf_type,
                                                "issue": issue, "phase": "phase8_complete"}))


def test_810_active_workflow_matches_random_worktree_branch(repo, monkeypatch):
    """#810: Worktree-Branch ohne Workflow-Namen und ohne Issue-Nummer, aber der aktive
    Workflow der Sitzung ist ein Direkt-Workflow -> Vermerk wird gesetzt."""
    _git(repo, "branch", "-m", "worktree-melodic-prancing-wilkes")
    _active(repo, "fix-810-direkt", "direct", 810)
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", "fix-810-direkt")
    wf = ship._shipping_workflow()
    assert wf and wf.get("name") == "fix-810-direkt"
    ship.ensure_direct_trailer("main")
    assert "Spec-Gate: skip Direkt-Weg #810" in _log(repo)


def test_810_no_match_says_so_on_stderr(repo, monkeypatch, capsys):
    """#810: kein passender Workflow -> Hinweis auf stderr statt Schweigen."""
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    _archive(repo, "fremd-600", "direct", 600)
    assert ship._shipping_workflow() is None
    assert "Spec-Gate-Vermerk" in capsys.readouterr().err


def test_ac6_no_matching_workflow_no_trailer(repo, monkeypatch):
    """F002: nur fremder Direkt-Workflow, Branch `feat` passt zu nichts -> kein Vermerk."""
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    _archive(repo, "fremd-600", "direct", 600)
    assert ship._shipping_workflow() is None
    ship.ensure_direct_trailer("main")
    assert _count(repo) == 1


def test_ac6_own_direct_archive_matching_branch(repo, monkeypatch):
    """F002: eigenes Direkt-Archiv + passender Branch -> Vermerk, trotz juengerem fremden."""
    monkeypatch.delenv("OPENSPEC_ACTIVE_WORKFLOW", raising=False)
    _git(repo, "branch", "-m", "worktree-fix-789-klein")
    _archive(repo, "fix-789-klein", "direct", 789, mtime=1_000_000)
    _archive(repo, "fremd-600", "direct", 600, mtime=2_000_000)
    ship.ensure_direct_trailer("main")
    assert "Spec-Gate: skip Direkt-Weg #789" in _log(repo)


def test_ac7_no_own_commits_no_marker(repo, monkeypatch):
    """F001: HEAD steht auf origin/<base> -> kein leerer Vermerk-PR."""
    monkeypatch.setattr(ship, "_shipping_workflow",
                        lambda: {"name": "d", "workflow_type": "direct", "issue": 42})
    _git(repo, "reset", "-q", "--hard", "origin/main")
    ship.ensure_direct_trailer("main")
    assert _count(repo) == 0


def test_ac5_no_workflow_no_commit(repo, monkeypatch):
    monkeypatch.setattr(ship, "_shipping_workflow", lambda: None)
    ship.ensure_direct_trailer("main")
    assert _count(repo) == 1


def test_ac5_missing_base_ref_fail_open(repo, monkeypatch):
    monkeypatch.setattr(ship, "_shipping_workflow",
                        lambda: {"name": "d", "workflow_type": "direct", "issue": 42})
    ship.ensure_direct_trailer("gibt-es-nicht")
    assert _count(repo) == 1


def test_staged_changes_stay_staged_and_out_of_marker_commit(repo, monkeypatch):
    """Vermerk-Commit nimmt nichts aus dem Index mit; gestagte Datei bleibt gestagt."""
    monkeypatch.setattr(ship, "_shipping_workflow",
                        lambda: {"name": "d", "workflow_type": "direct", "issue": 42})
    (repo / "lose.py").write_text("y = 1\n")
    _git(repo, "add", "lose.py")
    ship.ensure_direct_trailer("main")
    assert _count(repo) == 2
    assert "Spec-Gate: skip Direkt-Weg #42" in _log(repo)
    assert _git(repo, "show", "--name-only", "--format=", "HEAD").strip() == ""
    assert _git(repo, "diff", "--cached", "--name-only").split() == ["lose.py"]
