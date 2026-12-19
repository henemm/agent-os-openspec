# PO-Briefing: feat-1290-backlog-auswahl

- **Spec:** docs/specs/fast/feat-1290-backlog-auswahl.md
- **Issue:** #1290
- **Erstellt:** 2026-12-19

## Was gebaut wird

Im Backlog folgt die Auswertung der gewählten Projekt- oder Epic-Auswahl, und jede Epic-Zeile zeigt ihren Fortschritt als Balken.

## Definition of Done

Im echten Fenster zeigt jede Epic-Zeile einen Balken mit Text, die Auswertung folgt der Auswahl, und die Zahlen stimmen mit GitHub überein.

## Wie geprüft wird

Automatische Tests belegen Auswahl, Fortschrittszahlen und Balkenrechnung; das Aussehen und die Texte im Fenster prüft nur die manuelle Abnahme.

## Kritische Anmerkungen

- „In Arbeit“ zählt nur bei laufender Sitzung oder offener Frage; andere Tickets bleiben grau.
- Ein Klick auf eine Projektzeile filtert die Liste nicht mehr; das Verhalten ändert sich gegenüber heute.
- Die Bildschirmdarstellung hat keinen automatischen Test; Bau wartet auf Freigabe der Cockpit-Dateien.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
