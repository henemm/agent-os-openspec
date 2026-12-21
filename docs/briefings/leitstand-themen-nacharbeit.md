---
spec_file: docs/specs/fast/leitstand-themen-nacharbeit.md
spec_sha256: 14f9d5d3ca10bfb8ff09ffa65e1ac14a6c0f3196c83859fa1c6744d338f9f9fb
spec_frozen_sha256: fd2a4a1a258b9011e52a1fcf59c9bca26d9815e96762e2478b90f7e6b011a3c8
---

# PO-Briefing: leitstand-themen-nacharbeit

- **Spec:** docs/specs/fast/leitstand-themen-nacharbeit.md
- **Issue:** #1401
- **Erstellt:** 2026-12-21

## Was gebaut wird

Die Themenablage führt automatischen Text nicht mehr als deine Aussage, sichert Bilder zuverlässig und bündelt Tickets.

## Sichtbare Änderung

- **Heute:** Automatische Meldungen können als „PO“ im Thema stehen. Manche Bilder fehlen, und ein Ticket kann zwei Ablagen haben.
- **Danach:** Eine automatische Befehlsausgabe erscheint nicht mehr unter „PO“. Ein Bild namens „Mein%20Bild“ (Leerzeichen anders geschrieben) wird mitkopiert. Ticket 812 hat eine Ablage, mit oder ohne deinen Eigentümernamen.
- **Was wegfällt oder schlechter wird:** Die falschen „PO“-Einträge entfallen. Alte versteckte Merkdateien werden nach Ablauf der Aufbewahrungsfrist gelöscht; Themen bleiben erhalten.

## Definition of Done

Automatischer Text steht nicht mehr unter „PO“, Bilder liegen als Kopie beim Thema, und ein Ticket ergibt genau eine Ablage.

## Wie geprüft wird

Automatische Tests mit erfundenen Daten sollen jede Anforderung belegen; im echten Leitstand-Betrieb wird nichts von Hand ausprobiert.

## Kritische Anmerkungen

- Nur das gekennzeichnete Leitstand-Fenster merkt sich künftig Eingaben; die Erkennung wird bloss nachgestellt geprüft.
- Alte Merkdateien verschwinden erst beim nächsten Ablegen einer Frage, nicht schon beim Sitzungsende.
- Beim Absender-Widerspruch wird die frühere Anforderung an das gebaute Verhalten angepasst, nicht das Programm.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
