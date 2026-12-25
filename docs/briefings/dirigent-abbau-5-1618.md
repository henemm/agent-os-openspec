---
spec_file: docs/specs/fast/dirigent-abbau-5-1618.md
spec_sha256: 842a0afcdc525059378f87c4d56f108e56281e8f6985b4cc196debbdbf1d9e26
spec_frozen_sha256: eb14050a6abdf8fee74ff7b4defc824a6ed8a7b58d0004b9fa270815a4d45a8f
---

# PO-Briefing: dirigent-abbau-5-1618

- **Spec:** docs/specs/fast/dirigent-abbau-5-1618.md
- **Issue:** #1618
- **Erstellt:** 2026-12-25

## Was gebaut wird

Ticket-Spalte, Projekte-Leiste und Cockpit zeigen keine veralteten Daten des abgeschalteten Dirigenten mehr.

## Sichtbare Änderung

- **Heute:** Unter den Karten steht ein Abschnitt „LAGEBILD · Stand 15:20“ vom 18.12., oder „Kein Lagebild vorhanden“. Bei einem Epic werden übrige Karten eingeklappt. Die Projekte-Leiste gruppiert nach Epic.
- **Danach:** Die Spalte zeigt nur Gruppen und Karten, alle sichtbar. Die Projekte-Leiste listet je Projekt den Leitstand zuerst, dann Wartendes, dann Laufendes.
- **Was wegfällt oder schlechter wird:** Der Lagebild-Abschnitt, das Einklappen („N weitere Sitzungen“), die Epic-Gruppierung „Epic #N · x/y“ und „Ohne Epic“ sowie die Auswertung des Dirigent-Labels im Cockpit.

## Definition of Done

Die drei Ansichten zeigen kein Lagebild und keine Epic-Gruppierung mehr, laufen im echten Fenster fehlerfrei, und die Version ist veröffentlicht.

## Wie geprüft wird

Automatische Tests prüfen Entfernung, Reihenfolge und Zählung; das Bild im laufenden Fenster belegt die Darstellung, nicht jedoch jede Ansicht einzeln.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
