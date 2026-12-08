"""Auto-Chaining am Phasenende von 40-tdd-red und 50-implement (#147, #826).

Seit #147 rufen `40-tdd-red` und `50-implement` den Folge-Skill selbst auf.
Die Schnittstelle dafuer ist der Kettenaufruf `workflow.py chain <skill>`
(im Skill als `$WF chain <skill>`), dessen erste Ausgabezeile Claude
auswertet. Er muss nach dem Phasenwechsel `workflow.py phase <phase>`
stehen, sonst greift die Kette, bevor die neue Phase im State steht.

#826: Geprueft werden nur noch diese Aufruf-Tokens und ihre Reihenfolge,
nicht mehr der Prosa-Satz der Chaining-Anweisung, alte Stop-Saetze oder
Abschnittsueberschriften (Begruendung der Streichungen in
docs/artifacts/wortlaut-tests-826/streichungen.md).
"""

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

TDD_RED_SKILL = REPO_ROOT / "skills" / "40-tdd-red" / "SKILL.md"
TDD_RED_COMMAND = REPO_ROOT / "core" / "commands" / "40-tdd-red.md"
FIFTY_SKILL = REPO_ROOT / "skills" / "50-implement" / "SKILL.md"
FIFTY_COMMAND = REPO_ROOT / "core" / "commands" / "50-implement.md"

# Aufrufpraefix: im Befehl `python3 .claude/hooks/workflow.py`, im Skill `$WF`.
_CALL = r"(?:workflow\.py|\$WF)"


def _token_index(text: str, subcommand: str, arg: str) -> int:
    m = re.search(rf"{_CALL} {subcommand} {re.escape(arg)}\b", text)
    return m.start() if m else -1


def _assert_chain_after_phase(path: Path, phase: str, skill: str) -> None:
    text = path.read_text()
    rel = path.relative_to(REPO_ROOT)
    phase_idx = _token_index(text, "phase", phase)
    chain_idx = _token_index(text, "chain", skill)
    assert phase_idx != -1, f"{rel}: Phasenwechsel `workflow.py phase {phase}` fehlt"
    assert chain_idx != -1, f"{rel}: Kettenaufruf `workflow.py chain {skill}` fehlt"
    assert chain_idx > phase_idx, (
        f"{rel}: `workflow.py chain {skill}` steht vor `workflow.py phase {phase}` — "
        "die Kette darf erst nach dem Phasenwechsel greifen."
    )


@pytest.mark.parametrize("path", [TDD_RED_SKILL, TDD_RED_COMMAND], ids=["skill", "command"])
def test_tdd_red_chains_to_50_implement_after_phase_transition(path):
    _assert_chain_after_phase(path, "phase6_implement", "50-implement")


@pytest.mark.parametrize("path", [FIFTY_SKILL, FIFTY_COMMAND], ids=["skill", "command"])
def test_fifty_implement_chains_to_60_validate_after_phase_transition(path):
    _assert_chain_after_phase(path, "phase7_validate", "60-validate")
