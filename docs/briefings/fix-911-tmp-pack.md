---
spec_file: docs/specs/fast/fix-911-tmp-pack.md
spec_sha256: dd9a21b18d7bf6b4bce0acb32e9f8065893459ee9f7274c93de752cc3207affa
spec_frozen_sha256: 48ebe9bf2d0d6a3589e33b41b42ebfe098357749c61062e34679e99075d0552c
---

# PO-Briefing: fix-911-tmp-pack

- **Spec:** docs/specs/fast/fix-911-tmp-pack.md
- **Issue:** #911
- **Erstellt:** 2026-12-21

## Was gebaut wird

Ein beim Sitzungsstart abgebrochener Server-Abgleich räumt seine halb geladenen Dateien selbst wieder weg.

## Sichtbare Änderung

- **Heute:** Jeder abgebrochene Abgleich lässt halb geladene Dateien liegen; auf dem Server waren es in zwei Tagen 32,6 GB.
- **Danach:** Bricht der Abgleich nach 3 Sekunden ab, werden seine gerade geöffneten Ladedateien gelöscht. Fremde Dateien bleiben.
- **Was wegfällt oder schlechter wird:** Nach einem Abbruch kann der Sitzungsstart rund 1 Sekunde länger dauern.

## Definition of Done

Abgebrochene Abgleiche hinterlassen keine neuen Reste, die Korrektur ist veröffentlicht und das Ticket geschlossen.

## Wie geprüft wird

Automatische Tests in Wegwerf-Ordnern prüfen Aufräumen und Schonen fremder Dateien; auf dem echten Server wird nicht geprüft.

## Kritische Anmerkungen

- Lassen sich die geöffneten Dateien nicht ermitteln, wird nichts gelöscht und Reste sammeln sich weiter.
- Gelöscht wird nur, was beim Abbruch geöffnet ist; bereits geschlossene Zwischendateien könnten liegen bleiben.
- Schon vorhandene Reste bleiben, bis die normale Aufräumfrist von zwei Wochen sie entfernt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
