---
spec_file: docs/specs/fast/agenten-omit-848.md
spec_sha256: d82ca6436e657d5d65f020290c3663ffb16af3765b1ce11482a2aabe9271452b
spec_frozen_sha256: cdc325b8041c6da0eed5ce2e5f9ba950ae11b2a3bee266cff659892580e11465
---

# PO-Briefing: agenten-omit-848

- **Spec:** docs/specs/fast/agenten-omit-848.md
- **Issue:** #848
- **Erstellt:** 2026-12-08

## Was gebaut wird

Sechs weitere Helfer-Agenten starten schlanker und bekommen die wichtigen Projekt- und Server-Regeln direkt mitgeliefert.

## Definition of Done

Alle sechs Agenten starten ohne die grosse Regeldatei, tragen die Regeln selbst, Tests sind grün, Version veröffentlicht, Ersparnis im Ticket.

## Wie geprüft wird

Automatische Tests prüfen Einstellung und Regeltexte je Agent; die Ersparnis wird einmalig von Hand gemessen, nicht dauerhaft getestet.

## Kritische Anmerkungen

- Drei iOS-Agenten bekommen begründet keine Server-Regeln, weil sie nie Server-Code schreiben; so vom Ticket vorgesehen.
- Zusätzlich: Ein künftiger iOS-Agent ohne Entscheidung lässt die Tests fehlschlagen — kleine, sinnvolle Erweiterung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
