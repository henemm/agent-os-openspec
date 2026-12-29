"""Issue #674: Befehlstexte verschlanken — Groessenwaechter fuer core/commands.

50-implement.md und 60-validate.md werden bei jedem Aufruf vollstaendig
geladen. Begruendungen und Nachschlagewissen wandern nach docs/befehle/;
jeder Befehlstext bekommt ein Byte-Budget, damit er nicht wieder waechst.
"""

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS = REPO_ROOT / "core" / "commands"
SKILLS = REPO_ROOT / "skills"
BEFEHLE = REPO_ROOT / "docs" / "befehle"

# #740: Budgets auf die Tabelle der Spec docs/specs/feat-740-texte-kuerzen.md gesenkt
# (Summe 49 500, kein Befehl über 8 000 Bytes).
BUDGETS = {
    "00-intake.md": 2500,  # #1711: neuer kurzer Einstieg ohne Phasen
    "70-deploy.md": 3200,
    "80-workflow.md": 3800,
}

LINKED = [
    "00-intake",
    "80-workflow",
    "70-deploy",
]


def _size(name: str) -> int:
    return (COMMANDS / name).stat().st_size


def test_every_command_has_budget():
    existing = sorted(p.name for p in COMMANDS.glob("*.md"))
    missing = [n for n in existing if n not in BUDGETS]
    assert not missing, f"Befehle ohne Budget: {missing}"
    stale = [n for n in BUDGETS if n not in existing]
    assert not stale, f"Budget fuer nicht existierende Befehle: {stale}"
    over = {
        n: (_size(n), BUDGETS[n]) for n in existing if _size(n) > BUDGETS[n]
    }
    assert not over, f"Ueber Budget (Bytes, Budget): {over}"


def test_commands_link_background_docs():
    for cmd in LINKED:
        link = f"docs/befehle/{cmd}.md"
        text = (COMMANDS / f"{cmd}.md").read_text(encoding="utf-8")
        assert link in text, f"{cmd}.md verweist nicht auf {link}"
        doc = BEFEHLE / f"{cmd}.md"
        assert doc.is_file(), f"{link} fehlt"
        sections = [
            line
            for line in doc.read_text(encoding="utf-8").splitlines()
            if line.startswith("## ")
        ]
        if cmd == "00-intake":  # #1711: bewusst kurze Doku ohne Abschnitte
            continue
        assert len(sections) >= 3, (
            f"{link} hat nur {len(sections)} '## '-Abschnitte, erwartet >= 3"
        )


def test_skills_carry_link():
    result = subprocess.run(
        [sys.executable, "scripts/sync_skills.py", "--check"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"sync_skills.py --check meldet Drift:\n{result.stdout}\n{result.stderr}"
    )
    for cmd in LINKED:
        link = f"docs/befehle/{cmd}.md"
        text = (SKILLS / cmd / "SKILL.md").read_text(encoding="utf-8")
        assert link in text, f"skills/{cmd}/SKILL.md verweist nicht auf {link}"
