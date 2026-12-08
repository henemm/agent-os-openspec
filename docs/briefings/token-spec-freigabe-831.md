---
spec_file: docs/specs/fast/token-spec-freigabe-831.md
spec_sha256: 22199c9ba8411606cd541f2a4a18b4a8f04bbfc721b308281da063f3b30b73b1
spec_frozen_sha256: 7de534a3b5c57b3ed6cd58c3b9c0f4cc541fabed58ab7dd6a04a345444369b0e
---

# PO-Briefing: token-spec-freigabe-831

- **Spec:** docs/specs/fast/token-spec-freigabe-831.md
- **Issue:** #831
- **Erstellt:** 2026-12-08

## Was gebaut wird

Hilfsagenten starten ohne deine langen persönlichen Arbeitsregeln und lesen nur die Projektregeln, damit jeder Start weniger Rechenaufwand kostet.

## Definition of Done

Ein echter Hilfsagenten-Lauf startet mit höchstens fünfzehn statt rund dreissig Tausend Tokens, und die neue Version ist veröffentlicht.

## Wie geprüft wird

Tests bestätigen Einstellung und Pflichthinweise der vier Agenten; ob Agenten ohne die Regeln gleich gut arbeiten, prüft keiner.

## Kritische Anmerkungen

- Von deinen persönlichen Regeln gelten für Hilfsagenten nur noch Geräteverbot und Verbot, Änderungen selbst einzureichen; alle übrigen entfallen.
- Die im Ticket genannten Phasen Spec und Freigabe werden nicht hier, sondern in fünf Folge-Tickets angegangen.
- Der echte Lauf misst nur den Briefing-Agenten, nicht die drei Agenten mit neuem Leseschritt.

## Freigabe-Frage

Dürfen Hilfsagenten künftig ohne deine persönlichen Arbeitsregeln starten, ausser Geräteverbot und Einreichverbot, um fast 90 Prozent Startkosten zu sparen?

## Ampel

Ampel: rot
