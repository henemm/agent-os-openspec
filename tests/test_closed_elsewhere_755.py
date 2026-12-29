"""Anderswo abgeschlossene Workflows (Issue #755).

Spec: docs/specs/fast/fix-755-anderswo-abgeschlossen.md (AC-1 bis AC-5).

- `reconcile` meldet `ISSUE_CLOSED=ja|nein|unbekannt`; bei geschlossenem Issue und
  gemergtem PR schlaegt er `SUGGEST_COMMAND=workflow.py closed-elsewhere` vor.
- `closed-elsewhere` prueft selbst und archiviert mit `status: completed_elsewhere`.
- `abandon` bleibt unveraendert.

In-Process: die Abgleich-Funktionen `_reconcile_issue_closed` und
`_reconcile_pr_merged` sind gemockt, State und Archiv liegen in tmp_path.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WF_NAME = "fix-755-elsewhere-wf"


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
    for key in ("HERDR_PANE_ID", "HERDR_SOCKET_PATH"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    monkeypatch.setenv("OPENSPEC_ACTIVE_WORKFLOW", WF_NAME)
    monkeypatch.setenv("HOME", str(tmp_path / "_home"))
    monkeypatch.chdir(root)
    wf = _wf()
    monkeypatch.setattr(wf, "_reconcile_spec_in_main", lambda *a, **k: "nein", raising=False)
    monkeypatch.setattr(wf, "_herdr", lambda *a, **k: None)
    released = []
    monkeypatch.setattr(wf, "_claim_release",
                        lambda data, name: released.append(name) or data.update(
                            issue_claim={"status": "freigegeben"}))
    return root, wf, released


def _state_file(root):
    return root / ".claude" / "workflows" / f"{WF_NAME}.json"


def _archive_file(root):
    return root / ".claude" / "workflows" / "_archive" / f"{WF_NAME}.json"


def _mock(monkeypatch, wf, issue, pr):
    monkeypatch.setattr(wf, "_reconcile_issue_closed", lambda *a, **k: issue, raising=False)
    monkeypatch.setattr(wf, "_reconcile_pr_merged", lambda *a, **k: pr)


def _kv(text):
    out = {}
    for line in text.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def _cmd(wf, name):
    table = getattr(wf, "COMMANDS", None)
    assert isinstance(table, dict), "Befehlstabelle COMMANDS fehlt"
    assert name in table, f"Befehl {name} fehlt in der Befehlstabelle"
    return table[name]


def _call(wf, name, args, capsys):
    fn = _cmd(wf, name)
    code = 0
    try:
        fn(args)
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
    out = capsys.readouterr()
    return code, out.out, out.err


# --- AC-1 ------------------------------------------------------------------


# --- AC-2 ------------------------------------------------------------------


def test_ac2_issue_closed_unknown_on_gh_error(proj, monkeypatch):
    root, wf, _ = proj
    assert hasattr(wf, "_reconcile_issue_closed"), "_reconcile_issue_closed fehlt"

    def boom(*a, **k):
        raise FileNotFoundError("gh")
    monkeypatch.setattr(subprocess, "run", boom)
    assert wf._reconcile_issue_closed(root, "755") == "unbekannt"

    def failing(*a, **k):
        return subprocess.CompletedProcess(a, 1, "", "error")
    monkeypatch.setattr(subprocess, "run", failing)
    assert wf._reconcile_issue_closed(root, "755") == "unbekannt"
    assert wf._reconcile_issue_closed(root, None) == "unbekannt"


# --- AC-3 ------------------------------------------------------------------


# --- AC-4 ------------------------------------------------------------------


# --- AC-5 ------------------------------------------------------------------

