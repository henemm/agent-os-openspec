---
spec_file: docs/specs/fast/fix-1174-startregeln.md
spec_sha256: 0b91f69685d27998dcc0db0fea7a9d04d4ce066c821d8fd01bee62bc7f9f5600
spec_frozen_sha256: 141bddf10935a53d6c794a009dae35185f23011d32ce12aa0ba7073565f84595
---

# PO-Briefing: fix-1174-startregeln

- **Spec:** docs/specs/fast/fix-1174-startregeln.md
- **Issue:** #1174
- **Erstellt:** 2026-12-18

## Was gebaut wird

Der neue Dirigent übernimmt sechs bewährte Start- und Zuordnungsregeln des alten Dirigenten, plus die Regel zu wartenden Sitzungen.

## Definition of Done

Alle sieben Tests laufen grün, die Gegenprüfung besteht, und Issue #1174 ist geschlossen.

## Wie geprüft wird

Automatische Tests mit erfundenen Daten prüfen jede Regel; zwei belegen nur schon Vorhandenes, nichts wird von Hand abgenommen.

## Kritische Anmerkungen

- Issue verlangt Arbeitsordner auch für Rückfrage- und Abschlusssitzung; Spec startet nur Aufgaben- und Prüfsitzungen, der Rest entfällt.
- Änderung an gemeinsamer Voraussetzungs-Erkennung wirkt auch auf den alten Dirigenten; im Issue nicht verlangt.

## Freigabe-Frage

Darf der Wegfall von Rückfrage- und Abschlusssitzungen im neuen Dirigenten so bleiben, obwohl das Issue sie nennt?

## Ampel

Ampel: rot
