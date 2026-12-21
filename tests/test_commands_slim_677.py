"""Issue #677: Befehlstexte verschlanken, Teil 2 — 00-intake, 30-write-spec, 80-workflow.

Die drei Befehlstexte werden bei jedem Aufruf vollstaendig geladen.
Begruendungen und Nachschlagewissen wandern nach docs/befehle/; die
Budgets sinken, zusammen um mindestens 40 % gegenueber 38 043 Bytes.
Ankerueberschriften, auf die andere Stellen verweisen, bleiben erhalten (#828:
geprueft ueber die Querverweise selbst, nicht ueber feste Ueberschriftenlisten).
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS = REPO_ROOT / "core" / "commands"

# #740: Grenzen aus docs/specs/feat-740-texte-kuerzen.md (Byte-Budget).
BUDGETS = {
    "00-intake.md": 6450,  # #1283: +350 Ticket-Zusammenfassung; #994: +500 Nachweis-Weg; #905: +400 Phasenende (chain)
    "30-write-spec.md": 5500,  # #1283: +300 Ticket-Zusammenfassung; #1348: +200 grüne Ampel
    "80-workflow.md": 3800,
}
TOTAL_BUDGET = 15750  # #1348: +200 grüne Ampel; #1283: +650 Ticket-Zusammenfassung; #994: +500 Nachweis-Weg; #905: +400 Phasenende 00-intake; #740 14000; vorher 22825 (-40 % gegenueber 38 043 Bytes)


def _size(name: str) -> int:
    return (COMMANDS / name).stat().st_size


def _text(name: str) -> str:
    return (COMMANDS / name).read_text(encoding="utf-8")


def _within(name: str) -> None:
    size = _size(name)
    assert size <= BUDGETS[name], f"{name} hat {size} Bytes, Budget {BUDGETS[name]}"


def test_write_spec_within_budget():
    _within("30-write-spec.md")


def test_intake_within_budget():
    _within("00-intake.md")


def test_workflow_within_budget():
    _within("80-workflow.md")


def test_total_within_budget():
    total = sum(_size(n) for n in BUDGETS)
    assert total <= TOTAL_BUDGET, (
        f"Summe 00/30/80 = {total} Bytes, Budget {TOTAL_BUDGET}"
    )


# Querverweis der Form `/<befehl>` Step <X> (Backticks optional), z. B. `/30-write-spec` Step 3b
STEP_REF = re.compile(r"/(\d{2}-[a-z][a-z-]*)`? Step (\d+[a-z]?)\b")
REF_DIRS = (COMMANDS, REPO_ROOT / "core" / "agents", REPO_ROOT / "docs" / "befehle")


def _step_refs() -> "list[tuple[str, str, str]]":
    refs = []
    for d in REF_DIRS:
        for path in sorted(d.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            for m in STEP_REF.finditer(text):
                refs.append((str(path.relative_to(REPO_ROOT)), m.group(1), m.group(2)))
    return refs


def _resolves(befehl: str, step: str) -> bool:
    target = COMMANDS / f"{befehl}.md"
    if not target.is_file():
        return False
    pat = re.compile(rf"^#+\s+(?:Step\s+{re.escape(step)}|{re.escape(step)}\.)(?![\w])", re.M)
    return bool(pat.search(target.read_text(encoding="utf-8")))


def test_step_cross_references_resolve():
    """#828 (ersetzt die festen Ankerlisten aus #677/#678): jeder Querverweis
    `/<befehl>` Step <X> in core/commands/, core/agents/ und docs/befehle/ zeigt auf
    eine Ueberschrift `Step <X>` bzw. `<X>.` in core/commands/<befehl>.md."""
    refs = _step_refs()
    assert refs, "kein Querverweis `/<befehl>` Step <X> gefunden (Muster veraltet?)"
    broken = sorted({f"{src}: /{cmd} Step {step}" for src, cmd, step in refs
                     if not _resolves(cmd, step)})
    assert not broken, "Querverweise ohne Ziel-Ueberschrift:\n" + "\n".join(broken)
