"""#1166: Randschreibweisen der Zeile „Voraussetzung: #N“.

Spec: docs/specs/fast/fix-1166-voraussetzung-schreibweisen.md (AC-1 bis AC-5).
Baut auf `dirigent.vorgaenger_refs` (#1146) auf. Alles mit erfundenen Daten.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "core" / "hooks"))

import dirigent  # noqa: E402


def _nummern(text):
    return sorted(n for _, n in dirigent.vorgaenger_refs(text))


# --- AC-1: Klammer in der Klammer --------------------------------------------------------

@pytest.mark.parametrize("text, soll", [
    ("Voraussetzungen: #69 (Modell `foo()`) + #70", [69, 70]),
    ("Voraussetzungen: #69 (Modell (siehe #5) fertig) + #70", [69, 70]),
])
def test_ac1_verschachtelte_klammern(text, soll):
    assert _nummern(text) == soll


# --- AC-2: fett, verlinkt, „Issue #N“ -----------------------------------------------------

@pytest.mark.parametrize("text", [
    "Voraussetzung: **#12**",
    "Voraussetzung: [#12](https://example.invalid/issues/99#99)",
    "Voraussetzung: Issue #12",
])
def test_ac2_nummer_verpackt(text):
    assert _nummern(text) == [12]


def test_ac2_verpackt_in_der_aufzaehlung():
    text = "Voraussetzungen: **#12** + [#13](https://example.invalid/13) und Issue #14"
    assert _nummern(text) == [12, 13, 14]


# --- AC-3: „sowie“ und „&“ ----------------------------------------------------------------

def test_ac3_sowie_und_kaufmanns_und():
    assert _nummern("Voraussetzungen: #5 sowie #6 & #7") == [5, 6, 7]


# --- AC-4: Gedankenstrich-Text ------------------------------------------------------------

@pytest.mark.parametrize("strich", ["–", "—"])
def test_ac4_gedankenstrich_mit_trennwort(strich):
    assert _nummern(f"Voraussetzungen: #69 {strich} Listener läuft + #70") == [69, 70]


@pytest.mark.parametrize("text", [
    "Voraussetzungen: #69 – Listener läuft, danach folgt #70",
    "Voraussetzung: #69 – Listener läuft. Danach #70.",
    "Voraussetzung: #69 – Listener läuft\n+ #70",
])
def test_ac4_gedankenstrich_ohne_trennwort(text):
    assert _nummern(text) == [69]


# --- AC-5: Verneinung ---------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "Keine Voraussetzung: #12",
    "**Keine Voraussetzung:** #12",
    "Keine **Voraussetzung**: #12",
    "keine offene Voraussetzung: #12",
    "Keine weiteren Voraussetzungen: #12",
])
def test_ac5_verneint(text):
    assert _nummern(text) == []


def test_ac5_verneinung_hebt_spaetere_zeile_nicht_auf():
    assert _nummern("Keine Voraussetzung: #12\nVoraussetzung: #13") == [13]


# --- Was sich nicht ändern darf -----------------------------------------------------------

@pytest.mark.parametrize("text", ["wartet auf #12", "blocked by #12"])
def test_bisherige_formen(text):
    assert _nummern(text) == [12]


def test_spaetere_erwaehnung_zaehlt_nicht():
    assert _nummern("Voraussetzung: #9 (Schritt 1). Danach #10.") == [9]
