---
spec_file: docs/specs/fast/fix-967-haenger-nachweis.md
spec_sha256: 0070f4c8b765f0bcf7f555ea2d82ce71eb3cfc6f813fa1c2d46517cf487558f1
spec_frozen_sha256: 4fb8a0f36a009582ab4d1b9eb2b626779befa959810d89c140dc97fe052404fb
---

# PO-Briefing: fix-967-haenger-nachweis

- **Spec:** docs/specs/fast/fix-967-haenger-nachweis.md
- **Issue:** #967
- **Erstellt:** 2026-12-16

## Was gebaut wird

Hänger-Meldungen zeigen künftig Sitzungsstatus und erkannten Hintergrundlauf, und das Protokoll reicht länger zurück.

## Definition of Done

Hänger-Meldungen tragen beide Angaben, das Protokoll hält 5000 Zeilen, die neue Version ist veröffentlicht, das Issue bleibt offen.

## Wie geprüft wird

Tests prüfen neue Angaben, Protokollgrenze und unveränderte Meldelogik; ob nachts Fehlalarme ausbleiben, zeigt erst die Abnahme am 17.12.

## Kritische Anmerkungen

- Nacht-Abnahme duldet Meldungen zu arbeitenden Sitzungen ab 180 Minuten; das Ticket verlangte gar keine.
- Bei arbeitenden Sitzungen heisst „kein Hintergrundlauf“ nur: nicht geprüft.
- Meldungen vor der Auslieferung tragen die neuen Angaben nicht und werden anderweitig eingeordnet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
