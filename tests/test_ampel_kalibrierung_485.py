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


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).lower()


# Wortlaut bewusst festgeschrieben (#817): Freigabe-Regel kommt beim PO an; per Auswahldialog sieht der phase_listener die Freigabe nicht