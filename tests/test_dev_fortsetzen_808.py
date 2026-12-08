"""TDD RED — Issue #808: developer-agent fortsetzen statt neu starten.

Spec: docs/specs/fast/fix-808-dev-folgelaeufe.md

Textpruefungen an core/commands/50-implement.md und core/commands/40-tdd-red.md
(AC-1 bis AC-4) sowie die Synchronitaet der generierten Skills (AC-5).
#823: geprueft werden Schnittstellen-Token im Gesamttext, keine Abschnitte.
"""

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
IMPLEMENT_CMD = REPO_ROOT / "core" / "commands" / "50-implement.md"
RED_CMD = REPO_ROOT / "core" / "commands" / "40-tdd-red.md"

AGENT_ID = re.compile(r"Agent-?\s?ID|agentId|agent_id", re.IGNORECASE)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# #823: Schnittstellen-Token im Gesamttext statt Abschnittsanker und Prosa-Regex.

def test_ac1_step3_setzt_developer_agent_per_sendmessage_fort():
    """AC-1: /50-implement setzt einen vorhandenen developer-agent per SendMessage fort."""
    assert "SendMessage" in _read(IMPLEMENT_CMD), "50-implement.md nennt SendMessage nicht"


def test_ac2_rot_und_broken_setzen_denselben_agent_mit_befunden_fort():
    """AC-2: ROT- und BROKEN-Fall setzen denselben developer-agent fort (SendMessage).

    #823: ohne Prosa-Regex; der Text muss SendMessage mehr als einmal nennen
    (Erststart-Fortsetzung in Step 3 und Fix-Fortsetzung nach ROT/BROKEN).
    """
    assert _read(IMPLEMENT_CMD).count("SendMessage") >= 2, (
        "50-implement.md nennt SendMessage nicht fuer den Fix-Fall")


def test_ac3_neustart_bleibt_als_rueckfall_beschrieben():
    """AC-3: der Agent(subagent_type="developer-agent", ...)-Start bleibt beschrieben."""
    assert 'Agent(subagent_type="developer-agent"' in _read(IMPLEMENT_CMD), (
        "Neustart-Aufruf fehlt in 50-implement.md")


def test_ac4_tdd_red_haelt_agent_id_fest():
    """AC-4: /40-tdd-red haelt die Agent-ID des developer-agent fuer /50-implement fest.

    #823: Gesamttext statt Abschnitt "## Your Tasks". Das Token `agent_id`/`agentId`
    steht heute nicht im Text, daher bleibt die Schreibweise "Agent-ID" zugelassen.
    """
    text = _read(RED_CMD)
    assert AGENT_ID.search(text), "40-tdd-red nennt die Agent-ID nicht"
    assert "developer-agent" in text, "40-tdd-red nennt den developer-agent nicht"
    assert "50-implement" in text, "40-tdd-red verweist nicht auf /50-implement"


def test_ac5_skills_synchron():
    """AC-5.
    GIVEN die generierten Skills
    WHEN scripts/sync_skills.py --check laeuft
    THEN ist alles synchron (Exit 0).
    """
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "scripts" / "sync_skills.py"), "--check"],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
