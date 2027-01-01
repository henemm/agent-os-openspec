"""Drei Vorgaben des PO in der Leitstand-Anleitung (#1672, #1701, #1725).

Anleitungstests: je Regel steht der tragende Wortlaut im richtigen Abschnitt.
"""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
FASSUNGEN = [REPO / "core" / "agents" / "leitstand.md", REPO / ".claude" / "agents" / "leitstand.md"]


def _abschnitt(pfad: Path, titel: str) -> str:
    text = pfad.read_text(encoding="utf-8")
    rest = text.split(f"\n## {titel}\n", 1)[1]
    return re.sub(r"\s+", " ", rest.split("\n## ", 1)[0])


@pytest.mark.parametrize("pfad", FASSUNGEN, ids=["core", "cloud"])
def test_alte_tickets_werden_vor_dem_start_geprueft(pfad):
    text = _abschnitt(pfad, "Auslasten")
    assert "älter als vier Wochen" in text
    assert "Problem noch da? schon anders gelöst? noch gewollt?" in text
    assert "Überholtes schließt du mit Beleg" in text
    assert "erste Frage, samt Herkunft des Tickets" in text
    assert "Ein freier Platz ersetzt diese Prüfung nicht" in text


@pytest.mark.parametrize("pfad", FASSUNGEN, ids=["core", "cloud"])
def test_entwurf_nach_bedienkonzept_geht_nicht_an_den_po(pfad):
    text = _abschnitt(pfad, "Wartemeldungen")
    assert "Abschnitt „Bedienkonzept“" in text
    assert "`~/.claude/pwa-standard.md`" in text
    assert "wofür das Bedienkonzept keine Regel hat" in text
    assert "lässt sie dort ergänzen" in text


@pytest.mark.parametrize("pfad", FASSUNGEN, ids=["core", "cloud"])
def test_uebliche_praxis_entscheidet_vor_jeder_frage(pfad):
    text = _abschnitt(pfad, "Entscheidungen des PO")
    assert "Vor jeder Frage an den PO prüfst du, ob übliche Praxis die Antwort gibt" in text
    assert "entscheidest du danach selbst und meldest nur das Ergebnis" in text
    assert "seine Ziele abweichen könnten" in text
    assert "Freigabe je Epic und je Ticket mit Neuem für Nutzer" in text
