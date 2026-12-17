---
spec_file: docs/specs/modules/herdr-app-braucht-dich.md
spec_sha256: 3e6f66a1679e06bb4150e44980698dc1caeb8b37a2767dda7303126f3c15ed69
spec_frozen_sha256: 41409e1cc72f7c9be65841bd94a575277d6963b84d84e8929c78a4743efdf054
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
- Wartemeldung aus #1176 ist Hauptquelle; Rechner ohne sie nutzen weiter die Fußzeile vom Bildschirm.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
