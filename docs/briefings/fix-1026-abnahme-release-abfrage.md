---
spec_file: docs/specs/fast/abnahme-release-abfrage-1026.md
spec_sha256: 0c8d0abc122909b8a3fcc673ff69e6f3d887f8276b8cb23510938a2528b07b03
spec_frozen_sha256: ba87055ddb87d99f55b120770a76635aea3be4f360f426d6595a6151bd2ebfb0
---

# PO-Briefing: fix-1026-abnahme-release-abfrage

- **Spec:** docs/specs/fast/abnahme-release-abfrage-1026.md
- **Issue:** #1026
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Dirigent erkennt veröffentlichte Releases auch ab Patch-Nummer 100 und öffnet deshalb keine Issues fälschlich.

## Definition of Done

Ein echter Abruf zeigt das jüngste Release, die Korrektur ist ausgeliefert, und wirklich fehlende Releases werden weiterhin gemeldet.

## Wie geprüft wird

Tests mit nachgestellten Antworten prüfen Auswahl und Fehlerfälle; das Zusammenspiel mit GitHub zeigt nur ein einmaliger echter Abruf.

## Kritische Anmerkungen

- Nur die 100 zuletzt angelegten Releases zählen; ein sehr alter, spät veröffentlichter Entwurf bliebe unsichtbar.
- Das Schließen von #1021 steht nur als Handschritt nach Auslieferung, nicht in der Fertig-Liste.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
