---
spec_file: docs/specs/fast/kontext-selbst-leeren.md
spec_sha256: ca4f6899fe0150562a2c2e668f7b6c23f5614f33e0c0397c3a1b1ae85be2cad2
spec_frozen_sha256: a974dfd0263d6875afba50b1d2a2cfaa3fe74ee35c7d76b84490a33da0d4b478
---

# PO-Briefing: kontext-selbst-leeren

- **Spec:** docs/specs/fast/kontext-selbst-leeren.md
- **Issue:** #1178
- **Erstellt:** 2026-12-19

## Was gebaut wird

Volle Sitzungen in der neuen Herdr-App sichern ihren Stand, leeren sich selbst und arbeiten weiter, ohne den Text des PO anzutasten.

## Definition of Done

Ein Leitstand mit und einer ohne Workflow setzen sich über der Schwelle selbst fort, und angefangener Text im Eingabefeld bleibt unverändert stehen.

## Wie geprüft wird

Automatische Tests mit nachgebautem Steuerprogramm decken alle zehn Kriterien ab; echtes Verhalten zeigen nur manuelle Läufe an Wegwerf-Sitzungen.

## Kritische Anmerkungen

- Fragen des Agenten ohne Fragezeichen oder Du-Zeile erkennt der Hook nicht; dokumentierte Einschränkung, Abbruch nur, wenn Claude Code „blocked" meldet.
- Ändert Claude Code die Farbe des Vorschlags im Eingabefeld, übernimmt statt Leeren eine frische Sitzung; dokumentiert, harmlos.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
