"""RED-Tests fuer Issue #134: Freigabe-Marker `user_approved_validation_<name>`
war bislang eine leere Datei, geprueft nur auf Existenz. Ein Marker, der seinen
Workflow ueberlebt, entsperrte damit jeden spaeteren Workflow desselben Namens
beim ersten Code-Edit — ohne dass ein Mensch die neuen Aenderungen gesehen hat.

Diese Tests decken die Bindung des Markers an den `created`-Zeitstempel des
aktuell lebenden `pending_validation_<name>.json`-Locks ab (Spec:
docs/specs/fix-134-approval-marker-binding.md, AC-1 bis AC-7). Sie MUESSEN
fehlschlagen, solange `post_implementation_gate.py` nur `approval_path.exists()`
prueft und `phase_listener.py` den Marker per `touch()` leer schreibt.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
sys.path.insert(0, str(HOOKS_DIR))


def _make_project(tmp_path: Path, phase: str = "phase6_implement",
                   wf_name: str = "wf-134") -> tuple[Path, str]:
    """Main-Repo (.git als DIR -> kein Worktree) mit aktivem Workflow."""
    (tmp_path / ".git").mkdir()
    wf_dir = tmp_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / f"{wf_name}.json").write_text(json.dumps({
        "name": wf_name,
        "workflow_type": "feature",
        "current_phase": phase,
        "created": _WF_CREATED,
    }))
    return tmp_path, wf_name


_WF_CREATED = "2026-09-30T10:00:00.000000"


def _lock_path(project: Path, wf_name: str) -> Path:
    return project / ".claude" / f"pending_validation_{wf_name}.json"


def _marker_path(project: Path, wf_name: str) -> Path:
    return project / ".claude" / f"user_approved_validation_{wf_name}"


def _write_lock(project: Path, wf_name: str, created: float,
                workflow_created: str = _WF_CREATED) -> Path:
    path = _lock_path(project, wf_name)
    path.write_text(json.dumps({
        "workflow": wf_name, "workflow_created": workflow_created,
        "created": created, "created_iso": "irrelevant",
    }))
    return path


def _write_marker(project: Path, wf_name: str, content: str) -> Path:
    path = _marker_path(project, wf_name)
    path.write_text(content)
    return path


def _run_gate(project: Path, wf_name: str, file_path: str = "src/foo.py") -> subprocess.CompletedProcess:
    payload = json.dumps({"tool_input": {"file_path": file_path}})
    full_env = dict(os.environ)
    full_env.update({
        "CLAUDE_PROJECT_DIR": str(project),
        "OPENSPEC_ACTIVE_WORKFLOW": wf_name,
    })
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "post_implementation_gate.py")],
        input=payload, capture_output=True, text=True, env=full_env, cwd=str(project),
    )


def _run_listener(project: Path, wf_name: str, prompt: str) -> subprocess.CompletedProcess:
    payload = json.dumps({"prompt": prompt})
    full_env = dict(os.environ)
    full_env.update({
        "CLAUDE_PROJECT_DIR": str(project),
        "OPENSPEC_ACTIVE_WORKFLOW": wf_name,
    })
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "phase_listener.py")],
        input=payload, capture_output=True, text=True, env=full_env, cwd=str(project),
    )


def _gate_events(project: Path) -> list[dict]:
    path = project / ".claude" / "gate-events.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


class TestGateIgnoresLockAndMarker1491:
    """#1491: Das Gate sperrt nie mehr wegen fehlendem „go“; Lock und Marker
    eines frueheren Laufs bleiben unberuehrt, ein neuer Lock entsteht nicht."""

    import pytest

    @pytest.mark.parametrize("lock_created, marker", [
        (None, None), (None, "12345.0"), (1000.0, None),
        (1000.0, "999.0"), (555.5, "555.5"),
    ])
    def test_gate_allows_and_leaves_files_untouched(self, tmp_path, lock_created, marker):
        project, wf = _make_project(tmp_path)
        lock = _write_lock(project, wf, created=lock_created) if lock_created else None
        mark = _write_marker(project, wf, marker) if marker else None
        before = {p: p.read_bytes() for p in (lock, mark) if p}

        result = _run_gate(project, wf)

        assert result.returncode == 0, result.stderr
        assert "BLOCKED" not in result.stderr
        assert {p: p.read_bytes() for p in before} == before
        if lock is None:
            assert not _lock_path(project, wf).exists(), "Gate legt keinen Lock mehr an"
        assert _gate_events(project) == []


class TestAC6GreenApprovalWritesLockTimestamp:
    def test_ac6_green_approval_writes_lock_created_value_into_marker(self, tmp_path):
        project, wf = _make_project(tmp_path)
        _write_lock(project, wf, created=987654.321)

        result = _run_listener(project, wf, "go")

        assert result.returncode == 0
        marker_path = _marker_path(project, wf)
        assert marker_path.exists()
        assert marker_path.read_text().strip() == str(987654.321), (
            "Marker-Inhalt muss der created-Wert des Locks sein, kein leerer Touch"
        )


class TestAC7GreenApprovalWithoutLockWritesNoMarker:
    def test_ac7_green_approval_without_lock_writes_no_marker(self, tmp_path):
        project, wf = _make_project(tmp_path)
        assert not _lock_path(project, wf).exists()

        result = _run_listener(project, wf, "go")

        assert result.returncode == 0
        assert not _marker_path(project, wf).exists(), (
            "Ohne lebenden Lock darf kein Marker entstehen (fail-closed)"
        )
        wf_state = json.loads((project / ".claude" / "workflows" / f"{wf}.json").read_text())
        assert wf_state.get("green_approved") is True, (
            "GREEN-Freigabe selbst bleibt im State wirksam, nur das Gate entsperrt sich nicht automatisch"
        )
