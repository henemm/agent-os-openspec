"""Cockpit: keine Klasse hat zwei Methoden gleichen Namens (#1335). Die spätere überschrieb die frühere
(`karte`) und ließ „Entscheidungen“ bei offener Frage abstürzen. Nur Textprüfung, kein node nötig."""
import re
from collections import Counter
from pathlib import Path

COCKPIT = Path(__file__).resolve().parent.parent / "core" / "herdr-app" / "openspec-cockpit"
KOPF = re.compile(r"^  (?:static\s+|async\s+|get\s+|set\s+)?(#?[A-Za-z_$][\w$]*)\([^)]*\)\s*\{\s*$")


def doppelte(text):
    """Methoden je Klasse (Einrückung 2 Leerzeichen, Klassenkopf in Spalte 0)."""
    fehler, klasse, namen = [], None, Counter()
    for zeile in text.splitlines():
        m = re.match(r"^(?:export\s+(?:default\s+)?)?class\s+(\w+)", zeile)
        if m:
            klasse, namen = m.group(1), Counter()
            continue
        if zeile.startswith("}"):
            fehler += [f"{klasse}.{n}" for n, c in namen.items() if c > 1]
            klasse = None
            continue
        k = KOPF.match(zeile)
        if klasse and k and k.group(1) not in ("if", "for", "while", "switch", "catch"):
            namen[k.group(1)] += 1
    return fehler


def test_keine_doppelten_methoden():
    for datei in sorted(COCKPIT.glob("*.js")):
        assert doppelte(datei.read_text()) == [], datei.name


def test_pruefung_erkennt_doppelung():
    assert doppelte("class A {\n  karte(t, x) {\n  }\n  karte(t, p) {\n  }\n}\n") == ["A.karte"]


def test_epic_karte_hat_eigenen_namen():
    text = (COCKPIT / "main.js").read_text()
    assert "epicKarte" not in text and "karte(t, x) {" in text  # #1334: die Epic-Karte der Schublade entfällt, die Entscheidungskarte bleibt
