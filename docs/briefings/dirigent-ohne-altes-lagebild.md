---
spec_file: docs/specs/fast/dirigent-ohne-altes-lagebild.md
spec_sha256: 35ef9e19333bba9efd01fa54ec8d67ec101711dc983cba09647d7b660bd60f86
spec_frozen_sha256: 666f9e59e5650ef04e26f004e4e542d0f5ae9711055f41b63cb662cdd07f261f
---

# PO-Briefing: dirigent-ohne-altes-lagebild

- **Spec:** docs/specs/fast/dirigent-ohne-altes-lagebild.md
- **Issue:** #1154
- **Erstellt:** 2026-12-18

## Was gebaut wird

Der neue Dirigent startet ein Epic auch dann, wenn das Lagebild des abgeschalteten alten Dirigenten fehlt oder veraltet ist.

## Definition of Done

Der neue Dirigent führt auf dem iMac ein echtes Epic und startet dessen erste Aufgabe, belegt im Issue.

## Wie geprüft wird

Automatische Tests belegen das neue Verhalten bei fehlendem, veraltetem und frischem Lagebild; der Echtbetrieb auf dem iMac wird nur manuell belegt.

## Kritische Anmerkungen

- Ort weicht vom Ticket ab (iMac statt MacBook Pro), per PO-Entscheidung vom 18.12.2026 gedeckt; Erprobung wird direkt Echtbetrieb.
- Echtbetrieb-Kriterium hat keinen automatischen Test, nur Beleg im Issue.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
