"""bash_gate: State-Alarm nur bei echtem Schreibziel — #1638.

Spec: docs/specs/fast/bash-gate-schreibziel-1638.md (AC-1 bis AC-4).

Muster wie #407 (tests/test_bash_gate_ln_state_407.py): `core/hooks/bash_gate.py`
DIESES Arbeitsbaums laeuft als echter Subprozess gegen eine Wegwerf-Sandbox in
tmp_path mit aktivem Workflow in phase6. Beide Fehlerrichtungen; Abweichungen
werden je Test gesammelt statt beim ersten Fehler abzubrechen.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BASH_GATE = REPO_ROOT / "core" / "hooks" / "bash_gate.py"

WF = "sandboxwf"
WF_PATH = f".claude/workflows/{WF}.json"
STATE_MSG = "Direct state file manipulation"


# --------------------------------------------------------------------- #
# Sandbox + Gate-Aufruf (kopiert aus tests/test_bash_gate_ln_state_407.py)
# --------------------------------------------------------------------- #

def _sandbox(tmp_path: Path) -> Path:
    """Projekt-Sandbox mit aktivem Workflow in phase6_implement."""
    (tmp_path / ".git").mkdir()  # kein Worktree -> Haupt-Repo-Aufloesung
    claude = tmp_path / ".claude"
    (claude / "workflows").mkdir(parents=True, exist_ok=True)
    (claude / "hooks").mkdir(parents=True, exist_ok=True)
    (claude / "hooks" / "a.py").write_text("x = 1\n")
    (claude / "active_workflow").write_text(WF + "\n")
    (claude / "workflows" / f"{WF}.json").write_text(json.dumps({
        "name": WF,
        "current_phase": "phase6_implement",
        "workflow_type": "feature",
    }))
    return tmp_path


def _gate(command: str, project_dir: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    for var in ("OPENSPEC_ACTIVE_WORKFLOW", "OPENSPEC_FRAMEWORK"):
        env.pop(var, None)
    env["CLAUDE_PROJECT_DIR"] = str(project_dir)
    env["CLAUDE_TOOL_INPUT"] = json.dumps({"command": command})
    return subprocess.run(
        [sys.executable, str(BASH_GATE)],
        cwd=str(project_dir), env=env, capture_output=True, text=True, timeout=60,
    )


def _expect(cases, project_dir: Path, rc: int, needle: "str | None" = None):
    """Alle Faelle pruefen, Abweichungen SAMMELN (nicht beim ersten abbrechen)."""
    wrong = []
    for cmd in cases:
        proc = _gate(cmd, project_dir)
        if proc.returncode != rc or (needle and needle not in proc.stderr):
            wrong.append(f"  {cmd!r}: rc={proc.returncode} (soll {rc}), "
                         f"stderr={proc.stderr.strip()[:160]!r}")
    return wrong


def _assert_blocked_as_state(cases, project_dir: Path, ac: str):
    wrong = _expect(cases, project_dir, 2, STATE_MSG)
    assert not wrong, (
        f"{ac}: echter Schreibzugriff auf geschuetzten Pfad rutscht durch "
        f"({len(wrong)}/{len(cases)}):\n" + "\n".join(wrong)
    )


def _assert_allowed(cases, project_dir: Path, ac: str):
    wrong = _expect(cases, project_dir, 0)
    assert not wrong, (
        f"{ac}: Befehl mit geschuetztem Pfad nur als Lese-Quelle/Inhalt wird "
        f"ueber-blockiert ({len(wrong)}/{len(cases)}):\n" + "\n".join(wrong)
    )


# --------------------------------------------------------------------- #
# Erlaubte Faelle (AC-1, AC-2) — heute ROT (Ueber-Blockade)
# --------------------------------------------------------------------- #

def test_ac1_geschuetzter_pfad_nur_lese_quelle_erlaubt(tmp_path):
    """AC-1: Pfad nur als Lese-Quelle (grep/cat-Pipe/cp-Quelle) -> erlaubt."""
    proj = _sandbox(tmp_path)
    _assert_allowed([
        "grep -n x .claude/hooks/a.py > /tmp/scratch/out.txt",
        "cat .claude/hooks/a.py | head -5 > /tmp/o.txt",
        "cp .claude/hooks/a.py /tmp/x",
    ], proj, "AC-1")


def test_ac2_geschuetzter_pfad_nur_im_inhalt_erlaubt(tmp_path):
    """AC-2: Pfad nur im geschriebenen Inhalt (echo ... >> protokoll) -> erlaubt."""
    proj = _sandbox(tmp_path)
    _assert_allowed([
        "echo 'Code reference: .claude/hooks/a.py:12' >> /tmp/scratch/protokoll.md",
    ], proj, "AC-2")


# --------------------------------------------------------------------- #
# Blockierte Faelle (AC-3, AC-4) — heute schon GRUEN, muessen gruen bleiben
# --------------------------------------------------------------------- #

def test_ac3_echtes_schreibziel_blockt_weiter(tmp_path):
    """AC-3: geschuetzter Pfad ist Schreibziel -> blockt mit State-Meldung."""
    proj = _sandbox(tmp_path)
    _assert_blocked_as_state([
        f"echo x > {WF_PATH}",
        "echo x >> .claude/hooks/a.py",
        "tee .claude/hooks/a.py",
        "cp /tmp/x .claude/hooks/a.py",
        "mv /tmp/x .claude/hooks/a.py",
        "sed -i s/a/b/ .claude/hooks/a.py",
    ], proj, "AC-3")


def test_ac4_gemischte_segmente_und_unbekannter_schreiber_blocken(tmp_path):
    """AC-4: zweites Segment schreibt Zustand; python -c bleibt fail-closed."""
    proj = _sandbox(tmp_path)
    _assert_blocked_as_state([
        f"cat .claude/hooks/a.py > /tmp/o && echo y > {WF_PATH}",
        "python3 -c \"open('x','w')\" .claude/hooks/a.py",
    ], proj, "AC-4")


def test_befunde_substitution_und_variable_blocken(tmp_path):
    """Adversary F001-F003: per Substitution/Variable verstecktes Ziel blockt weiter."""
    proj = _sandbox(tmp_path)
    _assert_blocked_as_state([
        # F001/F002: Kommando- und Backtick-Substitution
        'echo "$(cp /tmp/x .claude/hooks/a.py)"',
        'echo "$(cp /tmp/x .claude/hooks/a.py)" > /tmp/o',
        'echo "$(echo x > .claude/hooks/a.py)" > /tmp/o',
        f'echo "`rm {WF_PATH}`" > /tmp/o',
        "echo x > $(echo .claude/hooks/a.py)",
        "cp /tmp/x $(echo .claude/hooks/a.py)",
        "tee $(echo .claude/hooks/a.py)",
        # F003: Variable / Parameter-Expansion
        "P=.claude/hooks/a.py; echo x > $P",
        "P=.claude/hooks/a.py; cp /tmp/x $P",
        "P=.claude/hooks/a.py; tee $P",
        "echo ${P:-.claude/hooks/a.py} > /tmp/o",
    ], proj, "F001-F003")
