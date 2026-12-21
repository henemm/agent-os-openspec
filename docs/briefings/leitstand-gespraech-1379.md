---
spec_file: docs/specs/fast/leitstand-gespraech-1379.md
spec_sha256: b2414925010375f007be76ad1a396dfe1f74bda94f06e880c37b246358597fb0
spec_frozen_sha256: 4ab5da1cf11330689b265b337e0c311e37a6d00bffb50161cb971520a70d8ad5
---

# PO-Briefing: leitstand-gespraech-1379

- **Spec:** docs/specs/fast/leitstand-gespraech-1379.md
- **Issue:** #1379
- **Erstellt:** 2026-12-21

## Was gebaut wird

Der Leitstand merkt sich jedes offene Thema samt Verlauf und Bildern dauerhaft, auch nach Sitzungswechsel, bis entschieden ist.

## Definition of Done

Alle Tests grün, ein echter Durchlauf mit Wegwerf-Sitzungen (Frage, Rückfrage, geänderter Vorschlag, Entscheidung als Satz am Ticket) ist in #1379 belegt.

## Wie geprüft wird

Automatische Tests mit erfundenen Daten prüfen Ablage, Rückfrage, Entscheidung und Selbst-Schließen; die Cockpit-Anzeige wird hier nicht geprüft.

## Kritische Anmerkungen

- Nichts davon ist im Cockpit sichtbar; Anzeige, Eingabetaste-Test und bedienung.md liegen im abgetrennten Ticket #1394.
- Bilder auf einem anderen Rechner als dem des Leitstands bleiben offen (ebenfalls #1394).

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
