---
spec_file: docs/specs/fast/cockpit-auslastung-1262.md
spec_sha256: 97104e227a39cdae13b7b5f61f78ffd50abba609aef7cb08b8f65bcca6bc1ace
spec_frozen_sha256: 27f9d3a68096318a9ab46d620daf7aa159014c6b97a38e0ce5dc7db1f83b5ff0
---

# PO-Briefing: cockpit-auslastung

- **Spec:** docs/specs/fast/cockpit-auslastung-1262.md
- **Issue:** #1262
- **Erstellt:** 2026-12-20

## Was gebaut wird

Das Cockpit zeigt in einer Tabelle je Rechner (iMac, MacBook Pro, Server) Auslastung, freie Plätze und Zustand.

## Definition of Done

Die Tabelle erscheint mit den beschlossenen Texten im Cockpit, und gesperrte Rechner stimmen mit der Ortswahl beim Sitzungsstart überein.

## Wie geprüft wird

Automatische Tests prüfen Berechnung, Sperre und Ausfall-Verhalten; das Aussehen im echten Cockpit, hell und dunkel, prüft nur die manuelle Abnahme.

## Kritische Anmerkungen

- Optik (hell/dunkel) und Texte im echten Fenster sind nicht automatisch getestet; Abnahme liegt beim Leitstand.
- Das Ticket selbst lag nur als Kommentar-Verweis vor; Wortlaut des PO-Beschlusses wurde nicht gegengelesen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
