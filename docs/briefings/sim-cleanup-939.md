---
spec_file: docs/specs/fast/sim-cleanup-939.md
spec_sha256: bd9a1659417fea2be349e8d88ac9d4a8173c9bdd0545ee42b88da45decd97c58
spec_frozen_sha256: 4f25c27fdf320937f66224f58e2a22970b26d65ec306ba2779af9b3c8200a141
---

# PO-Briefing: sim-cleanup-939

- **Spec:** docs/specs/fast/sim-cleanup-939.md
- **Issue:** #939
- **Erstellt:** 2026-12-15

## Was gebaut wird

Beim Ticket-Abschluss löscht das System automatisch dessen Test-Simulatoren sowie eigene Geräte, die älter als drei Tage ungenutzt sind.

## Definition of Done

Nach Ticket-Abschluss fehlen dessen Simulator-Geräte, Standard-, gebootete und von anderen aktiven Tickets genutzte Geräte bleiben, und der Abschluss läuft immer durch.

## Wie geprüft wird

Automatische Tests mit simuliertem Simulator-Werkzeug prüfen Auswahl und Löschen; echte Geräte auf dem iMac werden nicht getestet.

## Kritische Anmerkungen

- Zuordnung zu Tickets erfolgt nur über den Gerätenamen; Geräte ohne passenden Namen oder ohne Nutzungsdatum werden nie gelöscht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
