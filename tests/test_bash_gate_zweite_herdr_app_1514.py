"""bash_gate: keine zweite Herdr-App auf den Macs des PO — #1514.

Spec: docs/specs/fast/keine-zweite-herdr-app-1514.md (AC-1 bis AC-3).

Muster wie tests/test_bash_gate_ln_state_407.py: `core/hooks/bash_gate.py`
DIESES Arbeitsbaums laeuft als echter Subprozess gegen eine Wegwerf-Sandbox
mit aktivem Workflow in phase6. Die Plattform schaltet `OPENSPEC_PLATFORM`
(darwin|linux) um; Abweichungen werden je Test gesammelt.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BASH_GATE = REPO_ROOT / "core" / "hooks" / "bash_gate.py"

WF = "sandboxwf"
HINT_CHECK = "herdr-app check"
HINT_SHOT = "herdr-app shot"
APP_BIN = "/Applications/Herdr.app/Contents/MacOS/Herdr"


def _sandbox(tmp_path: Path, workflow: bool = True) -> Path:
    """Projekt-Sandbox, auf Wunsch mit aktivem Workflow in phase6_implement."""
    (tmp_path / ".git").mkdir()
    claude = tmp_path / ".claude"
    (claude / "workflows").mkdir(parents=True, exist_ok=True)
    if workflow:
        (claude / "active_workflow").write_text(WF + "\n")
        (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
            "name": WF,
            "current_phase": "phase6_implement",
            "workflow_type": "feature",
        }))
    return tmp_path


def _gate(command: str, project_dir: Path, platform: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    env["OPENSPEC_PLATFORM"] = platform
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(project_dir), env=env, capture_output=True, text=True, timeout=60,
    )


def _assert_blocked(cases, project_dir: Path, ac: str):
    wrong = []
    for cmd in cases:
        proc = _gate(cmd, project_dir, "darwin")
        if proc.returncode != 2 or HINT_CHECK not in proc.stderr \
                or HINT_SHOT not in proc.stderr:
            wrong.append(f"  {cmd!r}: rc={proc.returncode} (soll 2), "
                         f"stderr={proc.stderr.strip()[:200]!r}")
    assert not wrong, (f"{ac}: zweite Herdr-App rutscht durch "
                       f"({len(wrong)}/{len(cases)}):\n" + "\n".join(wrong))


def _assert_allowed(cases, project_dir: Path, ac: str, platform: str = "darwin"):
    wrong = []
    for cmd in cases:
        proc = _gate(cmd, project_dir, platform)
        if proc.returncode != 0:
            wrong.append(f"  {cmd!r}: rc={proc.returncode} (soll 0), "
                         f"stderr={proc.stderr.strip()[:200]!r}")
    assert not wrong, (f"{ac}: erlaubter Befehl wird blockiert "
                       f"({len(wrong)}/{len(cases)}):\n" + "\n".join(wrong))


# --------------------------------------------------------------------- #
# AC-1: Startformen blocken auf macOS
# --------------------------------------------------------------------- #

HOME_START = [
    "HERDR_APP_HOME=/x herdr-app up",
    "HERDR_APP_HOME=/x herdr-app open",
    "HERDR_APP_HOME=/x herdr-app run",
    "env HERDR_APP_HOME=/x herdr-app up",
    "cd /tmp && HERDR_APP_HOME=/x herdr-app open",
]
OPEN_A = [
    "open -a Herdr",
    "open -na Herdr",
    "open -n -a Herdr",
    "env open -a Herdr",
    "ls && open -n -a Herdr",
]
APP_DIREKT = [
    APP_BIN,
    f"{APP_BIN} --flag",
    f"env {APP_BIN}",
    f"cd /tmp && {APP_BIN} &",
]
ALLE_STARTFORMEN = HOME_START + OPEN_A + APP_DIREKT


def test_herdr_app_home_start_blockt(tmp_path):
    """AC-1 (a)."""
    _assert_blocked(HOME_START, _sandbox(tmp_path), "AC-1a HERDR_APP_HOME")


def test_open_a_herdr_blockt(tmp_path):
    """AC-1 (b)."""
    _assert_blocked(OPEN_A, _sandbox(tmp_path), "AC-1b open -a Herdr")


def test_app_binary_als_kommandowort_blockt(tmp_path):
    """AC-1 (c)."""
    _assert_blocked(APP_DIREKT, _sandbox(tmp_path), "AC-1c App-Binary")


# --------------------------------------------------------------------- #
# AC-2: Erlaubtes bleibt frei, Linux blockt nichts
# --------------------------------------------------------------------- #

def test_herdr_app_shot_check_status_do_bleiben_frei(tmp_path):
    """AC-2: Befehle gegen das laufende Fenster."""
    _assert_allowed([
        "herdr-app shot",
        "herdr-app check",
        "herdr-app status",
        "herdr-app do space.list",
        "HERDR_APP_HOME=/x herdr-app shot",
        "HERDR_APP_HOME=/x herdr-app check",
        "HERDR_APP_HOME=/x herdr-app status",
        "HERDR_APP_HOME=/x herdr-app do space.list",
    ], _sandbox(tmp_path), "AC-2 herdr-app")


def test_erwaehnungen_im_text_bleiben_frei(tmp_path):
    """AC-2: Erwaehnungen in Argumenten zaehlen nicht."""
    _assert_allowed([
        'git tag -a v1 -m "open -a Herdr"',
        "echo open -a Herdr",
        f"echo {APP_BIN}",
        "grep -n 'open -a Herdr' docs/bedienung.md",
        "grep -rn HERDR_APP_HOME=/x core",
        f"ls {APP_BIN}",
    ], _sandbox(tmp_path), "AC-2 Erwaehnung")


def test_commit_message_mit_startform_bleibt_frei(tmp_path):
    """AC-2: `git commit -m "open -a Herdr"` (ohne Workflow, sonst greift das Commit-Gate)."""
    _assert_allowed([
        'git commit -m "open -a Herdr"',
        f'git commit -m "HERDR_APP_HOME=/x herdr-app up; {APP_BIN}"',
    ], _sandbox(tmp_path, workflow=False), "AC-2 Commit-Message")


def test_linux_blockt_nichts(tmp_path):
    """AC-2: auf Linux (scripts/sandbox) bleiben alle Startformen frei."""
    _assert_allowed(ALLE_STARTFORMEN, _sandbox(tmp_path), "AC-2 Linux", platform="linux")


# --------------------------------------------------------------------- #
# AC-3: Texte verbieten das Testfenster
# --------------------------------------------------------------------- #

def _assert_text(path: Path):
    text = path.read_text(encoding="utf-8")
    fehlt = [w for w in ("#1514", "Testfenster", "Mac", HINT_CHECK, "shot",
                         "laufenden Fenster", "ausstehend", "Leitstand")
             if w not in text]
    assert not fehlt, f"{path.relative_to(REPO_ROOT)}: es fehlt {fehlt}"
    absatz = next(p for p in text.split("\n\n") if "#1514" in p)
    for w in ("Testfenster", HINT_CHECK, "shot", "ausstehend"):
        assert w in absatz, f"{path.name}: Absatz zu #1514 nennt {w!r} nicht"


def test_leitstand_verbietet_testfenster():
    """AC-3: core/agents/leitstand.md."""
    _assert_text(REPO_ROOT / "core" / "agents" / "leitstand.md")


def test_bedienung_verbietet_testfenster():
    """AC-3: docs/bedienung.md."""
    _assert_text(REPO_ROOT / "docs" / "bedienung.md")
