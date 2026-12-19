---
spec_file: docs/specs/fast/cockpit-antwort-auswahl.md
spec_sha256: 312ebd2dccb5f14ee33b31d5dab04119d56faef13e03025eaa66ce1547e5c89e
spec_frozen_sha256: 9d0a6d398a8720bf797abf6f6d4f846daa5db2a70ae9ed03b78edeb29d2586bd
---

# PO-Briefing: cockpit-antwort-auswahl

- **Spec:** docs/specs/fast/cockpit-antwort-auswahl.md
- **Issue:** #1269, #1268 (dazu offene Punkte aus #1264)
- **Erstellt:** 2026-12-19

## Was gebaut wird

Das Cockpit zeigt die Antwort des Leitstands dauerhaft, und eine Auswahl ohne Treffer lässt die Projektliste nicht mehr leer aussehen.

## Definition of Done

Antwort bleibt nach Weiterarbeit und Neuladen sichtbar, leere Auswahl zeigt wieder alle Projekte, „The Wild“ erscheint einmal im Eingabefeld.

## Wie geprüft wird

Automatische Tests prüfen alle Punkte mit erfundenen Daten; wie die Auswahlzeile mit „Alle anzeigen“ aussieht, prüft nur ein Bildschirmfoto.

## Kritische Anmerkungen

- „Erkennbar“ bei der Auswahlzeile ist Geschmackssache; die Abnahme erfolgt manuell per Bildschirmfoto, nicht per Test.
- AC-6 bis AC-8 sind teils Regressionstests für bereits Funktionierendes; ob #1264 damit vollständig ist, zeigt erst der Abgleich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
