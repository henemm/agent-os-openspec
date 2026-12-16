---
spec_file: docs/specs/fast/intake-nur-nachweis-994.md
spec_sha256: 73067e430b6e717eaf3bf380e9008d0804e2b3a149c61a99c580cf2cef092122
spec_frozen_sha256: 5d6d83c4b5fe3cc723aa80470e01ac2af8a0bbd8f2f0367bedc12c4ea217b6c7
---

# PO-Briefing: intake-nur-nachweis-994

- **Spec:** docs/specs/fast/intake-nur-nachweis-994.md
- **Issue:** #994
- **Erstellt:** 2026-12-16

## Was gebaut wird

Fehlt einem ausgelieferten Issue nur der Nachweis, nennt die Aufnahme diesen, statt Bauarbeit zu starten.

## Definition of Done

Fehlt nur der Nachweis, nennt die Aufnahme ihn und registriert die Sitzung; fehlt Code, läuft alles wie bisher.

## Wie geprüft wird

Automatische Tests prüfen die Fälle mit nachgestellten Daten und den Anweisungstext, nicht aber, ob Sitzungen ihn befolgen.

## Kritische Anmerkungen

- Unverlangt: Nach erbrachtem Nachweis schliesst die Sitzung das Issue selbst, damit erneut abgenommen wird.
- Bei älteren Abnahmen ohne Kennzeichnung beurteilt die Sitzung selbst am Text, ob nur Nachweise fehlen.

## Freigabe-Frage

Darf die Sitzung nach erbrachtem Nachweis das Issue selbst schliessen, damit die Abnahme erneut prüft?

## Ampel

Ampel: rot
