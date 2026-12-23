---
spec_file: docs/specs/fast/cockpit-neuladen-1490.md
spec_sha256: e18b88a14e1edc9c9c8c140b4ef280b7c7a0180ec6a017f53a99bba97a806f99
spec_frozen_sha256: 7956bf5fc648d78e277fbb16e057d188d71d57e406ab82141ddf7ce7b03e29fa
---

# PO-Briefing: fix-1490-cockpit-neuladen

- **Spec:** docs/specs/fast/cockpit-neuladen-1490.md
- **Issue:** #1490
- **Erstellt:** 2026-12-23

## Was gebaut wird

Das Cockpit lädt nach dem Einrichten neu und zeigt die Projektliste immer, mit verständlicher Kopfzeile und Fußzeile.

## Sichtbare Änderung

- **Heute:** Das Cockpit zeigt alte Einträge, keine Projektzeilen und eine widersprüchliche Kopfzeile. „Jetzt gerade“ nennt Arbeitskopie-Namen, die Fußzeile schneidet ab.
- **Danach:** Die Projektliste hat immer mindestens 180 Punkt Höhe. Die Kopfzeile lautet „1 Epic beauftragt, noch ohne Sitzung“. „Jetzt gerade“ zeigt den Ticket-Titel, die Fußzeile bricht um.
- **Was wegfällt oder schlechter wird:** Der Satz „an keinem wird gearbeitet“ entfällt. Leitstand-Sitzungen zählen nicht mehr unter „Läuft gerade“ und „Es arbeiten“. Themenblock und Auslastung werden bei Platzmangel kleiner und rollen.

## Definition of Done

Auf dem MacBook Pro zeigt der Screenshot des Cockpits nach dem Einrichten Projektzeilen ohne Leerfläche, in allen drei Testzuständen.

## Wie geprüft wird

Automatische Tests belegen Neuladen, Mindesthöhe, Kopfzeile, Titel und Umbruch; die Optik in der echten App belegt nur der Screenshot.

## Kritische Anmerkungen

- iMac entfällt: dort gibt es kein Leitstand-Layout; das Ticket verlangte beide Rechner, der Leitstand entscheidet getrennt.
- Wortlaut der Sätze unter „Für dich entschieden“ ist ausgeklammert (Issue #1502); dessen Kritik aus dem Befund bleibt hier offen.
- Ohne Ticket-Titel und mit nicht kopfartigem Namen bleibt ein abgeschnittener Sitzungsname möglich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
