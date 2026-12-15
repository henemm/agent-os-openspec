---
spec_file: docs/specs/fast/hilfe-ohne-wirkung-928.md
spec_sha256: 3369eecd98816907da3cf7e23a07c67a94e6aca7a2928f494ffa3a1ac40d102e
spec_frozen_sha256: 4e69d361798a44b6208117201e7cd97a3ad8f7dfd8f8a922a81a9667e0aa50b9
---

# PO-Briefing: 928-hilfe-ohne-wirkung

- **Spec:** docs/specs/fast/hilfe-ohne-wirkung-928.md
- **Issue:** #928
- **Erstellt:** 2026-12-15

## Was gebaut wird

Wer bei einem Workflow-Befehl die Hilfe aufruft, sieht nur Hilfetext, und der Befehl läuft nicht mehr.

## Definition of Done

Hilfe hinter jedem Befehl gibt nur Text aus, ändert nichts am Workflow-Zustand, und ungültige Namen oder Begründungen mit führendem Bindestrich werden abgelehnt.

## Wie geprüft wird

Automatische Tests prüfen für jeden Befehl, dass der Zustand nach der Hilfe unverändert bleibt; Inhalt und Qualität des Hilfetexts prüfen sie nicht.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
