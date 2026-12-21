---
spec_file: docs/specs/fast/cockpit-aufraeumen-1345.md
spec_sha256: 3b62a666c5f7af60d14beaca8ea5681f58971a1f949438792ef7bd7d2811d3b3
spec_frozen_sha256: 9c011599287d29b49704ea57e0b1cc4ee2ca31626901c0aaf2bd3edf2b2c8c9e
---

# PO-Briefing: cockpit-aufraeumen-1345

- **Spec:** docs/specs/fast/cockpit-aufraeumen-1345.md
- **Issue:** #1345
- **Erstellt:** 2026-12-21

## Was gebaut wird

Nach deiner beantworteten Entscheidung räumt das Cockpit deren Grundlage-Datei und gemerkten Eintrag ab.

## Definition of Done

Nach einer im Cockpit beantworteten Entscheidung liegt ihre Grundlage-Datei nicht mehr auf dem Rechner der Sitzung.

## Wie geprüft wird

Automatische Tests mit nachgebautem Rechnerzugriff prüfen Löschen und Behalten; echtes Löschen auf einem fremden Rechner nicht.

## Kritische Anmerkungen

- Bilder verschwinden nicht nach deiner Antwort, sondern wie bisher erst nach 14 Tagen beim Bildladen.
- Antworten am Cockpit vorbei räumt es nicht ab; dafür bleibt die bestehende 30-Tage-Räumung.
- Kein Test belegt, dass ein gescheitertes Löschen die Zustellung deiner Antwort unberührt lässt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
