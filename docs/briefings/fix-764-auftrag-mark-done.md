---
spec_file: docs/specs/fast/fix-764-auftrag-mark-done.md
spec_sha256: d6e8e30c14f574ef0921fd1ba78d1249a21087c366fc922c284c2e387520a14b
spec_frozen_sha256: 2ee1255d0f18ac4cf2c817ffe2c896e292c55bef785e5e6f9ac7352afe39435d
---

# PO-Briefing: fix-764-auftrag-mark-done

- **Spec:** docs/specs/fast/fix-764-auftrag-mark-done.md
- **Issue:** #764
- **Erstellt:** 2026-12-07

## Was gebaut wird

Ein abgeschalteter Auftrag hakt keine Nummern mehr ab, und gescheitertes Abhaken wird nicht mehr als Erfolg gemeldet.

## Definition of Done

Zwei neue automatische Prüfungen schlagen vorher fehl und danach nicht, alle bisherigen Prüfungen bleiben bestanden.

## Wie geprüft wird

Tests belegen Abschalter, Schreibfehler und bereits abgehakte Nummern; gleichzeitiges Schreiben zweier Sitzungen wird bewusst nicht geprüft.

## Kritische Anmerkungen

- Keine Sperre gegen gleichzeitiges Schreiben, wie im Ticket erlaubt; schlimmstenfalls bleibt eine Nummer offen.
- Ob abgehakte Nummern weiter als Erfolg gelten, prüft eventuell nur ein bestehender statt eines neuen Tests.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
