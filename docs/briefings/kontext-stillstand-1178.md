---
spec_file: docs/specs/fast/kontext-stillstand-1178.md
spec_sha256: f19f10fd21fd3faf81c55df24b7ea1584444a8dc014fb098e24bf06ee4f26504
spec_frozen_sha256: 49338bcf8badd8ae1491aa26f55920e32c2ac36dc004b3753feb877fa1fc869a
---

# PO-Briefing: kontext-stillstand-1178

- **Spec:** docs/specs/fast/kontext-stillstand-1178.md
- **Issue:** #1178
- **Erstellt:** 2026-12-19

## Was gebaut wird

Wenn das Selbst-Leeren abbricht, arbeitet die Sitzung weiter, entweder mit einer einzigen Ersatzsitzung oder normal, nie im Stillstand.

## Definition of Done

Nach jedem Abbruch läuft die Arbeit sichtbar weiter, und der Echtlauf auf MacBook Pro und iMac belegt Leeren und Rückfall.

## Wie geprüft wird

Automatische Tests mit nachgebautem Bildschirm decken alle vier Kriterien ab; das Verhalten in echten Sitzungen zeigt erst der Echtlauf.

## Kritische Anmerkungen

- Der Fall "Wartemeldung startet den Zug zwischen Sichern und Leeren neu" steht in keinem Kriterium und hat keinen Test.
- Leitstand-Trennlinie (AC-4) wird nur über "bestehende Tests" belegt; ein eigener Test mit Leitstand-Bildschirm ist nicht ausgewiesen.
- Die Spec verspricht drei Leseversuche, nennt aber keine Wartezeit dazwischen; "kein Bildschirm" könnte sonst unverändert bleiben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
