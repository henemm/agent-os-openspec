"""#1619: Anleitung zeigt den heutigen Ablauf, docs/dirigent.md ist überführt."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BEDIENUNG = (ROOT / "docs" / "bedienung.md").read_text()


def test_ac1_dirigent_datei_weg_und_keine_verweise():
    assert not (ROOT / "docs" / "dirigent.md").exists()
    treffer = []
    for p in list((ROOT / "docs").glob("*.md")) + [ROOT / "README.md", ROOT / "CLAUDE.md"]:
        if re.search(r"dirigent\.md", p.read_text()):
            treffer.append(p.name)
    assert not treffer, f"Verweise in: {treffer}"


def test_ac2_reste_stehen_in_bedienung():
    for stichwort in ("rechner.json", "Auslastung", "Wartestellen", "Heutiger Standard",
                      "openspec.rolle", "openspec.stand"):
        assert stichwort in BEDIENUNG, stichwort


def test_ac3_dirigent_kein_aufrufbarer_weg():
    assert not re.search(r"(^|[\s`])/dirigent\b", BEDIENUNG)
