---
spec_file: docs/specs/feat-781-direkt-weg.md
spec_sha256: 6827435d7fd41e6f5fabe165651b944a0ba32d34ec05a709ad64ede831566e2d
spec_frozen_sha256: ea5c2a0b2e33b0c0b65858c9eddaee51b88b8a767c7480a230ad989024cc3cf5
---

# PO-Briefing: direkt-weg-kleinaufgaben

- **Spec:** docs/specs/feat-781-direkt-weg.md
- **Issue:** #781
- **Erstellt:** 2026-12-07

## Was gebaut wird

Kleine Aufgaben laufen künftig auf einem dritten, schlanken Weg „Direkt“: ändern, testen, ausliefern in einer Sitzung.

## Definition of Done

Eine Kleinaufgabe läuft ohne Spec, Briefing und Freigabe durch, eine zu große lässt sich verlustfrei hochstufen, und der Verbrauchsbericht zeigt den Weg.

## Wie geprüft wird

Tests belegen Durchlauf, 30-Zeilen-Grenze, Hochstufen, bleibende Schutzregeln und Berichtsspalte; ob das Modell Kleinaufgaben richtig einstuft, prüft kein Test.

## Kritische Anmerkungen

- Schutz vor Datenverlust, im Ticket ausdrücklich genannt, wird in der Spec weder erwähnt noch für den Direkt-Weg getestet.
- Geprüft wird nur die Zeilenzahl beim Abschluss; Dateizahl und Sperre für Schutzlogik bleiben bloße Anweisung an das Modell.
- Die Einsparung wird erst nach Auslieferung gemessen, nicht per Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
