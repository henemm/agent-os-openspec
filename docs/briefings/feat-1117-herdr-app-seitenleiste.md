---
spec_file: docs/specs/modules/herdr-app-ticketspalte.md
spec_sha256: 1205e85bd457cc664423b61cd19a056ab8d259175dc8d1866e71aec70a8ec45f
spec_frozen_sha256: 81c7475773073dec729ef736d90e932d8d2842bf6128e4e8a626185f36d8ea7b
---

# PO-Briefing: feat-1117-herdr-app-seitenleiste

- **Spec:** docs/specs/modules/herdr-app-ticketspalte.md
- **Issue:** #1117
- **Erstellt:** 2026-12-17

## Was gebaut wird

Die Herdr-App zeigt rechts eine Spalte mit einer Karte je Claude-Sitzung, Ticket, Schritt und Zug, Wartendes zuerst.

## Definition of Done

Das Bild der laufenden App zeigt echte Sitzungen mit richtigem Stand, ein Phasenwechsel erscheint ohne Neuladen, alle automatischen Tests sind grün.

## Wie geprüft wird

Automatische Tests belegen Gruppierung, Texte und umkehrbare Einrichtung; das Aussehen und der Live-Phasenwechsel werden nur per Bild von Hand abgenommen.

## Kritische Anmerkungen

- Zusatz zur Vorschau: Karten tragen „Rückfrage“ beziehungsweise „Freigabe“, Helfer-Sitzungen bekommen keine eigene Karte; Sortierung nach Wartezeit.
- Der Test auf grüne App-Prüfung wird ohne installierte Herdr-App übersprungen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
