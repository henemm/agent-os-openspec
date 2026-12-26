---
spec_file: docs/specs/features/po-findet-sitzung-1652.md
spec_sha256: a658e11281a16eb429c32f66ef1b2d16b25c8531a432ef59b5cd32c485dad745
spec_frozen_sha256: e789a47f1de85005640adb49db0a6d128ae386dbb92f70e6bc469e704b24fcb4
---

# PO-Briefing: po-findet-sitzung-1652

- **Spec:** docs/specs/features/po-findet-sitzung-1652.md
- **Issue:** #1652
- **Erstellt:** 2026-12-26

## Was gebaut wird

Du kommst per Verweis, Befehlssuche oder Cockpit-Karte mit einem Klick in die Sitzung, die dich braucht.

## Sichtbare Änderung

- **Heute:** Claude bittet dich „in der Sitzung zu #412“ um etwas. Nichts ist anklickbar, du suchst selbst.
- **Danach:** Claude nennt `http://sitzung/beispiel/412`; ein Cmd-Klick öffnet die Sitzung. Die Befehlssuche findet „Sitzung #412 · Titel · Rechner · wartet auf dich“. Cockpit-Karten erhalten „Sitzung öffnen ›“. Nachfolge-Sitzungen heißen „#412 …“, außer du hattest selbst einen Namen vergeben.
- **Was wegfällt oder schlechter wird:** Nichts

## Definition of Done

Auf deinem MacBook Pro bringt dich ein Klick in die genannte Sitzung, egal ob sie dort oder auf dem iMac läuft.

## Wie geprüft wird

Automatische Tests prüfen Auswahl, Suche und Übergaben mit Attrappen; die echte App belegen erst Bildschirmfotos nach Auslieferung.

## Kritische Anmerkungen

- Bereits laufende Sitzungen ohne hinterlegte Ticketnummer und ohne „#N“ im Namen werden nicht gefunden.
- Dass jede Bitte den Verweis trägt, ist nur Anweisung an Claude; nichts prüft es.
- Die Suchliste veraltet, solange du das Leitstand-Layout nicht anzeigst; der Verweis sucht immer neu.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
