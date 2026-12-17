---
spec_file: docs/specs/fast/dirigent-auslastung-selbst-messen.md
spec_sha256: 05dd79f2ddbd4aa611b22a3b67d5bfa68f2f23a862112380c143d90a45342bfa
spec_frozen_sha256: de45213cc30a1e25b98d077595c6536d19831ede1572d545f145e789a3f4fa22
---

# PO-Briefing: dirigent-auslastung-selbst-messen

- **Spec:** docs/specs/fast/dirigent-auslastung-selbst-messen.md
- **Issue:** #1066
- **Erstellt:** 2026-12-17

## Was gebaut wird

Der Dirigent misst selbst, wie ausgelastet die Rechner sind, ohne das private Infrastruktur-Projekt.

## Definition of Done

Auch ohne das private Projekt starten auf kritisch ausgelasteten Rechnern keine neuen Sitzungen; bei dir sperrt der Dienst wie vorher.

## Wie geprüft wird

Automatische Tests prüfen Sperrschwellen, Messwege und Ausfälle; den Vergleich mit der alten Messung im laufenden Betrieb decken sie nicht ab.

## Kritische Anmerkungen

- Der Vergleich alt gegen neu hat keinen beschriebenen Prüfschritt; ohne hohe Auslastung beweist er wenig.
- Fällt nur ein Rechner aus, entsteht wie bisher keine Protokollzeile; er bleibt unbemerkt ungesperrt.
- Kein Kriterium verlangt, dass ein Linux-Rechner mit ausreichend freiem Speicher ungesperrt bleibt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
