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
    "00-intake.md": 6450,  # #1283: +350 Ticket-Zusammenfassung; #994: +500 Nachweis-Weg; #905: +400 Phasenende (chain)
    "01-feature.md": 1500,
    "10-context.md": 2500,
    "20-analyse.md": 3000,
    "30-write-spec.md": 5500,  # #1283: +300 Ticket-Zusammenfassung; #1348: +200 grüne Ampel
    "40-tdd-red.md": 2900,
    "50-implement.md": 8000,  # #1006: +300 Nachprüfung nach neuem Hauptstand
    "60-validate.md": 7900,
    "70-deploy.md": 3200,
    "80-workflow.md": 3800,
    "81-add-artifact.md": 1300,
    "82-test.md": 1300,
    "83-user-story.md": 1300,
    "90-retro.md": 1700,
    "99-reset.md": 1200,
    "klaeren.md": 2700,  # #1158 Rolle Klären (+200 Ticket-Zweig)
    "bauen.md": 2450,  # #1158 Rolle Bauen (+200 gesperrter Commit)
    "pruefen.md": 2700,  # #1158 Rolle Prüfen (+150 Lauf, Ausliefern)
    "dirigent.md": 5350,  # #1046 Arbeitsordner (+50, Absatz gestrafft); #1012 Nutzungslimit; #967 Hintergrundlauf; #902 Wartefrist; #963 Rechner-Abschnitt; #881, #888 Ortsregel, #895 Dienst (run, auftrag), #913 Anstoßen, #917 Fragesitzung, #915 Abnahme, #916 Epic-Abnahme
}

LINKED = [
    "50-implement",
    "60-validate",
    "00-intake",
    "30-write-spec",
    "80-workflow",
    "10-context",
    "20-analyse",
    "40-tdd-red",
    "70-deploy",
    "81-add-artifact",
    "83-user-story",
]


def _size(name: str) -> int:
    return (COMMANDS / name).stat().st_size


def test_implement_within_budget():
    size = _size("50-implement.md")
    assert size <= BUDGETS["50-implement.md"], (
        f"50-implement.md hat {size} Bytes, Budget {BUDGETS['50-implement.md']}")


def test_validate_within_budget():
    size = _size("60-validate.md")
    assert size <= BUDGETS["60-validate.md"], (
        f"60-validate.md hat {size} Bytes, Budget {BUDGETS['60-validate.md']}")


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
