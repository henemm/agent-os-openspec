"""Befehlstexte auf höchstens 50 000 Bytes kürzen (Issue #740, AC-1 bis AC-5, AC-16).

Spec: docs/specs/feat-740-texte-kuerzen.md (Epic #734 Abschnitt B, „Flow vor Abwehr“).

- AC-1: Summe `core/commands/*.md` ≤ 50 000 Bytes (Stand 4.37.0: 83 066).
- AC-2: jeder Befehl ≤ 8 000 Bytes und in seinem Budget aus der Spec-Tabelle.
- AC-3: der Befehl nennt den Hintergrund-Verweis `docs/befehle/<name>.md`, die Doku
  existiert (#828: wortgleiche MOVED-Sätze entfallen, AC #740 erfüllt).
- AC-4: das Phasenende ruft `workflow.py chain <nächster-skill>` auf (#828: Gerüst-
  Verbote und Überschriften-Pflicht entfallen).
- AC-5: `scripts/sync_skills.py --check` ohne Abweichung, Aliase in `.claude/commands/`
  gleich dem Soll aus `alias_sync.alias_content`.
- AC-16: Version 4.38.0 in plugin.json, CLAUDE.md und CHANGELOG.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _befehl_doku import befehl  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
from _changelog import assert_changelog_mentions  # noqa: E402  (#817)
COMMANDS = REPO_ROOT / "core" / "commands"
SKILLS = REPO_ROOT / "skills"
DOCS = REPO_ROOT / "docs" / "befehle"
ALIASES = REPO_ROOT / ".claude" / "commands"

TOTAL_BUDGET = 64_750  # #1348: +200 grüne Ampel; #1283: +650 Ticket-Zusammenfassung (00-intake, 30-write-spec); #1158: +7 300 drei Rollenbefehle, +550 Prüfbefunde; #1046: +50 Arbeitsordner (dirigent); #1006: +300 Nachprüfung 50-implement; #1012: +400 Nutzungslimit; #994: +500 Nachweis-Weg 00-intake; #967: +100 Hintergrundlauf; #902: +200 Wartefrist; #963: +700 Rechner-Abschnitt; #916: +400 Epic-Abnahme; #915: +400 Abnahme; #917: +500 Fragesitzung; #913: +200 Anstoßen; #905: +400 Phasenende 00-intake; #881: +1 700 für dirigent; #888: +200 Ortsregel; #895: +500 Dienst; vorher 50_000
MAX_SINGLE = 8_000
BUDGETS = {
    "60-validate": 7900, "50-implement": 8000, "30-write-spec": 5500,
    "00-intake": 6450, "20-analyse": 3000, "40-tdd-red": 2900, "10-context": 2500,
    "80-workflow": 3800, "70-deploy": 3200, "90-retro": 1700, "01-feature": 1500,
    "81-add-artifact": 1300, "82-test": 1300, "83-user-story": 1300, "99-reset": 1200,
    "klaeren": 2700, "bauen": 2450, "pruefen": 2700,  # #1158 Rollen (+550 Prüfbefunde)
    "dirigent": 5350,  # #1046 Arbeitsordner (+50, Absatz gestrafft); #1012 Nutzungslimit; #967 Hintergrundlauf; #902 Wartefrist; #963 Rechner-Abschnitt; #881, #888 Ortsregel, #895 Dienst (run, auftrag), #913 Anstoßen, #917 Fragesitzung, #915 Abnahme, #916 Epic-Abnahme
}

# Phasen-Befehle mit entfallendem Gerüst -> nächster Skill der Kette
PHASE_CHAIN = {
    "10-context": "20-analyse",
    "20-analyse": "30-write-spec",
    "30-write-spec": "40-tdd-red",
    "40-tdd-red": "50-implement",
    "50-implement": "60-validate",
}
# #828: SCAFFOLD-Verbote und MOVED-Saetze entfallen (AC #740 erfuellt, reine Prosa;
# Begruendung docs/artifacts/wortlaut-doku-828/streichungen.md).


def _size(name: str) -> int:
    return (COMMANDS / f"{name}.md").stat().st_size


def _names() -> "list[str]":
    return sorted(p.stem for p in COMMANDS.glob("*.md"))


# --- AC-1 -------------------------------------------------------------------

def test_total_within_50kb():
    total = sum(p.stat().st_size for p in COMMANDS.glob("*.md"))
    assert total <= TOTAL_BUDGET, (
        f"Summe core/commands/*.md = {total} Bytes, Budget {TOTAL_BUDGET}")


# --- AC-2 -------------------------------------------------------------------

def test_each_command_within_budget():
    assert sum(BUDGETS.values()) <= TOTAL_BUDGET, sum(BUDGETS.values())
    assert all(b <= MAX_SINGLE for b in BUDGETS.values()), BUDGETS
    no_budget = [n for n in _names() if n not in BUDGETS]
    assert not no_budget, f"Befehle ohne Budget in der Tabelle: {no_budget}"
    over = {n: (_size(n), BUDGETS[n]) for n in _names()
            if _size(n) > min(BUDGETS[n], MAX_SINGLE)}
    assert not over, f"Über Budget (Ist, Budget): {over}"


# --- AC-3 -------------------------------------------------------------------

def test_background_link_and_moved_text():
    """#828: nur noch die Schnittstelle Hintergrund-Verweis: wo docs/befehle/<name>.md
    existiert, nennt der Befehl den Pfad; die Befehle mit ausgelagertem Text (#740)
    haben ihre Doku. Wortgleiche MOVED-Saetze entfallen."""
    problems = []
    for name in _names():
        if not (DOCS / f"{name}.md").is_file():
            continue
        if f"docs/befehle/{name}.md" not in befehl(name):
            problems.append(f"{name}: Hintergrund-Verweis `docs/befehle/{name}.md` fehlt")
    for name in ("60-validate", "50-implement", "30-write-spec", "00-intake", "40-tdd-red"):
        if not (DOCS / f"{name}.md").is_file():
            problems.append(f"{name}: docs/befehle/{name}.md fehlt")
    assert not problems, "\n".join(problems)


# --- AC-4 -------------------------------------------------------------------

def test_scaffold_removed_summary_kept():
    """#828: nur noch die Schnittstelle `workflow.py chain <naechster>` je Phase."""
    problems = []
    for name, nxt in PHASE_CHAIN.items():
        text = befehl(name)
        if not re.search(rf"workflow\.py chain `?/?{re.escape(nxt)}\b", text):
            problems.append(f"{name}: Phasenende ruft `workflow.py chain {nxt}` nicht auf")
    assert not problems, "\n".join(problems)


# --- AC-5 -------------------------------------------------------------------

def test_skills_and_aliases_in_sync():
    res = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"),
                          "--check"], cwd=str(REPO_ROOT), capture_output=True, text=True,
                         timeout=120)
    assert res.returncode == 0, (res.stdout, res.stderr)

    sys.path.insert(0, str(REPO_ROOT / "core" / "hooks"))
    import alias_sync  # noqa: PLC0415
    drift = []
    for name in alias_sync.skill_names(SKILLS):
        alias = ALIASES / f"{name}.md"
        if not alias.is_file():
            continue
        skill = (SKILLS / name / "SKILL.md").read_text()
        if alias.read_text() != alias_sync.alias_content(name, skill):
            drift.append(name)
    assert not drift, f"Aliase in .claude/commands/ weichen vom Soll ab: {drift}"


# --- AC-16 ------------------------------------------------------------------

def test_changelog_mentions_740():
    """AC-16: CHANGELOG nennt #740 (#817: Versionsgleichheit prueft zentral
    tests/test_readme_version_195.py)."""
    assert_changelog_mentions(740)
