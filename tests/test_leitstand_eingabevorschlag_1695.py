"""Leitstand hält den grauen Eingabevorschlag nicht für eine PO-Antwort — #1695."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _abschnitt(datei: str) -> str:
    text = (REPO_ROOT / datei).read_text(encoding="utf-8")
    return " ".join(text.split("## Wartemeldungen", 1)[1].split("\n## ", 1)[0].split())


def test_regel_steht_bei_den_wartemeldungen():
    for datei in ("core/agents/leitstand.md", ".claude/agents/leitstand.md"):
        text = _abschnitt(datei)
        assert "Text in der Eingabezeile ist nie eine Antwort" in text, datei
        assert "Eingabevorschlag" in text, datei
        assert "weder abschicken noch" in text, datei
