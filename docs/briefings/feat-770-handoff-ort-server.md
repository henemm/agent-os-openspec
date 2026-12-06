---
spec_file: docs/specs/fast/feat-770-handoff-ort-server.md
spec_sha256: 5fe9381274e9e363ab48dff4bf4b2234cca2c335b612e90a5bad023d60a69f09
spec_frozen_sha256: 28f68065d8089a065cf2bd68d93004ff6658b88e1eca37464e0ba6f4123a3d16
---

# PO-Briefing: feat-770-handoff-ort-server

- **Spec:** docs/specs/fast/feat-770-handoff-ort-server.md
- **Issue:** #770
- **Erstellt:** 2026-12-06

## Was gebaut wird

Folgesitzungen werden künftig auf dem iMac gestartet, wenn er frei ist, sonst weiterhin auf dem Server.

## Definition of Done

Die Einstellung zur Ortswahl ist in der Konfiguration dieses Projekts eingetragen und wird auf dem Server korrekt gelesen.

## Wie geprüft wird

Zwei Tests prüfen die Einstellung und das Verhalten ohne Starter-Pfad; echter Fernstart und Rückfall werden hier nicht nachgewiesen.

## Kritische Anmerkungen

- Beweis am echten System (Rückfall, Fernstart, Speicher-Messwert) ist bewusst nach Ticket #772 verschoben; dieses Ticket weist die Wirkung nicht nach.
- Ursprungsanfrage Issue #770 war für diesen Abgleich nicht lesbar; geprüft wurde nur gegen die Spec.
- Gregor-Projekt bleibt auf eigener Plugin-Version und bekommt die Ortswahl vorerst nicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
