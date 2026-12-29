"""/00-intake wird der einzige Eingang, auch fuer Bugs (#250, Teil A, Stufe A1).

Reiner Anweisungstext: die Tests pruefen nur Schnittstellen (Befehle, Flags, STOP-Marker)
in den Befehls- und Skill-Dateien, keine Prosa, keine Ueberschriften, keine Reihenfolge (#827).
"""
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
INTAKE = (REPO / "core" / "commands" / "00-intake.md").read_text(encoding="utf-8")


# Wortlaut bewusst festgeschrieben (#817): Workflow-Flags werden vom Code gelesen (--type bug existiert nicht mehr)
def test_no_bug_fast_track_left_in_commands_or_skills():  # AC-5
    files = list((REPO / "core" / "commands").glob("*.md")) + list((REPO / "skills").glob("*/SKILL.md"))
    assert files
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert "--type bug" not in text, f


def test_generated_skills_are_in_sync():  # AC-6
    res = subprocess.run([sys.executable, str(REPO / "scripts" / "sync_skills.py"), "--check"],
                         capture_output=True, text=True, cwd=str(REPO))
    assert res.returncode == 0, res.stdout + res.stderr


def test_00_bug_is_removed():  # #333: /00-bug existiert nicht mehr
    for rel in ("core/commands/00-bug.md", "skills/00-bug", ".claude/commands/00-bug.md"):
        assert not (REPO / rel).exists(), rel
