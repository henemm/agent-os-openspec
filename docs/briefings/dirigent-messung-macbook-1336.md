---
spec_file: docs/specs/fast/dirigent-messung-macbook-1336.md
spec_sha256: 2de3ba644c8c0381057ac55d16caf77dbda54c62efff84ef4ce7c3bd6028b308
spec_frozen_sha256: 1dd4f33cbd7665b105fd3108c52716e63b44fde230cc7b46ec8570dce5fc780d
---

# PO-Briefing: dirigent-messung-macbook-1336

- **Spec:** docs/specs/fast/dirigent-messung-macbook-1336.md
- **Issue:** #1336
- **Erstellt:** 2026-12-20

## Was gebaut wird

Die Tabelle „Auslastung der Rechner“ zeigt auf dem MacBook Pro alle drei Rechner wieder als erreichbar.

## Sichtbare Änderung

- **Heute:** Alle Rechner erscheinen als nicht erreichbar.
- **Danach:** MacBook Pro, iMac und Server zeigen ihre Last, zum Beispiel 3,59.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Das Cockpit auf dem MacBook Pro zeigt drei erreichbare Rechner mit Lastwerten, und alle neuen und betroffenen Tests sind grün.

## Wie geprüft wird

Automatische Tests belegen Komma-Lesen, Rechnererkennung und Messweg; die Anzeige im echten Cockpit wird nur manuell abgenommen.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
