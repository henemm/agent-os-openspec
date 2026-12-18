---
spec_file: docs/specs/fast/dirigent-herdr-melden.md
spec_sha256: a1ea2fb71594ed3f3e30af294e0be2695c08b455dd0aab175a211da002718781
spec_frozen_sha256: 0d91a952402f94ea4446c68c3099b7a90544cb7994e6e8f50a331dee0dce6589
---

# PO-Briefing: dirigent-herdr-melden

- **Spec:** docs/specs/fast/dirigent-herdr-melden.md
- **Issue:** #1151
- **Erstellt:** 2026-12-17

## Was gebaut wird

Braucht der neue Dirigent dich, erscheint er unter „Needs you“ und nennt den Grund.

## Definition of Done

Offene Fragen, Fehlstarts und Stillstände erscheinen unter „Needs you“; nach deiner Reaktion steht der Dirigent wieder auf „working“.

## Wie geprüft wird

Automatische Tests nutzen Nachbauten; der echte App-Lauf belegt nur eine Rückfrage, nicht ausdrücklich Fehlstart oder Stillstand.

## Kritische Anmerkungen

- Fragen einer Aufgaben-Sitzung beantwortest du dort; der Dirigent nennt das Terminal, reicht nichts weiter.
- Fremde Sitzungen an deinen Aufgaben: Offene Fragen werden gemeldet, ihr bloßes Ruhen nicht.
- Alarm kommt nach 15 Minuten Ruhe, bei dauerhaft arbeitenden Sitzungen erst nach 3 Stunden.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
