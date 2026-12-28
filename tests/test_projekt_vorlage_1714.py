"""Issue #1714: gemeinsame Vorlage für die CLAUDE.md aller Projekte.

Der Rollen-Block steht in jedem Repo wortgleich; dieses Repo ist selbst ein
Projekt und trägt ihn ebenfalls. Weder Block noch CLAUDE.md verweisen auf
Phasen oder Freigabewörter.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VORLAGE = REPO_ROOT / "templates" / "projekt-claude-md.md"
CLAUDE_MD = REPO_ROOT / "CLAUDE.md"

START = "\n<!-- vorlage:rollen -->\n"
ENDE = "\n<!-- /vorlage:rollen -->"


def _block(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    assert text.count(START) == 1 and text.count(ENDE) == 1, path
    return text[text.index(START):text.index(ENDE)]


def test_rollenblock_wortgleich_in_claude_md():
    assert _block(VORLAGE) == _block(CLAUDE_MD)


def test_rollenblock_enthaelt_kernvorgaben():
    block = _block(VORLAGE)
    assert "## Rollen und Zusammenarbeit" in block
    for token in ("Product Owner", "Tech Lead", "jetzt ist ein Test möglich",
                  "zuerst rot und dann grün", "CI grün vor dem Merge",
                  "Ablauf je Ticket", "Freigabewörter gibt es nicht"):
        assert token in block, token


def test_ohne_phasen_und_freigabewoerter():
    for path in (CLAUDE_MD,):
        text = path.read_text(encoding="utf-8")
        assert not re.search(r"/[1-6]0-[a-z]", text), f"{path.name}: Phasenbefehl"
        assert not re.search(r"\bphase\d", text), f"{path.name}: Phasenname"
        for wort in ("„approved“", "\"approved\"", "„go“", "„override“", "auto-approve"):
            assert wort not in text, f"{path.name}: {wort}"
    block = _block(VORLAGE)
    assert not re.search(r"`(approved|go|override)`", block)
