"""TDD RED — Issue #808: developer-agent fortsetzen statt neu starten.

Spec: docs/specs/fast/fix-808-dev-folgelaeufe.md

Textpruefungen an core/commands/50-implement.md und core/commands/40-tdd-red.md
(AC-1 bis AC-4, heute rot) sowie die Synchronitaet der generierten Skills (AC-5).
Geprueft wird jeweils nur der passende Abschnitt (per Ueberschrift herausgeschnitten).
"""

import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
IMPLEMENT_CMD = REPO_ROOT / "core" / "commands" / "50-implement.md"
RED_CMD = REPO_ROOT / "core" / "commands" / "40-tdd-red.md"

CONTINUE_WORDS = re.compile(r"fortsetz|fortgesetzt|Fortsetzung|weiterf(ü|ue)hr", re.IGNORECASE)
FALLBACK_WORDS = re.compile(
    r"R(ü|ue)ckfall|Fallback|scheitert|fehlschl(ä|ae)gt|nicht (mehr )?erreichbar",
    re.IGNORECASE,
)
RESTART_STEP3 = re.compile(r"erneut\s*\(Step 3\)", re.IGNORECASE)
RESTART_DEV = re.compile(r"Developer[ -]Agent erneut", re.IGNORECASE)
AGENT_ID = re.compile(r"Agent-?\s?ID|agentId|agent_id", re.IGNORECASE)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _section(text: str, heading_re: str, level: int) -> str:
    """Schneidet den Abschnitt ab der passenden Ueberschrift bis zur naechsten
    Ueberschrift gleicher oder hoeherer Ebene heraus."""
    lines = text.splitlines()
    start = None
    for i, line in enumerate(lines):
        if re.match(r"^#{%d}\s" % level, line) and re.search(heading_re, line):
            start = i
            break
    assert start is not None, f"Ueberschrift {heading_re!r} (Ebene {level}) fehlt"
    end = len(lines)
    for j in range(start + 1, len(lines)):
        m = re.match(r"^(#+)\s", lines[j])
        if m and len(m.group(1)) <= level:
            end = j
            break
    return "\n".join(lines[start:end])


def _step3() -> str:
    return _section(_read(IMPLEMENT_CMD), r"Step 3\b", 3)


def _step8b() -> str:
    return _section(_read(IMPLEMENT_CMD), r"8b\.", 4)


def test_ac1_step3_setzt_developer_agent_per_sendmessage_fort():
    """AC-1.
    GIVEN /50-implement Step 3
    WHEN ein developer-agent desselben Workflows in der Sitzung existiert
    THEN schreibt der Text vor, ihn per SendMessage fortzusetzen statt neu zu starten.
    """
    step3 = _step3()
    assert "SendMessage" in step3, "Step 3 nennt SendMessage nicht"
    assert CONTINUE_WORDS.search(step3), "Step 3 spricht nicht vom Fortsetzen"
    assert re.search(r"(desselben|gleichen|dieses) Workflows", step3), (
        "Step 3 beschraenkt das Fortsetzen nicht auf denselben Workflow"
    )


def test_ac2_rot_und_broken_setzen_denselben_agent_mit_befunden_fort():
    """AC-2.
    GIVEN ein BROKEN-Verdict (Step 8b) oder ein roter GREEN-Lauf (Step 3, ROT)
    WHEN gefixt wird
    THEN verlangt der Text die Fortsetzung desselben developer-agent mit der
         Befundliste; kein 'Developer Agent erneut (Step 3)'-Neustart mehr.
    """
    step8b = _step8b()
    assert not RESTART_STEP3.search(step8b), "Step 8b verlangt noch 'erneut (Step 3)'"
    assert not RESTART_DEV.search(step8b), "Step 8b verlangt noch 'Developer Agent erneut'"
    assert "SendMessage" in step8b, "Step 8b nennt SendMessage fuer den Fix nicht"
    assert re.search(r"Befund", step8b), "Step 8b nennt keine Befundliste"
    assert re.search(r"(desselben|denselben|gleichen) developer-agent", step8b, re.IGNORECASE), (
        "Step 8b verlangt nicht denselben developer-agent"
    )

    step3 = _step3()
    rot_lines = [l for l in step3.splitlines() if re.search(r"\bROT\b", l)]
    assert rot_lines, "Step 3 beschreibt den roten Lauf nicht"
    rot = "\n".join(rot_lines)
    assert not RESTART_DEV.search(rot), "ROT-Fall verlangt noch 'Developer Agent erneut'"
    assert "SendMessage" in rot or CONTINUE_WORDS.search(rot), (
        "ROT-Fall verlangt keine Fortsetzung desselben developer-agent"
    )


def test_ac3_neustart_bleibt_als_rueckfall_beschrieben():
    """AC-3.
    GIVEN kein developer-agent dieses Workflows in der Sitzung
    WHEN Step 3 laeuft
    THEN bleibt der Agent(subagent_type="developer-agent", ...)-Start als Rueckfall beschrieben.
    """
    step3 = _step3()
    assert 'Agent(subagent_type="developer-agent"' in step3, "Neustart-Aufruf fehlt in Step 3"
    assert FALLBACK_WORDS.search(step3), (
        "Step 3 beschreibt den Neustart nicht als Rueckfall (kein Agent / Fortsetzung scheitert)"
    )
    assert re.search(r"kein(en)? (solche[rn]? )?(developer-agent|Agent)", step3, re.IGNORECASE), (
        "Step 3 nennt den Fall 'kein developer-agent dieses Workflows' nicht"
    )


def test_ac4_tdd_red_haelt_agent_id_fest():
    """AC-4.
    GIVEN /40-tdd-red
    WHEN die roten Tests ein developer-agent schreibt
    THEN haelt der Orchestrator laut Text dessen Agent-ID fuer /50-implement fest.
    """
    tasks = _section(_read(RED_CMD), r"Your Tasks", 2)
    assert AGENT_ID.search(tasks), "40-tdd-red nennt die Agent-ID nicht"
    assert "developer-agent" in tasks, "40-tdd-red nennt den developer-agent nicht"
    assert "50-implement" in tasks, "40-tdd-red verweist nicht auf /50-implement"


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
