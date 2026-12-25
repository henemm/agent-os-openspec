---
spec_file: docs/specs/fast/dirigent-lebende-teile-1616.md
spec_sha256: fe5d0dd8b4cdc2370ec4e49384b0d325f36567e24678ee4e642f3d36aabc1100
spec_frozen_sha256: 99691464ab41f8f5dbfc9b95936190193ca8d801e48be65bd2e10fece02342ae
---

# PO-Briefing: dirigent-lebende-teile-1616

- **Spec:** docs/specs/fast/dirigent-lebende-teile-1616.md
- **Issue:** #1616
- **Erstellt:** 2026-12-25

## Was gebaut wird

Weiter genutzte Teile werden vom alten Dirigenten gelöst, damit dieser danach gefahrlos gelöscht werden kann.

## Definition of Done

Alle Tests sind grün, die neue Version ist veröffentlicht und das Issue geschlossen.

## Wie geprüft wird

Tests zeigen, dass die gelösten Teile ohne alte Bausteine funktionieren; den angehaltenen alten Dirigenten prüfen sie dafür nicht mehr.

## Kritische Anmerkungen

- Alter Dirigent wertet Sitzungen am Nutzungslimit nicht mehr als arbeitend; laut Spec ist er angehalten.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
