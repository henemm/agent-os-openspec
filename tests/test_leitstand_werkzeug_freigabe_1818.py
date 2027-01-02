"""Kein Ja des PO, nur weil ein Werkzeug es verlangt (#1818): Pflichtangabe `--produktfrage` und Anleitung."""

import re
from pathlib import Path

import pytest

from test_entscheidungskarte_1297 import ablegen, voll  # noqa: F401  (Fixture)

REPO = Path(__file__).resolve().parent.parent
FASSUNGEN = [REPO / "core" / "agents" / "leitstand.md", REPO / ".claude" / "agents" / "leitstand.md"]


@pytest.mark.parametrize("grund", [
    "Das Werkzeug verlangt es",
    "Werkzeug meldet „nur mit --echt (Freigabe von Henning)“",  # der Fall vom 02.01.2027 (playground-wild-poc#704)
    "Die Sitzung braucht Hennings Ja für das fehlende Leserecht",
    "Die Freigabe des PO steht so im Hinweistext",
    "Skript fordert die Bestätigung des PO",
])
def test_werkzeug_verlangt_es_ist_keine_produktfrage(ablegen, grund):  # noqa: F811
    r, aufrufe, dateien = ablegen(*voll(produktfrage=[f"rechte|{grund}"]))
    assert r.returncode == 1 and dateien == [] and aufrufe == []
    assert "kein Grund, den PO zu fragen" in r.stderr and "Sicherheitsprüfung umgehst du nie" in r.stderr


@pytest.mark.parametrize("wert", ["technik|Welche Bibliothek", "richtung", "richtung|  ", "Werkzeug verlangt es"])
def test_ohne_art_oder_inhalt_abgelehnt(ablegen, wert):  # noqa: F811
    r, aufrufe, dateien = ablegen(*voll(produktfrage=[wert]))
    assert r.returncode == 1 and dateien == [] and aufrufe == []
    assert "--produktfrage" in r.stderr and "unumkehrbar" in r.stderr


@pytest.mark.parametrize("wert", [
    "aussenwirkung|Alle Kunden bekommen eine Mail zum neuen Termin",
    "rechte|Die Buchhaltung sieht künftig auch Löhne",
    "neues|Ein neues Werkzeug für den Vertrieb auf der Startseite",
    "richtung|Soll der Text auf der Startseite kürzer werden",
    "kosten|Die Sitzung im Hotel braucht einen größeren Raum für 300 Euro",
])
def test_echte_produktfragen_gehen_durch(ablegen, wert):  # noqa: F811
    r, _, dateien = ablegen(*voll(produktfrage=[wert]))
    assert r.returncode == 0, r.stderr
    art, text = wert.split("|")
    assert f'"art": "{art}"' in dateien[0].read_text(encoding="utf-8") and text in dateien[0].read_text(encoding="utf-8")


@pytest.mark.parametrize("pfad", FASSUNGEN, ids=["core", "cloud"])
def test_anleitung_sagt_was_bei_verlangter_freigabe_gilt(pfad):
    text = re.sub(r"\s+", " ", pfad.read_text(encoding="utf-8").split("\n## Wartemeldungen\n", 1)[1].split("\n## ", 1)[0])
    for satz in ("ist allein kein Grund zu fragen (#1818", "Verlangt ein Werkzeug, ein Text oder eine Sitzung seine Freigabe",
                 "keine Außenwirkung, keine Kosten", "keine Rechte über die freigegebene Funktion samt Personenkreis hinaus", "lässt den Hinweistext berichtigen", "Sicherheitsprüfung: die umgehst du nie"):
        assert satz in text, satz
