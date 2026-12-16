---
spec_file: docs/specs/fast/fix-1035-dirigent-fehlstart-reste.md
spec_sha256: b1de87092d52848854c87bd40164cbf8f59077d96964eb529318059648cab2db
spec_frozen_sha256: 1a26b22bc42e248fe97fc74179cef21981d450bbf3dd97039c855eb27959823e
---

# PO-Briefing: fix-1035-dirigent-fehlstart-reste

- **Spec:** docs/specs/fast/fix-1035-dirigent-fehlstart-reste.md
- **Issue:** #1035
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Dirigent wiederholt unbekannte Befehle in Kurzform, beendet hängende Limit-Pausen und bewahrt manuelle Entsperrungen.

## Definition of Done

Unbekannter Befehl führt zum Kurzbefehl, hängende Limit-Pausen zählen nach sechs Stunden als Fehlstart, Entsperren wartet oder meldet Fehler.

## Wie geprüft wird

Automatische Tests sollen Befehlswahl, Fristen und Sperrverhalten belegen, jedoch nicht, wie echte Zielrechner reagieren.

## Kritische Anmerkungen

- Rechner ohne Plugin scheitern weiterhin beim ersten Start; erst der zweite Versuch soll klappen.
- Ist die Fehlermeldung unlesbar oder anders formuliert, scheitert auch der zweite Versuch und sperrt das Issue.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
