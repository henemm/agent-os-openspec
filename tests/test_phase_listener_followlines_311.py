"""RED-Tests fuer Issue #311 (Befunde F001, F006, F007, F008 aus #277).

Ein Test pro Acceptance Criterion der Spec
docs/specs/fix-311-freigabe-folgezeilen.md:

- F001: Einschraenkungen in Folgezeilen heben die Freigabe heute nicht auf
  (AC-1..3, AC-7, AC-8).
- F007: Bedingungs-/Zeitwoerter fehlen in NEGATION_WORDS (AC-4).
- F006/F008 (AC-11 Spec #170, AC-13 Kommentar in bash_gate.py): Wortlaut-Tests seit
  #827 gestrichen.

Die Tests steuern `core/hooks` des Worktrees per subprocess an (Wegwerf-
Projekt, .git als DIR), nicht die installierte Plugin-Fassung.

Regressionsschutz (beschreiben bestehendes Verhalten, duerfen vor der
Implementierung gruen sein): AC-5, AC-6, AC-9, AC-10, AC-12.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"

WF = "wf-311"

F007_MESSAGES = [
    "go, falls Henning zustimmt",
    "go, sobald CI gruen",
    "go, bevor wir mergen",
    "go, solange Tests laufen",
    "go, sofern möglich",
    "go, unless broken",
    "go, until Friday",
    "go, once CI is green",
]


# --------------------------------------------------------------------------
# Helfer (Stil aus test_phase_listener_restrictions_277.py)
# --------------------------------------------------------------------------

def _make_project(tmp_path: Path, phase: str, *, config_yaml: "str | None" = None,
                  lock_age_s: "float | None" = None,
                  marker_content: "str | None" = None) -> Path:
    """Main-Repo (.git als DIR) mit aktivem Workflow, bewusst ohne spec_file."""
    (tmp_path / ".git").mkdir(parents=True)
    wf_dir = tmp_path / ".claude" / "workflows"
    wf_dir.mkdir(parents=True)
    (wf_dir / f"{WF}.json").write_text(json.dumps({
        "name": WF,
        "workflow_type": "feature",
        "current_phase": phase,
        "spec_approved": False,
        "green_approved": False,
    }))
    if config_yaml is not None:
        (tmp_path / "openspec.yaml").write_text(config_yaml)
    if lock_age_s is not None:
        (tmp_path / ".claude" / f"pending_validation_{WF}.json").write_text(json.dumps({
            "workflow": WF,
            "workflow_created": None,
            "created": time.time() - lock_age_s,
        }))
    if marker_content is not None:
        (tmp_path / ".claude" / f"user_approved_validation_{WF}").write_text(marker_content)
    return tmp_path


def _env(project: Path, active: "str | None" = WF) -> dict:
    env = dict(os.environ)
    env.pop("CLAUDE_TOOL_INPUT", None)
    env.pop("OPENSPEC_FRAMEWORK", None)
    env["CLAUDE_PROJECT_DIR"] = str(project)
    if active:
        env["OPENSPEC_ACTIVE_WORKFLOW"] = active
    else:
        env.pop("OPENSPEC_ACTIVE_WORKFLOW", None)
    return env


def _run_listener(project: Path, prompt: str,
                  active: "str | None" = WF) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(HOOKS_DIR / "phase_listener.py")],
        input=json.dumps({"prompt": prompt}), capture_output=True, text=True,
        env=_env(project, active), cwd=str(project),
    )


def _state(project: Path) -> dict:
    return json.loads((project / ".claude" / "workflows" / f"{WF}.json").read_text())


def _marker(project: Path) -> Path:
    return project / ".claude" / f"user_approved_validation_{WF}"


def _token_file(project: Path) -> Path:
    # Pfad wie override_token._get_token_file(): <root>/.claude/user_override_token.json
    return project / ".claude" / "user_override_token.json"


def _has_token(project: Path) -> bool:
    path = _token_file(project)
    if not path.exists():
        return False
    data = json.loads(path.read_text())
    return "__global__" in data.get("tokens", {})  # ohne Workflow (#1712, Teil 4h)


def _json_stdout(res: subprocess.CompletedProcess) -> dict:
    """stdout muss genau ein parsbares JSON-Objekt sein."""
    try:
        obj = json.loads(res.stdout)
    except json.JSONDecodeError:
        pytest.fail(
            "stdout ist kein einzelnes JSON-Objekt (Rueckmeldung erreicht den "
            f"Nutzer nicht). stdout={res.stdout!r} stderr={res.stderr!r}"
        )
    assert isinstance(obj, dict), f"stdout ist kein JSON-Objekt: {obj!r}"
    return obj


def _system_message(res: subprocess.CompletedProcess) -> str:
    obj = _json_stdout(res)
    assert isinstance(obj.get("systemMessage"), str) and obj["systemMessage"].strip(), (
        f"systemMessage fehlt oder leer: {obj!r}"
    )
    return obj["systemMessage"]


def _assert_no_green(tmp_path: Path, message: str) -> None:
    project = _make_project(tmp_path, "phase6_implement", lock_age_s=60)
    res = _run_listener(project, message)
    assert res.returncode == 0
    assert _state(project).get("green_approved") is False, (
        f"{message!r} setzte green_approved (stderr={res.stderr!r})"
    )
    assert not _marker(project).exists(), f"{message!r} legte einen Freigabe-Marker an"


def _assert_no_spec(tmp_path: Path, message: str) -> None:
    project = _make_project(tmp_path, "phase3_spec")
    res = _run_listener(project, message)
    assert res.returncode == 0
    state = _state(project)
    assert state.get("spec_approved") is False, (
        f"{message!r} setzte spec_approved (stderr={res.stderr!r})"
    )
    assert state.get("current_phase") == "phase3_spec"


# --------------------------------------------------------------------------
# AC-1..4: Einschraenkungen in Folgezeilen und F007-Woerter
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# AC-5, AC-6, AC-9: Regressionsschutz (zu streng vermeiden)
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# AC-7: Override verlangt leere Folgezeilen
# --------------------------------------------------------------------------

def test_override_verlangt_leere_folgezeilen(tmp_path):
    """AC-7: override⏎irgendwas -> kein Token; override⏎⏎ und
    override⏎(danach weiter) -> Token."""
    # Gegenprobe: 'override' allein legt den Token im erwarteten Pfad an,
    # sonst waere der Negativfall aus falschem Grund gruen.
    probe = _make_project(tmp_path / "probe", "phase6_implement")
    res = _run_listener(probe, "override")
    assert res.returncode == 0
    assert _has_token(probe), (
        f"Gegenprobe: 'override' allein legte keinen Token an "
        f"({_token_file(probe)}; stderr={res.stderr!r})"
    )

    neg = _make_project(tmp_path / "neg", "phase6_implement")
    res = _run_listener(neg, "override\nirgendwas")
    assert res.returncode == 0
    assert not _has_token(neg), (
        f"'override⏎irgendwas' legte einen Override-Token an (stderr={res.stderr!r})"
    )

    for i, message in enumerate(["override\n\n", "override\n(danach weiter)"]):
        pos = _make_project(tmp_path / f"pos{i}", "phase6_implement")
        res = _run_listener(pos, message)
        assert res.returncode == 0
        assert _has_token(pos), (
            f"{message!r} legte keinen Override-Token an (stderr={res.stderr!r})"
        )


# --------------------------------------------------------------------------
# AC-8: Hinweis nennt Folgezeile als systemMessage
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# AC-10: Notification-Turn und Stop-Lock unveraendert
# --------------------------------------------------------------------------

def test_notification_turn_und_stop_lock_unveraendert(tmp_path):
    """AC-10 (Regressionsschutz)."""
    notif = _make_project(tmp_path / "notif", "phase6_implement", lock_age_s=60)
    res = _run_listener(
        notif, "go\n\n<task-notification>Agent hat berichtet</task-notification>")
    assert res.returncode == 0
    assert _state(notif).get("green_approved") is False
    assert not _marker(notif).exists()

    stop = _make_project(tmp_path / "stop", "phase6_implement")
    res = _run_listener(stop, "stopp")
    assert res.returncode == 0
    lock = json.loads((stop / ".claude" / "stop_lock.json").read_text())
    assert lock == {"enabled": True}


# AC-11 (Wortlaut der historischen Spec #170) und AC-13 (Kommentar in bash_gate.py) prueft
# kein Test mehr (#827): Wortlaut ist kein Verhalten; das Folgezeilen-Verhalten testen die
# Listener-Tests oben.
