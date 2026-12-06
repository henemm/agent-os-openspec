"""Gemeinsamer Helfer „Befehl + Doku“ für Wortlaut-Tests (Issue #740).

Ein Wortlaut, der aus `core/commands/<name>.md` in den Hintergrund
`docs/befehle/<name>.md` umgezogen ist, gilt weiter als vorhanden. Wortlaut-Tests
der Regel (b) aus der Spec lesen deshalb `befehl_und_doku(name)` statt nur den Befehl.

`norm` fasst Leerraum (auch Zeilenumbrüche und Einrückung) zu einem Leerzeichen
zusammen, damit ein wörtlich umgezogener Absatz auch nach neuem Zeilenumbruch gefunden wird.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
COMMANDS = REPO_ROOT / "core" / "commands"
DOCS = REPO_ROOT / "docs" / "befehle"


def _stem(name: str) -> str:
    return name[:-3] if name.endswith(".md") else name


def befehl(name: str) -> str:
    """Text von `core/commands/<name>.md`."""
    return (COMMANDS / f"{_stem(name)}.md").read_text(encoding="utf-8")


def doku(name: str) -> str:
    """Text von `docs/befehle/<name>.md`, leer, wenn es die Datei nicht gibt."""
    path = DOCS / f"{_stem(name)}.md"
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def befehl_und_doku(name: str) -> str:
    """Befehl und Hintergrund-Doku zusammen (Befehl zuerst)."""
    return befehl(name) + "\n\n" + doku(name)


def norm(text: str) -> str:
    """Leerraum zusammenfassen (Vergleich unabhängig vom Zeilenumbruch)."""
    return re.sub(r"\s+", " ", text).strip()


def enthaelt(haystack: str, needle: str) -> bool:
    return norm(needle) in norm(haystack)
