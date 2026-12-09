"""Zwei Stufen statt drei: Stufen-Tabelle in /00-intake auf den Code zurueckgeschnitten (#254).

Der Workflow-State kennt die Typen aus `workflow.py start --type`; die Mindestrunden des
Adversary legt `adversary_dialog.py risk` fest, der Intake ruft es auf. Die Tests pruefen nur
diese Schnittstellen, keinen Prosa-Wortlaut (#827).
"""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
INTAKE = (REPO / "core" / "commands" / "00-intake.md").read_text(encoding="utf-8")


def test_intake_calls_adversary_dialog_risk():  # AC-2
    assert "adversary_dialog.py risk" in INTAKE


def test_exactly_two_start_blocks_with_distinct_types():  # AC-3; seit #781 drei Typen (Direkt)
    types = re.findall(r"workflow\.py start \[name\] --type (\S+)", INTAKE)
    assert sorted(types) == ["direct", "feature", "feature-fast"]


def test_generated_skills_are_in_sync():  # AC-5
    res = subprocess.run([sys.executable, str(REPO / "scripts" / "sync_skills.py"), "--check"],
                         capture_output=True, text=True, cwd=str(REPO))
    assert res.returncode == 0, res.stdout + res.stderr
