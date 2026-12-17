---
spec_file: docs/specs/fast/fix-1075-wartet-ohne-workflow.md
spec_sha256: 666ff676197ac5ed2ca5d1f0d228bd3b22e26da47fefd64a2676f27c047cff0e
spec_frozen_sha256: 93a49a70e8ed14d775477d30cf67fe71b16d84819b3acb3de22f6e52126cb332
---

# PO-Briefing: fix-1075-wartet-ohne-workflow

- **Spec:** docs/specs/fast/fix-1075-wartet-ohne-workflow.md
- **Issue:** #1075
- **Erstellt:** 2026-12-17

## Was gebaut wird

Bei bekannter Aufgabe erfährst du auch ohne angelegten Workflow, wenn eine Sitzung auf dich wartet oder hängt.

## Definition of Done

Eine fragende Sitzung ohne Workflow erscheint im laufenden Betrieb nachweislich im Dienstprotokoll, belegt am Issue.

## Wie geprüft wird

Tests mit erfundenen Sitzungen prüfen Meldungen und die Datengrundlage der Anzeigen, nicht die sichtbare Übersicht oder Leiste.

## Kritische Anmerkungen

- Laut Spec brauchen Übersicht und Leiste keine Änderung; ihre Anzeige selbst wird weder getestet noch abgenommen.
- Beim Warten ist ausdrücklich nur der Fall einer offenen Auswahlfrage als Abnahmekriterium beschrieben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
