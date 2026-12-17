---
spec_file: docs/specs/fast/fix-1074-schliessen-erst-nach-ruhe.md
spec_sha256: 50e02da6e504755dfd3022ce1f12752ce2c9d6c31a860439320b5243bc89a677
spec_frozen_sha256: 77f30c90fcf54dd156808776fa7d407a328a74b5df7fd1edfa877c0328a6c2ea
---

# PO-Briefing: fix-1074-schliessen-erst-nach-ruhe

- **Spec:** docs/specs/fast/fix-1074-schliessen-erst-nach-ruhe.md
- **Issue:** #1074
- **Erstellt:** 2026-12-17

## Was gebaut wird

Sitzungen zu erledigten Aufgaben schließt der Dirigent erst nach zehn Minuten Ruhe, nicht mitten in der Arbeit.

## Definition of Done

Arbeitende oder wartende Sitzungen bleiben offen; nach zehn Minuten ununterbrochener Ruhe verschwindet ihr Fenster.

## Wie geprüft wird

Automatische Tests mit nachgebildeten Fenstern prüfen Offenbleiben, Schließen und Fehlerfälle, jedoch keine echten Fenster.

## Kritische Anmerkungen

- Anders als in der Vorlage-Regel verhindert eine abweichende Nummer im Fensternamen das Schließen nicht.
- Schließen ohne Dirigent-Dienst bleibt unverändert; laut Spec prüft dieser Weg selbst.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
