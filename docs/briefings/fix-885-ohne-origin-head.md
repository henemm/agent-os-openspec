---
spec_file: docs/specs/fix-885-ohne-origin-head.md
spec_sha256: 81ccc1657c516bbd14153914ed0cf6735d55699ac131ddabd73e093efefa8811
spec_frozen_sha256: 50bb3127e58752c5b7573d78f9891469adf7fd222e15c80450e1ec3fe0336c60
---

# PO-Briefing: fix-885-ohne-origin-head

- **Spec:** docs/specs/fix-885-ohne-origin-head.md
- **Issue:** #885
- **Erstellt:** 2026-12-17

## Was gebaut wird

Arbeitskopien bekommen die gemergten Projekteinstellungen auch dann, wenn dem Hauptordner der Hauptzweig-Verweis fehlt.

## Definition of Done

Trotz veraltetem Hauptordner ohne Verweis findet die Arbeitskopie den gemergten Testbefehl; die Meldung über den fehlenden Testbefehl verschwindet.

## Wie geprüft wird

Automatische Tests mit erfundenen Wegwerf-Projekten prüfen die Verweis-Fälle; sie belegen keine Wirkung in deinen echten Projekten.

## Kritische Anmerkungen

- Ohne Verweis kann ein alter Zweig "main" gelten, wenn das Projekt tatsächlich einen anderen Hauptzweig nutzt.
- Eine bereits gemergte Erlaubnis zum selbstständigen Ausliefern wird in betroffenen Projekten erstmals wirksam.
- Bei eigenen Änderungen im Hauptordner oder ohne erkennbaren Hauptzweig gelten weiterhin dessen Einstellungen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
