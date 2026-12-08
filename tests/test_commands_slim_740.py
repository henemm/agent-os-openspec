"""Befehlstexte auf höchstens 50 000 Bytes kürzen (Issue #740, AC-1 bis AC-5, AC-16).

Spec: docs/specs/feat-740-texte-kuerzen.md (Epic #734 Abschnitt B, „Flow vor Abwehr“).

- AC-1: Summe `core/commands/*.md` ≤ 50 000 Bytes (Stand 4.37.0: 83 066).
- AC-2: jeder Befehl ≤ 8 000 Bytes und in seinem Budget aus der Spec-Tabelle.
- AC-3: ausgelagerter Text steht wörtlich in `docs/befehle/<name>.md`; der Befehl nennt
  den Hintergrund-Verweis. Geprüft über den Helfer `tests/_befehl_doku.py`.
- AC-4: Checkpoint-Gerüst, Positiv-/Negativ-Block und „/clear ist jetzt gefahrlos“ sind
  aus 10/20/30/40/50 entfernt, die fachliche Zusammenfassung an den PO bleibt; das
  Phasenende ruft `workflow.py chain <nächster-skill>` auf.
- AC-5: `scripts/sync_skills.py --check` ohne Abweichung, Aliase in `.claude/commands/`
  gleich dem Soll aus `alias_sync.alias_content`.
- AC-16: Version 4.38.0 in plugin.json, CLAUDE.md und CHANGELOG.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _befehl_doku import befehl, doku, enthaelt  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS = REPO_ROOT / "core" / "commands"
SKILLS = REPO_ROOT / "skills"
DOCS = REPO_ROOT / "docs" / "befehle"
ALIASES = REPO_ROOT / ".claude" / "commands"

TOTAL_BUDGET = 50_000
MAX_SINGLE = 8_000
BUDGETS = {
    "60-validate": 7900, "50-implement": 7700, "30-write-spec": 5000,
    "00-intake": 5200, "20-analyse": 3000, "40-tdd-red": 2900, "10-context": 2500,
    "80-workflow": 3800, "70-deploy": 3200, "90-retro": 1700, "01-feature": 1500,
    "81-add-artifact": 1300, "82-test": 1300, "83-user-story": 1300, "99-reset": 1200,
}
VERSION = "4.38.0"

# Phasen-Befehle mit entfallendem Gerüst -> nächster Skill der Kette
PHASE_CHAIN = {
    "10-context": "20-analyse",
    "20-analyse": "30-write-spec",
    "30-write-spec": "40-tdd-red",
    "40-tdd-red": "50-implement",
    "50-implement": "60-validate",
}
SCAFFOLD = ("Positiv-Block", "Negativ-Block", "gefahrlos", "Checkpoint prüfen")

# Wortlaut vom Stand 4.37.0, der laut Spec aus dem Befehl in die Hintergrund-Doku
# umzieht (Regel b). Jeder Satz muss in Befehl ODER Doku stehen, die Doku mindestens
# einen davon (Beleg, dass wirklich ausgelagert wurde). Vergleich leerraum-normalisiert.
MOVED = {
    "60-validate": [  # Default-Branch, AUTO_SHIP=off, Bump-Regel
        "Existiert der Name schon lokal oder auf dem Remote, wird `-2`, `-3` und so "
        "weiter angehängt.",
        "Merge-Konflikt: Default-Branch in den Feature-Branch mergen, Konflikt lösen, "
        "Tests erneut laufen lassen, wieder warten.",
        "ein Issue allein und sofort veröffentlicht → Bump im Fix-/Feature-PR; "
        "Release-PR nur beim Bündeln mehrerer Issues.",
    ],
    "50-implement": [  # Infra-Codeblock (8d), Step 6
        "# Fuer Infra-Tickets (ohne UI):",
        '--infra --no-visual "Infra-Ticket ohne UI"',
        "Du darfst NICHT selbst entscheiden ob Auffaelligkeiten relevant sind",
    ],
    "30-write-spec": [  # Sonderfälle
        "**Kein PO-Briefing**, außer bei `po_briefing_gate.skip_fast_track: false` "
        "oder Auto-Modus (dann Step 3b).",
        # #803: Step 3 ist `workflow.py spec-check` statt spec-validator-Agent.
        "Befunde in der Spec beheben und erneut prüfen bis `SPEC_CHECK=ok`.",
        "Ein **unabhängiger** Briefer prüft die Spec gegen die Ursprungsanfrage:",
    ],
    "00-intake": [  # Sonderfälle
        'Bei Unklarheit über Scope: `grep -rn "keyword" --include="*.py" -l | head -10`.',
        "Kein eigener Bug-Typ: Nachweis ist ein Test, der den Fehler vorher rot zeigt.",
        "Meldet `workflow.py queue` `ALTAUFTRAG=`, nur per `workflow.py queue claim` "
        "übernehmen, wenn er nachweislich dieser Sitzung gilt.",
    ],
    "40-tdd-red": [  # Common Mistakes, Checkliste
        "❌ Grüne Tests (wertlos) · alles gemockt · Platzhalter-Artefakte oder Sprung "
        "zur Implementierung (Hook blockt)",
        "**Checkliste:** alle Anforderungen getestet und RED, echtes Artefakt mit "
        "Fehlerbeleg registriert, `mark-red` ausgeführt.",
    ],
}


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
    problems = []
    for name in _names():
        if not (DOCS / f"{name}.md").is_file():
            continue
        if f"docs/befehle/{name}.md" not in befehl(name):
            problems.append(f"{name}: Hintergrund-Verweis `docs/befehle/{name}.md` fehlt")
    for name, sentences in MOVED.items():
        if not (DOCS / f"{name}.md").is_file():
            problems.append(f"{name}: docs/befehle/{name}.md fehlt")
            continue
        cmd, bg = befehl(name), doku(name)
        for s in sentences:
            if not (enthaelt(cmd, s) or enthaelt(bg, s)):
                problems.append(f"{name}: Wortlaut weder im Befehl noch in der Doku: {s!r}")
        if not any(enthaelt(bg, s) for s in sentences):
            problems.append(f"{name}: keiner der umziehenden Sätze steht wörtlich in "
                            f"docs/befehle/{name}.md (nichts ausgelagert)")
    assert not problems, "\n".join(problems)


# --- AC-4 -------------------------------------------------------------------

def test_scaffold_removed_summary_kept():
    problems = []
    for name, nxt in PHASE_CHAIN.items():
        text = befehl(name)
        for word in SCAFFOLD:
            if word in text:
                problems.append(f"{name}: Gerüst „{word}“ steht noch im Befehl")
        summary = "Freigabe-Ausgabe" if name == "30-write-spec" else "Ausgabe: Zusammenfassung"
        if summary not in text:
            problems.append(f"{name}: fachliche Zusammenfassung „{summary}“ fehlt")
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

    leftovers = []
    for name in PHASE_CHAIN:
        text = (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")
        leftovers += [f"{name}: {w}" for w in SCAFFOLD if w in text]
    assert not leftovers, f"Gerüst steht noch in skills/*/SKILL.md: {leftovers}"


# --- AC-16 ------------------------------------------------------------------

def test_version_4_38_0():
    # Seit #742 prueft dieser Test nur noch die Untergrenze 4.38.0 (Name bleibt):
    # spaetere Versionen duerfen folgen (Muster test_kurztitel_593: >= statt ==).
    plugin = json.loads((REPO_ROOT / ".claude-plugin" / "plugin.json").read_text())
    current = plugin.get("version") or ""
    as_tuple = lambda v: tuple(int(x) for x in v.split("."))  # noqa: E731
    assert as_tuple(current) >= as_tuple(VERSION), current
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert f"**Version**: {current}" in claude_md.splitlines(), \
        f"CLAUDE.md: Zeile `**Version**: {current}` fehlt"
    changelog = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert re.search(rf"^## \[{re.escape(VERSION)}\]", changelog, re.MULTILINE), \
        f"CHANGELOG.md: Abschnitt [{VERSION}] fehlt"
