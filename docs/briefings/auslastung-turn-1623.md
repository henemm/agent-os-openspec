---
spec_file: docs/specs/fast/turn-label-zugbeginn-1623.md
spec_sha256: 8423f2d99aa366eb7cbd4cbac160f7e97e5c92ed110ae1cf10407455dcde11db
spec_frozen_sha256: 8bd5cbf1b4b837acc912beb50eb7d274782262dc3c8a71ae92cffa5ecd162ca1
---

# PO-Briefing: auslastung-turn-1623

- **Spec:** docs/specs/fast/turn-label-zugbeginn-1623.md
- **Issue:** #1623
- **Erstellt:** 2026-12-25

## Was gebaut wird

Arbeitende Sitzungen, die zuvor „wartet" gemeldet hatten, zählen in der Auslastungsprüfung wieder als bauend.

## Definition of Done

Eine Sitzung, die nach einem Zugende weiterarbeitet, zählt als bauend, während eine wirklich wartende Sitzung weiterhin als frei gilt.

## Wie geprüft wird

Automatische Tests belegen das Setzen beim Zugbeginn, das Nichtsetzen bei Ende und das fehlerfreie Scheitern; echtes Zusammenspiel mit laufenden Sitzungen bleibt ungeprüft.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
