"""Issue #678: Befehlstexte verschlanken, Teil 3 — die uebrigen Befehle.

10-context, 20-analyse, 40-tdd-red und 70-deploy werden bei jedem Aufruf
vollstaendig geladen; die sechs kleinen Befehle ebenso. Begruendungen und
Nachschlagewissen wandern nach docs/befehle/; die Budgets sinken, die
Summe aller Befehlstexte bleibt unter 83 000 Bytes, und 60-validate wird
ein zweites Mal geschnitten. Ankerueberschriften, auf die andere Stellen
verweisen, bleiben erhalten (#828: geprueft in test_commands_slim_677.py).
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS = REPO_ROOT / "core" / "commands"

# #740: Grenzen aus docs/specs/feat-740-texte-kuerzen.md (Byte-Budget, Summe <= 50 000).
MAIN_BUDGETS = {
    "10-context.md": 2500,
    "20-analyse.md": 3000,
    "40-tdd-red.md": 2900,
    "70-deploy.md": 3200,
}
SMALL_BUDGETS = {
    "01-feature.md": 1500,
    "81-add-artifact.md": 1300,
    "82-test.md": 1300,
    "83-user-story.md": 1300,
    "90-retro.md": 1700,
    "99-reset.md": 1200,
}
SMALL = list(SMALL_BUDGETS)
VALIDATE_BUDGET = 7900
TOTAL_BUDGET = 55900  # #1615 (-7300 Rollenbefehle entfernt); #1348 (+200 grüne Ampel); #1283 (+650 Ticket-Zusammenfassung); #1158 (+7300 klaeren, bauen, pruefen; +550 Prüfbefunde); #1006 (+200 50-implement); #1012 (+400 dirigent); #994 (+500 00-intake); #967 (+100 dirigent); #902 (+200 dirigent); #963 (+700 dirigent); #916 (+400 dirigent); #915 (+400 dirigent); #917 (+200 dirigent); #881 (+1700 dirigent); #740: 50000; vorher 84250


def _size(name: str) -> int:
    return (COMMANDS / name).stat().st_size


def _text(name: str) -> str:
    return (COMMANDS / name).read_text(encoding="utf-8")


def test_main_commands_within_budget():
    over = {
        n: (_size(n), b) for n, b in MAIN_BUDGETS.items() if _size(n) > b
    }
    assert not over, f"Ueber Budget (Ist, Budget): {over}"


def test_small_commands_within_budget():
    over = {n: (_size(n), b) for n, b in SMALL_BUDGETS.items() if _size(n) > b}
    assert not over, f"Ueber Budget (Ist, Budget): {over}"


def test_validate_second_cut():
    size = _size("60-validate.md")
    assert size <= VALIDATE_BUDGET, (
        f"60-validate.md hat {size} Bytes, Budget {VALIDATE_BUDGET}"
    )


def test_total_within_83kb():
    total = sum(p.stat().st_size for p in COMMANDS.glob("*.md"))
    assert total <= TOTAL_BUDGET, (
        f"Summe core/commands/*.md = {total} Bytes, Budget {TOTAL_BUDGET}"
    )


# #828: test_anchor_headings_kept gestrichen; die Ankerueberschriften sichert der
# generische Querverweis-Test tests/test_commands_slim_677.py::test_step_cross_references_resolve.
