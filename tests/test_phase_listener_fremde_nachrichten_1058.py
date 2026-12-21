"""Regressionstest fuer Issue #1058: Nachrichten anderer Claude-Sitzungen
(`<cross-session-message ...>` und `<hc from="...">`) duerfen im
phase_listener keine Stichwort-Auswertung ausloesen (Stop, Weiter, approved).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

WF = "wf-1058"


def _make_project(tmp_path: Path, *, stop_lock: bool = False) -> Path:
    (tmp_path / ".git").mkdir()
    wf_dir = tmp_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / f"{WF}.json").write_text(json.dumps({
        "name": WF, "workflow_type": "feature",
        "current_phase": "phase3_spec", "spec_approved": False,
    }))
    if stop_lock:
        (tmp_path / ".claude" / "stop_lock.json").write_text(json.dumps({"enabled": True}))
    return tmp_path


def _run(project: Path, prompt: str) -> subprocess.CompletedProcess:
    # #1368: nie das echte `hc` fragen; die Attrappe protokolliert jeden Aufruf.
    bin_ = project / "_bin"
    bin_.mkdir(exist_ok=True)
    (bin_ / "hc").write_text(f'#!/bin/sh\necho "$*" >> "{project}/hc_calls"\nexit 1\n')
    (bin_ / "hc").chmod(0o755)
    env = dict(os.environ)
    env.update({"CLAUDE_PROJECT_DIR": str(project), "OPENSPEC_ACTIVE_WORKFLOW": WF,
                "HOME": str(project / "_home"), "PATH": f"{bin_}:{os.environ['PATH']}"})
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "phase_listener.py")],
        input=json.dumps({"prompt": prompt}), capture_output=True, text=True,
        env=env, cwd=str(project),
    )


def _lock(project: Path) -> bool:
    f = project / ".claude" / "stop_lock.json"
    return f.exists() and json.loads(f.read_text()).get("enabled", False)


def _approved(project: Path) -> bool:
    return json.loads((project / ".claude" / "workflows" / f"{WF}.json").read_text())["spec_approved"]


def _msg(form: str, text: str) -> str:
    if form == "cross":
        return f'<cross-session-message from="x">{text}</cross-session-message>'
    return f'<hc from="t3 lead">{text}</hc>'


FORMS = ["cross", "hc"]


@pytest.mark.parametrize("form", FORMS)
def test_ac1_ac2_fremde_nachricht_setzt_keinen_stop_lock(tmp_path, form):
    p = _make_project(tmp_path)
    assert _run(p, _msg(form, "Danke fürs Anhalten")).returncode == 0
    assert _lock(p) is False


@pytest.mark.parametrize("form", FORMS)
def test_ac3_fremde_nachricht_weiter_loest_lock_nicht(tmp_path, form):
    p = _make_project(tmp_path, stop_lock=True)
    assert _run(p, _msg(form, "weiter")).returncode == 0
    assert _lock(p) is True


def test_ac4_po_stop_und_weiter_wirken_wie_bisher(tmp_path):
    p = _make_project(tmp_path)
    _run(p, "stop")
    assert _lock(p) is True
    _run(p, "weiter")
    assert _lock(p) is False


@pytest.mark.parametrize("form", FORMS)
def test_ac5_fremde_nachricht_approved_setzt_keine_freigabe(tmp_path, form):
    p = _make_project(tmp_path)
    assert _run(p, _msg(form, "approved")).returncode == 0
    assert _approved(p) is False
    assert not (p / "hc_calls").exists(), "ohne Repo-Namen kein hc-Aufruf (#1368)"


@pytest.mark.parametrize("form", FORMS)
def test_fremde_nachricht_gilt_als_notification_turn(form):
    """Beide Formen sind harness-injizierte Turns (Marker-Liste, #46/#141).

    Seit #754 faengt die Halt-Teilsatz-Regel die meisten Faelle schon ab; der
    Marker ist die zweite, von der Satzbau-Regel unabhaengige Absicherung.
    """
    sys.path.insert(0, str(HOOKS_DIR))
    import phase_listener
    assert phase_listener._is_notification_turn(_msg(form, "weiter")) is True
