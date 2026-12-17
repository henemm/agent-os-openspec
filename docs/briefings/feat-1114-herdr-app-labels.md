---
spec_file: docs/specs/fast/feat-1114-herdr-app-labels.md
spec_sha256: d8e6288ede41e9a587dea3f57d5027fba202b398bac1876a8e01d6979fe748e6
spec_frozen_sha256: 81a241b0bc1fa650f6c1e5eea1daf7e5aa1b3fe467d7aacec0a942e966ff035e
---

# PO-Briefing: feat-1114-herdr-app-labels

- **Spec:** docs/specs/fast/feat-1114-herdr-app-labels.md
- **Issue:** #1114
- **Erstellt:** 2026-12-17

## Was gebaut wird

Claude-Sitzungen in der neuen Herdr-App zeigen Ticket, Phase und wer am Zug ist als Labels, beim Abschluss entfernt.

## Definition of Done

Ein Phasenwechsel in einer echten App-Sitzung erscheint als Labels-Ereignis, nach Abschluss sind die Labels weg, und das alte herdr arbeitet unverändert.

## Wie geprüft wird

Automatische Tests mit Attrappe prüfen Labels, Aufräumen, Vorrang des alten herdr und Fehlertoleranz; der Nachweis in der echten App bleibt manuell.

## Kritische Anmerkungen

- Die Abnahme in der echten App (Phasenwechsel in hc events) ist nicht automatisiert, sondern manueller Beleg.
- Zusatz: Meldungen warten bis zu 1 Sekunde, damit die Reihenfolge stimmt; Befehle können dadurch minimal langsamer sein.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
