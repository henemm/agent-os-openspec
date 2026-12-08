---
spec_file: docs/specs/fast/validate-doppelarbeit.md
spec_sha256: 9cedde3353a238dcae7f602bca4c27e3a3e685fb6cb9cc64c60cd45c3141032d
spec_frozen_sha256: eaf410dc302e22708134c33d63d83c3364f9ef946051c0090f1014520fe679de
---

# PO-Briefing: validate-doppelarbeit

- **Spec:** docs/specs/fast/validate-doppelarbeit.md
- **Issue:** #795
- **Erstellt:** 2026-12-08

## Was gebaut wird

Die Schlussprüfung nutzt Testlauf und Kriterienabgleich der Gegenprüfung, statt beides mit einem eigenen Prüfer zu wiederholen.

## Definition of Done

Die Schlussprüfung startet keinen Zusatzprüfer, testet nur bei veraltetem Testlauf neu, nennt fremde Dateien, und am Ticket steht die Messung alt gegen neu.

## Wie geprüft wird

Tests belegen die Testlauf-Auskunft in allen Fällen und die geänderte Anleitung; die tatsächliche Einsparung belegt nur die Messung am Ticket.

## Kritische Anmerkungen

- Mir lag nur der Ticket-Titel vor; Deckung gegen den vollen Ticket-Text ist nicht geprüft.
- Die zweite Nachmessung nach drei weiteren Lieferungen folgt erst später und hängt an einer Gedächtnisnotiz.
- Die Umfangsprüfung meldet Überschreitungen nur im Bericht, sie sperrt nicht.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
