---
spec_file: docs/specs/feat-1310-ticket-verlauf.md
spec_sha256: 80148c6f6977c79a6ea841eec70468e5d4d6d51666b68b93ad351ac596ea14ec
spec_frozen_sha256: 25e0f09480286b4d187958a7fc3c64c9fd503b122470ec3e3d4596aa4f8997cc
---

# PO-Briefing: ticket-verlauf-1310

- **Spec:** docs/specs/feat-1310-ticket-verlauf.md
- **Issue:** #1310
- **Erstellt:** 2026-12-20

## Was gebaut wird

Die rechte Ticket-Leiste bekommt Zurück/Vorwärts wie ein Browser und folgt beim Zurückblättern nicht mehr der Sitzungswahl.

## Sichtbare Änderung

- **Heute:** Die Leiste zeigt immer das Ticket der gewählten Sitzung; ein zuvor gelesenes Ticket ist nach einem Klick weg.
- **Danach:** Links neben dem Titel stehen zwei Pfeilknöpfe. Nach „Zurück“ erscheint ein gelbes Band „Älteres Ticket (2 von 3)“ mit „Zur aktuellen Sitzung“. Pfeiltasten wirken bei Fokus in der Leiste.
- **Was wegfällt oder schlechter wird:** Nichts. Der Verlauf beginnt nach App-Neustart leer.

## Definition of Done

Man kann in der Leiste per Knopf und Pfeiltaste zurück- und vorblättern, und das gelbe Band erscheint nur bei älteren Tickets.

## Wie geprüft wird

Automatische Tests prüfen die Verlaufslogik; Tastenbedienung und Aussehen werden nur im Durchlauf mit Bildern belegt, nicht per Test.

## Kritische Anmerkungen

- Bau erst nach Auslieferung von #1317, da dieselbe Datei geändert wird.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
