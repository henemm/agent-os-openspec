---
spec_file: docs/specs/modules/herdr-app-braucht-dich.md
spec_sha256: f274fc6a17f0d7c26e169a5f813ea7facfce3136dfc4585f56111afebedc65a3
spec_frozen_sha256: 141280bf4dfba5ce1d0dcad7267169ee0cd655a7810d17cd5c7d524e255d8610
---

# PO-Briefing: feat-1172-braucht-dich

- **Spec:** docs/specs/modules/herdr-app-braucht-dich.md
- **Issue:** #1172
- **Erstellt:** 2026-12-17

## Was gebaut wird

Die Herdr-App zeigt rechts oben eine Liste „Braucht dich“ aller wartenden Sitzungen aller Rechner, direkt beantwortbar.

## Definition of Done

Eine wartende Sitzung je Rechner erscheint, die Antwort kommt an, der Eintrag verschwindet, und zwei gleiche Fragen ergeben einen Eintrag.

## Wie geprüft wird

Automatische Tests decken jede Anforderung ab; ob Antworten ohne Absender-Vermerk ankommen, wird nur von Hand an einer echten Sitzung belegt.

## Kritische Anmerkungen

- Scheitert der Handbeleg zum Absender-Vermerk, wird nicht ausgeliefert und der PO bekommt den Befund.
- Asks fehlt im neuen Layout (bleibt installiert); Ticket-Karten behalten ihre halbe Höhe, anders als im Entwurf.
- Altes herdr entfällt wie vom PO vorgegeben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
