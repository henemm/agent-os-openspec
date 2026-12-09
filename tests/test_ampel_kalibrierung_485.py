"""Ampel-Kalibrierung und keine Freigabe per Auswahldialog (Issue #485) — AC-1 bis AC-4.

Spec: docs/specs/fix-485-ampel-kalibrierung.md
Textvertraege per Dateilesen; AC-3 per Import von workflow.check_briefing_content/parse_ampel.
Die Prosa-Regeln des po-briefer (Rot-/Nicht-rot-Gruende) prueft kein Test mehr (#827); die
Parser-Schnittstelle `## Ampel` / `Ampel: gruen|rot` sichert tests/test_spec_ampel_470.py.
"""

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
WRITE_SPEC = REPO_ROOT / "core" / "commands" / "30-write-spec.md"
WRITE_SPEC_SKILL = REPO_ROOT / "skills" / "30-write-spec" / "SKILL.md"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).lower()


def test_green_briefing_without_question_passes_gate():
    sys.path.insert(0, str(HOOKS_DIR))
    import workflow

    briefing = (
        "# PO-Briefing: demo\n\n"
        "- **Spec:** docs/specs/demo.md\n\n"
        "## Was gebaut wird\n\n"
        "Nutzer koennen kuenftig mit einem Klick etwas ausloesen, das heute fehlt.\n\n"
        "## Definition of Done\n\n"
        "Fertig ist es, wenn der Klick sichtbar etwas ausloest und das automatisch geprueft wird.\n\n"
        "## Wie geprueft wird\n\n"
        "Ein automatischer Test klickt stellvertretend und prueft das sichtbare Ergebnis.\n\n"
        "## Kritische Anmerkungen\n\n"
        "- Keine offene Entscheidung fuer den PO.\n\n"
        "## Freigabe-Frage\n\n"
        "Keine – Ampel gruen.\n\n"
        "## Ampel\n\n"
        "Ampel: gruen\n"
    )
    assert workflow.check_briefing_content(briefing) is None
    assert workflow.parse_ampel(briefing) == "green"


# Wortlaut bewusst festgeschrieben (#817): Freigabe-Regel kommt beim PO an; per Auswahldialog sieht der phase_listener die Freigabe nicht
def test_write_spec_forbids_dialog_approval():
    for path in (WRITE_SPEC, WRITE_SPEC_SKILL):
        text = _read(path)
        assert "AskUserQuestion" in text, path
        low = _norm(text)
        assert "nie per auswahldialog" in low or "nicht per auswahldialog" in low, path
