---
spec_file: docs/specs/fast/handoff-cleanup-self-entfernen.md
spec_sha256: 561172e4c13d7dfbd7920abf6b2e62e47d0aeab8f510758cf7f8b82005997b7f
spec_frozen_sha256: 7ee61909aa1483c5e50e2e403916131634e6878d95cb6135b5674c4846ab8ab0
---

# PO-Briefing: handoff-cleanup-self-entfernen

- **Spec:** docs/specs/fast/handoff-cleanup-self-entfernen.md
- **Issue:** #1384
- **Erstellt:** 2026-12-22

## Was gebaut wird

Das alte Selbst-Schliessen der Vorgängerin nach einem Fernstart, das nur das abgeschaltete alte herdr bedient, wird entfernt.

## Sichtbare Änderung

- **Heute:** Ein Übergabe-Start meldet eine Zeile "CLEANUP=" und kann an anderen Orten als dem MacBook einen Fernstart versuchen.
- **Danach:** Die Zeile "CLEANUP=" erscheint nicht mehr. Für jeden Ort ausser dem MacBook startet die Sitzung lokal.
- **Was wegfällt oder schlechter wird:** Das Selbst-Schliessen nach altem Muster und der Fernstart ausserhalb des MacBooks entfallen. Übergabe-Aufräumen, MacBook-Start und "STARTED=" bleiben.

## Definition of Done

Das Selbst-Schliessen ist aus dem Code verschwunden, die betroffenen Tests sind grün, nichts bleibt im Hintergrund laufen, das Release ist veröffentlicht.

## Wie geprüft wird

Automatische Tests prüfen Entfernung, stillen Aufruf und lokalen Start; echtes Schliessen über die neue App wird nicht neu getestet.

## Kritische Anmerkungen

- Von der Anfrage lag nur der Titel vor; der Wegfall des Fernstarts ausserhalb des MacBooks konnte nicht gegen den Ticket-Text geprüft werden.
- AC-4 und AC-5 haben keinen eigenen neuen Test, nur Lauf der bestehenden Tests und manuelle Prozessprüfung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
