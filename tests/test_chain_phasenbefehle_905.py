"""#905: Jeder Phasenbefehl mit Auto-Folgeschritt endet mit `workflow.py chain`.

Fehlt der chain-Aufruf in einem Phasenbefehl, bleibt die Kette im
Auto-Modus nach dieser Phase stehen (so geschehen nach /00-intake).
"""
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parent.parent
COMMANDS = ROOT / "core" / "commands"

# Phasenbefehl -> Folgeskills, die per chain erreichbar sein muessen
CHAIN_FOLGE = [
    ("00-intake", "30-write-spec"),
    ("00-intake", "10-context"),
    ("10-context", "20-analyse"),
    ("20-analyse", "30-write-spec"),
    ("30-write-spec", "40-tdd-red"),
    ("40-tdd-red", "50-implement"),
    ("50-implement", "60-validate"),
]


def _chain_re(skill: str) -> "re.Pattern[str]":
    return re.compile(r"workflow\.py chain " + re.escape(skill) + r"\b")


@pytest.mark.parametrize("befehl,folge", CHAIN_FOLGE)
def test_phasenbefehl_ruft_chain_auf(befehl, folge):
    text = (COMMANDS / f"{befehl}.md").read_text(encoding="utf-8")
    assert _chain_re(folge).search(text), (
        f"core/commands/{befehl}.md ruft nicht `workflow.py chain {folge}` auf"
    )


def test_intake_phasenende_mit_chain_auswertung():
    text = (COMMANDS / "00-intake.md").read_text(encoding="utf-8")
    assert "**Phasenende:**" in text
    assert "CHAIN=call" in text
    assert "handoff" in text


@pytest.mark.parametrize("folge", ["30-write-spec", "10-context"])
def test_intake_skill_enthaelt_chain(folge):
    """AC-4: die generierte SKILL.md traegt dieselbe chain-Zeile.

    sync_skills.py ersetzt `python3 .claude/hooks/workflow.py` durch `$WF`.
    """
    text = (ROOT / "skills" / "00-intake" / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(r"(workflow\.py|\$WF) chain " + re.escape(folge) + r"\b", text)
