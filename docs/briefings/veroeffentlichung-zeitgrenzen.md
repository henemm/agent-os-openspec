---
spec_file: docs/specs/fast/veroeffentlichung-zeitgrenzen-1357.md
spec_sha256: 6087eaed559d58539593fe8574522ffb27ccac055f860578a3d8f719c4d4da26
spec_frozen_sha256: 462c02d7a843bd6e545361950ae05e0a6ac4eb6c188eff5ae9c65a749eb2bc84
---

# PO-Briefing: veroeffentlichung-zeitgrenzen

- **Spec:** docs/specs/fast/veroeffentlichung-zeitgrenzen-1357.md
- **Issue:** #1357
- **Erstellt:** 2026-12-20

## Was gebaut wird

Veröffentlichung und Testlauf bekommen harte Zeitgrenzen, damit nichts mehr stundenlang hängt.

## Definition of Done

Ein künstlich hängender Prüfaufruf beendet die Veröffentlichung nach der vorgegebenen Frist mit klarer Meldung, und ein hängender Test lässt den Testlauf nach höchstens 25 Minuten rot enden.

## Wie geprüft wird

Automatische Tests simulieren einen hängenden Aufruf, prüfen die Meldung und lesen die Testlauf-Konfiguration; ein echter Hänger im Testlauf wird nicht nachgestellt.

## Kritische Anmerkungen

- Neue Grenze: ein einzelner Test wird nach 300 Sekunden abgebrochen; legitim sehr langsame Tests würden künftig rot.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
