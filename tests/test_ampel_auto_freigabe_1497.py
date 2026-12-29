"""Grüne Ampel gibt die Spec in jedem Modus selbst frei (#1497)."""
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = REPO_ROOT / "core" / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import test_spec_ampel_470 as t470  # noqa: E402

MODI = ["manual", "auto"]


def test_texte_ohne_bestaetigungsbitte():
    """AC-4: kein Plugin-Text bittet bei grüner Ampel um `approved`."""
    dateien = [*(REPO_ROOT / "core/commands").glob("*.md"),
               *(REPO_ROOT / "core/agents").glob("*.md"),
               REPO_ROOT / "docs/bedienung.md"]
    for f in dateien:
        assert "Keine offene Frage, nur Bestätigung" not in f.read_text(), f
