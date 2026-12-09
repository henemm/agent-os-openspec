---
spec_file: docs/specs/fix-737-state-write-lock.md
spec_sha256: c8d713ca94ad15cd1958f2071e85b813fcb94ce90b98568617e9b3b1a6e94f00
spec_frozen_sha256: 883e67c4a4640b51f9fede035c7806906fd2650fb113e08c0c8d3c4ddcf2fae8
---

# PO-Briefing: flaky-claim-race-737

- **Spec:** docs/specs/fix-737-state-write-lock.md
- **Issue:** #737
- **Erstellt:** 2026-12-09

## Was gebaut wird

Ein Phasenwechsel geht nicht mehr verloren, wenn im Hintergrund gleichzeitig die Issue-Registrierung den Workflow-Zustand speichert.

## Definition of Done

Der nachgestellte Gleichzeitig-Fall behält die neue Phase, der wackelige Test bleibt grün, alle Tests laufen durch, Version 4.48.25 ist veröffentlicht.

## Wie geprüft wird

Tests stellen das Rennen gezielt nach und belegen Sperre, Zeitgrenze und Registrierungs-Erhalt; dass CI nie wieder wackelt, beweisen sie nicht.

## Kritische Anmerkungen

- Fünf weitere Schreibstellen bleiben ungesperrt, verschoben ins Folge-Issue #859; dort ist Datenverlust weiter möglich.
- Zwei neue Tests messen Wartezeiten (1 s, 2,5 s) und könnten auf ausgelasteter CI selbst wackeln.
- Wartet ein Schreiber über zwei Sekunden, wird ungesperrt geschrieben; das alte Rennen ist dann wieder möglich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
