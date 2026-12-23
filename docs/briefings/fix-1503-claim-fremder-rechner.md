---
spec_file: docs/specs/fast/fix-1503-claim-fremder-rechner.md
spec_sha256: 5e567a359f2f29e565137947efc2532d6d9126eddc470dbd3be80d8f8e9a27e4
spec_frozen_sha256: c6e07a1919206a3d1bdfb9ef94b2523d2c3b485a4a08d1575734ae5c030312df
---

# PO-Briefing: fix-1503-claim-fremder-rechner

- **Spec:** docs/specs/fast/fix-1503-claim-fremder-rechner.md
- **Issue:** #1503
- **Erstellt:** 2026-12-23

## Was gebaut wird

Übergabe und Übernahme lassen Tickets in Ruhe, die eine Sitzung auf irgendeinem Rechner bearbeitet, auch bei unerreichbarem Rechner.

## Sichtbare Änderung

- **Heute:** Die Übergabe wählt auch Tickets, die ein anderer Rechner gerade bearbeitet. Die Übernahme hält diesen Inhaber für tot.
- **Danach:** Läuft Sitzung t162 auf dem MacBook, bricht die Übernahme mit Klartext-Meldung ab. Die Übergabe nimmt das nächste Ticket und nennt das übersprungene als BELEGT.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Eine Übernahme gegen eine laufende oder wegen unerreichbarem Rechner unklare Sitzung wird abgelehnt, die Übergabe wählt stattdessen das nächste Ticket.

## Wie geprüft wird

Automatische Tests mit simulierten Rechnern prüfen Ablehnung, Überspringen und die 12-Stunden-Regel; ein echter Lauf belegt den Rechner-Blick.

## Kritische Anmerkungen

- Nicht prüfbare Einträge (Cloud, Terminal) werden erst nach 12 Stunden ohne Aktualisierung übernommen; technisch vom Leitstand entschieden, jüngere abgelehnt mit Altersangabe.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
