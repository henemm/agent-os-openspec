---
spec_file: docs/specs/fast/klarstellungen-freigabe-1500.md
spec_sha256: 7a39d918b3838f62a2d18c17a6ffc0f98faadcf7a140d002fba6cbd5480af364
spec_frozen_sha256: d6bcae2e8127fe4abd76af6934a9f6ec054f96760637dca80c8b8c91ea22b249
---

# PO-Briefing: klarstellungen-freigabe-1500

- **Spec:** docs/specs/fast/klarstellungen-freigabe-1500.md
- **Issue:** #1500
- **Erstellt:** 2026-12-24

## Was gebaut wird

Ergänzungen im Abschnitt „Klarstellungen“ einer freigegebenen Spec machen die Freigabe nicht mehr ungültig.

## Definition of Done

Nach einem Nachtrag unter „Klarstellungen“ läuft der Workflow ohne Meldung „PO-Briefing ist veraltet“ weiter, Änderungen in anderen Abschnitten blockieren weiterhin.

## Wie geprüft wird

Automatische Tests prüfen Nachtrag, neu angelegten Abschnitt und weiterhin gesperrte Abschnitte; Verhalten im echten Ablauf wird nicht separat geprüft.

## Kritische Anmerkungen

- Zusätzlich zum Verlangten wird auch die englische Überschrift „Clarifications“ erlaubt; harmlos, aber nicht im Ticket genannt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
