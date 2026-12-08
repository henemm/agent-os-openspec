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

- Ticketpunkt 3 (wortlautabhängige Tests umstellen) entfällt; deine Auswahl vom 8.12. deckt das nicht, Reste ohne konkretes Folgeticket.
- Lokal dürfen Zeitgrenzen-Tests rot sein (dein Entscheid); drei gleiche Läufe wie im Ticket sagt die Spec nicht zu.

## Freigabe-Frage

Einverstanden, dass das Umstellen wortlautabhängiger Tests hier entfällt und in einem eigenen Ticket nachgeholt wird?

## Ampel

Ampel: rot
