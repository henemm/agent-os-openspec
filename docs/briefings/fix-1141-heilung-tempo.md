---
spec_file: docs/specs/fix-1141-heilung-tempo.md
spec_sha256: 106d4266536014aee78daca26661d7221ff72c102c97a77518b5d149287e0570
spec_frozen_sha256: 5072f6accfb290e1756eaee8b4a21938fa7364f2b3557ac5faf50b4af1d37468
---

# PO-Briefing: fix-1141-heilung-tempo

- **Spec:** docs/specs/fix-1141-heilung-tempo.md
- **Issue:** #1141
- **Erstellt:** 2026-12-18

## Was gebaut wird

Der Hauptordner heilt Reste eines abgebrochenen Nachziehens auch bei vielen Commits Rückstand schnell und sichert abweichende Zwischenspeicher-Dateien, statt zu blockieren.

## Definition of Done

Der Hauptordner auf dem Server zieht mit dem echten Rückstand nach, statt „ungespeicherte Änderungen“ zu melden, und alle Tests sind grün.

## Wie geprüft wird

Automatische Tests mit echtem Git belegen Tempo, Merge-Fälle, Sichern und Blockieren; der Serverbetrieb selbst wird nicht automatisch geprüft.

## Kritische Anmerkungen

- Die Zeitgrenze „unter 3 Sekunden“ im Test hängt von der Rechnergeschwindigkeit ab und kann schwanken.
- Die Frist wird zusätzlich von 3 auf 8 Sekunden erhöht; im Ticket nur als „ggf.“ vorgesehen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
