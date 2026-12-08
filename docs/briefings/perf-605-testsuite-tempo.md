---
spec_file: docs/specs/fast/perf-605-testsuite-tempo.md
spec_sha256: d40f57c1638db976552a2765c97dea38c33806737c05828f2c16e73a8555993d
spec_frozen_sha256: a184517c6dc50c577a8b0b861530b9e57e90b35be365a0beaff8751b07908d4f
---

# PO-Briefing: perf-605-testsuite-tempo

- **Spec:** docs/specs/fast/perf-605-testsuite-tempo.md
- **Issue:** #605
- **Erstellt:** 2026-12-08

## Was gebaut wird

Die automatischen Prüfungen laufen auch lokal parallel, doppelte Prüfläufe entfallen, ein von Nachbarsitzungen störbarer Test wird abgeschirmt.

## Definition of Done

Der Prüflauf auf dem Server dauert unter vier Minuten, lokal sind drei Läufe protokolliert, der Messbericht steht im Ticket.

## Wie geprüft wird

Tests belegen, dass keine Prüfdatei verloren geht und der abgeschirmte Test fremde Einträge aushält; das Tempo belegt nur die Messung.

## Kritische Anmerkungen

- Ticketpunkt 3 (wortlautabhängige Tests umstellen) wandert komplett in ein Folgeticket; deine Auswahl vom 8.12. betraf nur Zeitgrenzen-Tests.
- Statt langsame Prüfläufe zu beschleunigen, werden doppelte gestrichen; Ersatz prüft nur, dass die Dateien weiter mitlaufen.

## Freigabe-Frage

Einverstanden, dass das Umstellen wortlautabhängiger Tests hier entfällt und im Folgeticket nachgeholt wird?

## Ampel

Ampel: rot
