---
spec_file: docs/specs/fast/auslastung-stumm-1642.md
spec_sha256: fe04aa39d49efd5b994abe0d12b76d2f918b4bf7bda134823d34cebe232d86c8
spec_frozen_sha256: 5a9ed5edbcf4de80f153c1b851eeaab0b2aa23b7949008b3d9cf46daf9382171
---

# PO-Briefing: auslastung-stumm-1642

- **Spec:** docs/specs/fast/auslastung-stumm-1642.md
- **Issue:** #1642
- **Erstellt:** 2026-12-25

## Was gebaut wird

Der Leitstand wird nicht mehr alle 30 Minuten geweckt, solange sich die Menge startbarer Tickets nicht geändert hat.

## Sichtbare Änderung

- **Heute:** Die Auslastungsprüfung weckt den Leitstand alle 30 Minuten, auch wenn nichts startbar ist; nach Plugin-Neuladen sofort wieder.
- **Danach:** Bleibt die Menge startbarer Tickets gleich, bleibt die Prüfung stumm. Ein neues Ticket weckt weiter. Nach Neuladen läuft die alte Frist weiter.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Bei unveränderter Menge startbarer Tickets kommt keine Auslastungsmeldung, bei neuem Ticket schon, und ein Plugin-Neuladen löst keine sofortige Prüfung aus.

## Wie geprüft wird

Automatische Tests mit simuliertem Ticketstand belegen stumm, Weckruf bei neuem Ticket und Neuladen; geschlossene Tickets und endende Sitzungen sind nicht einzeln getestet.

## Kritische Anmerkungen

- Geschlossenes Ticket und endende Sitzung (laut Anfrage weiter melden) haben keinen eigenen Test; abgedeckt nur über den allgemeinen Mengenvergleich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
