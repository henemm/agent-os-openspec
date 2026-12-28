"""#1458: Auslegungsfragen der Gegenprüfung landen nie beim PO."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _t(p):
    return (ROOT / p).read_text(encoding="utf-8")


def test_ac1_adversary_prompt_klarstellung_statt_ambiguous():
    s = _t("core/agents/implementation-validator.md")
    assert "Spec-Klarstellung nötig" in s
    assert "Auslegung der Spec ist kein AMBIGUOUS" in s
    assert "AMBIGUOUS nur bei Produktumfang oder sichtbarem Verhalten" in s
    assert "User should review F003" not in s


def test_ac2_implement_anleitung_tech_lead_klaert():
    for p in ("core/commands/50-implement.md", "docs/befehle/50-implement.md"):
        s = _t(p)
        assert "Klarstellungen" in s, p
        assert "Tech Lead" in s, p
        assert "Produktumfang oder sichtbar" in s, p
        assert "zählt zum bestehenden Kontingent" in s, p
        assert "AMBIGUOUS → User-Review" not in s, p
        assert "AMBIGUOUS mit User-OK" not in s, p


def test_ac3_claude_md_adversary_limit():
    s = _t("CLAUDE.md")
    assert "AMBIGUOUS → User fragen" not in s
    # #1714: CLAUDE.md nach Projektvorlage ohne Phasen; das Adversary-Limit steht in
    # 50-implement (geprüft in AC-2), nicht mehr in CLAUDE.md.
