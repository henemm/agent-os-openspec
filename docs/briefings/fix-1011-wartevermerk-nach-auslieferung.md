---
spec_file: docs/specs/fast/wartevermerk-nach-auslieferung-1011.md
spec_sha256: ef4153712164e5557c0bbb02c5cbf628306f8bec38985d238039208ddbfc82c1
spec_frozen_sha256: 4571f84ac28644235f85fdab10da8ed59a72c0b2ff10a79d1ce0d8e93d420aa8
---

# PO-Briefing: fix-1011-wartevermerk-nach-auslieferung

- **Spec:** docs/specs/fast/wartevermerk-nach-auslieferung-1011.md
- **Issue:** #1011
- **Erstellt:** 2026-12-16

## Was gebaut wird

Nach erledigter oder übersprungener Auslieferung meldet die Fußzeile nicht mehr wegen alter Wartevermerke „Läuft noch“.

## Definition of Done

Alte Wartevermerke verschwinden nach der Auslieferung, auch bei liegengebliebenen Fällen; danach neu gesetzte bleiben sichtbar.

## Wie geprüft wird

Automatische Tests sollen neue und alte Fälle nachweisen; zwei echte Fälle prüft Claude erst nach der Veröffentlichung von Hand.

## Kritische Anmerkungen

- Nach Auslieferung von älteren Programmversionen gesetzte Vermerke werden ausgeblendet; ein ausstehender Deploy bleibt sichtbar.
- Zusätzlich zur Fußzeile werden auch Seitenleiste und Planansicht bereinigt.
- Widerspruch: „Fertig“ verlangt automatische Tests für alles, die zwei echten Fälle werden jedoch von Hand geprüft.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
