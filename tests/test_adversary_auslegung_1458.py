"""#1458: Auslegungsfragen der Gegenprüfung landen nie beim PO."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _t(p):
    return (ROOT / p).read_text(encoding="utf-8")


def test_ac1_adversary_prompt_klarstellung_statt_ambiguous():
    s = _t("core/agents/implementation-validator.md")
    # #1712: ohne Spec gilt die Regel fuer das Ticket.
    assert "Klarstellung nötig" in s
    assert "A merely interpretable ticket is not AMBIGUOUS" in s
    assert "Produktumfang oder sichtbares Verhalten" in s
    assert "User should review F003" not in s


def test_ac3_claude_md_adversary_limit():
    s = _t("CLAUDE.md")
    assert "AMBIGUOUS → User fragen" not in s
    # #1714: CLAUDE.md nach Projektvorlage ohne Phasen; das Adversary-Limit steht in
    # 50-implement (geprüft in AC-2), nicht mehr in CLAUDE.md.
