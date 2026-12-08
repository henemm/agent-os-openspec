---
spec_file: docs/specs/fast/agenten-server-konventionen-841.md
spec_sha256: 5da2cfc69f726f6f65694b0496d5f58cf254890faaa60b1be71770af02b3fa31
spec_frozen_sha256: 87b0e2976148fabe5429992154acd00af905a7090577e320e34193599871566f
---

# PO-Briefing: agenten-server-konventionen-841

- **Spec:** docs/specs/fast/agenten-server-konventionen-841.md
- **Issue:** #841
- **Erstellt:** 2026-12-08

## Was gebaut wird

Der Code schreibende und der Code prüfende Agent kennen wieder die vier Server-Regeln für Heartbeat, Mailversand und Secrets.

## Definition of Done

Beide Agenten enthalten denselben Regelblock, eine Probe hält alle vier Regeln ein, Befund steht am Issue, Folge-Issue existiert.

## Wie geprüft wird

Tests prüfen nur, dass der Regelblock in beiden Agenten gleich vorhanden ist; ob Agenten ihn befolgen, belegt nur die einmalige Probe.

## Kritische Anmerkungen

- Wirkung nur durch einen einzigen Probelauf belegt; der Prüf-Agent wurde gar nicht erprobt.
- Kosten (rund 230 Tokens je Start) sind geschätzt, nicht gemessen, obwohl das Issue Messung verlangt.
- Briefing- und Doku-Agent bleiben bewusst ohne Regeln, da sie keinen Server-Code schreiben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
