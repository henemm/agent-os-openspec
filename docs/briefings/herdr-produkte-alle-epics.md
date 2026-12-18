---
spec_file: docs/specs/fast/herdr-produkt-epic-ansicht-1137.md
spec_sha256: 98e06c49b05b70979d089d83192b2ed9144d9601314232bd2018339b333958ac
spec_frozen_sha256: 28a79f7d7b4126bcf9579b010813100de270c09d5b535a693b3ea5ae05ea12d1
---

# PO-Briefing: herdr-produkte-alle-epics

- **Spec:** docs/specs/fast/herdr-produkt-epic-ansicht-1137.md
- **Issue:** #1137
- **Erstellt:** 2026-12-18

## Was gebaut wird

Die Herdr-Ansicht „Produkte“ zeigt alle Produkte mit offenen Epics, Fortschrittsbalken und rotem Hinweis auf Wartendes, direkt aus GitHub.

## Definition of Done

Im Herdr-Fenster erscheinen mit echten GitHub-Daten alle Produkte samt Epics, „N von M“, Balken und rotem Indikator; „Tickets“ bleibt unverändert.

## Wie geprüft wird

Automatische Tests prüfen Berechnung und Zeichnung mit erfundenen Daten; echte GitHub-Daten und Aussehen werden nur manuell per Bildschirmfoto gesehen.

## Kritische Anmerkungen

- Suche ist fest auf Konto „henemm“ begrenzt; Epics anderer Konten oder Organisationen erscheinen nicht.
- Zusatz: Abruf alle 60 Sekunden; bei GitHub-Ausfall bleibt der letzte Stand abgeblasst sichtbar.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
