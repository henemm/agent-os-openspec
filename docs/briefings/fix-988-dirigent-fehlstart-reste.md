---
spec_file: docs/specs/fast/fix-988-dirigent-fehlstart-reste.md
spec_sha256: 7f5c4b67085ac2ccea95419995717b1c06666ba7bb2a2228b6d5f556ee2b0037
spec_frozen_sha256: 17f0f9b0604be7d9f5b8da4c4326e6d1fe2926c50d594a444491b4ea1a10d96e
---

# PO-Briefing: fix-988-dirigent-fehlstart-reste

- **Spec:** docs/specs/fast/fix-988-dirigent-fehlstart-reste.md
- **Issue:** #988
- **Erstellt:** 2026-12-16

## Was gebaut wird

Nach gescheitertem Start gibt es keine zusätzliche Stillstandsmeldung, und gesperrte Aufgaben gelten nicht als anstehend.

## Definition of Done

Gesperrte Aufgaben erzeugen keine zweite Störung, fehlen unter den nächsten Aufgaben, und die Anleitung erklärt das erzwungene Plugin-Einschalten.

## Wie geprüft wird

Automatische Tests prüfen Meldungen, Übersicht und Anleitung; bei der Anleitung nur, dass der betroffene Schalter genannt wird.

## Kritische Anmerkungen

- Während einer Sperre wird auch Stillstand anderer Aufgaben desselben Auftrags nicht gemeldet.
- Nach Aufheben der Sperre kommt eine Stillstandsmeldung frühestens nach weiteren 15 Minuten.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
