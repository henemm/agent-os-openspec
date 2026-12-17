---
spec_file: docs/specs/modules/dirigent_fenster_ohne_workflow.md
spec_sha256: 4b604fd87ca1e4b7ad9fa4b21448d26e7c64355d73bcec4d92bbf9c39f0df27a
spec_frozen_sha256: 911b5ec3242cb92040cef792dfe688fb28db39957d5984010097e9a77a9995bf
---

# PO-Briefing: fix-1071-fenster-ohne-workflow

- **Spec:** docs/specs/modules/dirigent_fenster_ohne_workflow.md
- **Issue:** #1071
- **Erstellt:** 2026-12-17

## Was gebaut wird

Fenster erledigter Aufgaben schließen sich von selbst, auch wenn die Sitzung darin nie einen Arbeitsablauf angelegt hat.

## Definition of Done

Ein Testfenster zu geschlossener Aufgabe verschwindet nach zehn Minuten Ruhe von selbst; arbeitende, wartende oder unklare Fenster bleiben offen.

## Wie geprüft wird

Automatische Tests mit Attrappen belegen Schließen und Offenbleiben; ob echte Fenster richtig gelesen werden, zeigt erst die Probe am Testfenster.

## Kritische Anmerkungen

- Rückfragen ohne Schluss-Fragezeichen oder Frage-Markierung bleiben unerkannt; das Fenster kann trotz offener Frage verschwinden.
- Nicht abgeschickter, unveränderter Text schützt nur zehn Minuten; handgeöffnete Fenster zählen nur bei Projekten mit früherem Auftrag.
- Nicht behoben: Fenster mit Arbeitsablauf schließen bei erledigter Aufgabe weiterhin sofort, selbst während der Arbeit.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
