---
spec_file: docs/specs/fast/feat-1290-backlog-auswahl.md
spec_sha256: 81385a268bd908e78bccdbb532106b129dac9d5d396a1bc3ad0e3937ed263344
spec_frozen_sha256: 2d388ee85c5fcb1570cf42cc4a0cb65c443472a4d85d4d00652b2bae6ddef985
---

# PO-Briefing: feat-1290-backlog-auswahl

- **Spec:** docs/specs/fast/feat-1290-backlog-auswahl.md
- **Issue:** #1290
- **Erstellt:** 2026-12-19

## Was gebaut wird

Im Backlog folgt die Auswertung der Auswahl, und jede Epic-Zeile zeigt ihren Fortschritt als Balken.

## Definition of Done

Nur AC-8 ändert sich: Nachweis im echten Fenster auf dem iMac vor der Auslieferung, hell und dunkel, mit erfundenen Daten.

## Wie geprüft wird

Automatische Tests belegen die Logik; Zahlen für Projekt, Epic, Epic mit Unter-Epic und Ohne Epic werden mit GitHub abgeglichen.

## Kritische Anmerkungen

- Im Fenster nicht geprüft, nur durch Tests belegt: Klick, Esc, Zurück, Streifen „in Arbeit“, gesetzter Filter.
- Leeres Epic nur mit erfundenen Daten prüfbar, da im echten Bestand keins existiert.
- Ursprünglich war der Nachweis auf dem MacBook nach der Veröffentlichung vorgesehen. Auf die Frage nach dem iMac antwortetest du im Issue: „Was soll diese Frage? Ist das ein unterschied?“ Das ist keine ausdrückliche Wahl; deshalb fragen wir hier ausdrücklich.

## Freigabe-Frage

Genügt dir der Nachweis im iMac-Fenster vor der Auslieferung, ohne Prüfung von Klick, Esc, Zurück, Streifen und Filter im Fenster?

## Ampel

Ampel: rot
