---
spec_file: docs/specs/fast/herdr-app-leiste-nach-projekt-1207.md
spec_sha256: fee9cdca20ecc8ff5cf9b691bd2de78d14c6698db17b04ccf34e043051036cb8
spec_frozen_sha256: 1bd920891ebecf78e517834885bfa8c23eb85f581a25f269010fc9ee4b86a6d7
---

# PO-Briefing: feat-1207-leiste-nach-projekt

- **Spec:** docs/specs/fast/herdr-app-leiste-nach-projekt-1207.md
- **Issue:** #1207
- **Erstellt:** 2026-12-18

## Was gebaut wird

Die Herdr-App-Seitenleiste zeigt Sitzungen aller Rechner gruppiert nach Projekt, bei mehreren Epics mit Fortschritt, Leitstand zuoberst.

## Definition of Done

Auf dem MacBook Pro zeigt die neue Leiste echte Sitzungen von mindestens zwei Rechnern richtig gruppiert, Bildschirmfotos hell und dunkel liegen im Issue.

## Wie geprüft wird

Automatische Tests mit erfundenen Daten prüfen Gruppierung und Einrichten; die echte Darstellung auf zwei Rechnern prüft nur die manuelle Abnahme.

## Kritische Anmerkungen

- Zusatz: Label-Vorrang für Projekte und „Ohne Projekt“-Gruppe stehen nicht im Ticket, sind aber unkritisch.
- Spec baut auf #1117/#1118 statt #1137; Daten kommen aus dem Lagebild, nicht aus #1137.
- Die Abnahme mit echten Sitzungen (AC-7) ist ohne automatischen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
