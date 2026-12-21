---
spec_file: docs/specs/fast/ticket-leiste-1367.md
spec_sha256: eb44930b79b9bb2aa888db2f10a8fc735f1be60def6005166d19aae0fd5ec360
spec_frozen_sha256: 604ddec34d4030475ae2873f2c69242d623e05695e6493381777ec10f86fcd9c
---

# PO-Briefing: issue-1367-ticket-leiste

- **Spec:** docs/specs/fast/ticket-leiste-1367.md
- **Issue:** #1367
- **Erstellt:** 2026-12-21

## Was gebaut wird

Die Spalte rechts zeigt das passende Ticket oder den Projektstand, sonst verschwindet sie.

## Sichtbare Änderung

- **Heute:** Oft steht dort nur „Diese Sitzung gehört zu keinem Ticket“, oder die Spalte sucht im falschen Projekt.
- **Danach:** Das richtige Ticket erscheint, etwa „#120 Gutscheine“ statt einer Fehlermeldung. Beim Leitstand zeigt „Stand des Projekts“ zuerst „Wartet auf dich“ (#116, 12 min), dann „Läuft“, darunter die Epics mit Balken. Ohne Ticket verschwindet die Spalte, die Sitzung wird breiter.
- **Was wegfällt oder schlechter wird:** Ohne Ticket entfallen der Hinweissatz und der Knopf „Ticket zeigen“. Bei nirgends vorhandener Nummer entfällt auch die Fehlermeldung.

## Definition of Done

Keine Sitzung zeigt mehr eine leere Spalte oder eine Fehlermeldung zu einem vorhandenen Ticket.

## Wie geprüft wird

Tests mit erfundenen Daten prüfen Erkennung und Anzeige; eine Zählung aller Sitzungen und ein echtes Fensterbild belegen den Alltag.

## Kritische Anmerkungen

- Nennen Name, Zweig und Workflow verschiedene Nummern, ist deren Rangfolge offen: falsches Ticket möglich.
- Vertippte Ticketnummern fallen nicht mehr auf, weil die Spalte ohne Meldung verschwindet.
- Fehlt das GitHub-Ziel, darf eine Einstellung oder ein bekanntes Projekt einspringen, abweichend von „immer GitHub-Ziel“.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
