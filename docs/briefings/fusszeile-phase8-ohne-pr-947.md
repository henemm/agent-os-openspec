---
spec_file: docs/specs/fast/fusszeile-phase8-ohne-pr-947.md
spec_sha256: 10e8d7e76bb5818232c6c8f07809441dd0da585d8b0e9fefd5a951b33e07a181
spec_frozen_sha256: e85888f32ad851d99ddf7396301af9b9b040fcb91908470dbfd32f274bb325ff
---

# PO-Briefing: fusszeile-phase8-ohne-pr-947

- **Spec:** docs/specs/fast/fusszeile-phase8-ohne-pr-947.md
- **Issue:** #947
- **Erstellt:** 2026-12-15

## Was gebaut wird

Bei geschlossenen Aufträgen ohne PR und ohne ungesicherten Code zeigt die Fußzeile „✅ Erledigt“ statt dauerhaft „Läuft noch“.

## Definition of Done

Die Fußzeile eines geschlossenen Analyse- oder Betriebsauftrags ohne PR beginnt mit „✅ Erledigt“, und die Altfälle auf dem Server sind aufgeräumt.

## Wie geprüft wird

Automatische Tests prüfen Status und Fußzeilentext je Fallkonstellation in beiden Modi; die Server-Aufräumung der Altfälle wird nur im Issue nachgewiesen.

## Kritische Anmerkungen

- Ungemergte Alt-Zweige mit Issue-Nummer im Commit-Betreff halten einen Auftrag bewusst offen; das kann manuelles Aufräumen erfordern.
- Server-Aufräumung der Altfälle ist manuell, ohne automatischen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
