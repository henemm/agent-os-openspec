---
spec_file: docs/specs/fast/fix-1166-voraussetzung-schreibweisen.md
spec_sha256: 62421f3ea8d70396d41ce7f0c593d5a756d6959d9021711264bcdaeea53f04df
spec_frozen_sha256: 762220010930ca8fbc58560609c062f2dde17458d71911a0a472950989e34b0a
---

# PO-Briefing: fix-1166-voraussetzung-schreibweisen

- **Spec:** docs/specs/fast/fix-1166-voraussetzung-schreibweisen.md
- **Issue:** #1166
- **Erstellt:** 2026-12-17

## Was gebaut wird

Der Dirigent liest weitere Schreibweisen von „Voraussetzung: #N“ richtig, damit Aufgaben nicht zu früh starten.

## Definition of Done

Alle im Ticket genannten Schreibweisen werden richtig gelesen, „Keine Voraussetzung“ lässt nichts warten, und die Korrektur ist veröffentlicht.

## Wie geprüft wird

Automatische Tests belegen jede genannte Schreibweise und das bisherige Verhalten; andere, ungenannte Formulierungen prüfen sie nicht.

## Kritische Anmerkungen

- Folgt nach Gedankenstrich-Text eine Nummer ohne Trennwort, zählt sie nicht; die Aufgabe könnte zu früh starten.
- Die Umsetzung beginnt erst, wenn eine andere, vorausgehende Änderung übernommen ist.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
