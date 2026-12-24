---
spec_file: docs/specs/fast/ship-refs-nachgelagert-1570.md
spec_sha256: 4bca0e391b4c14ce324d78b24618c087b8680f2295676d0082de914e1dabb421
spec_frozen_sha256: 1acdc267257743a15d26d1f1fca02093dbce26d33424538e035bb7a1977efca5
---

# PO-Briefing: ship-refs-nachgelagert

- **Spec:** docs/specs/fast/ship-refs-nachgelagert-1570.md
- **Issue:** #1570
- **Erstellt:** 2026-12-24

## Was gebaut wird

Beim Ausliefern bleibt ein Issue offen, solange ein nachgelagertes Kriterium ohne Beleg ist; nach dem letzten Beleg wird das Schließen angesagt.

## Sichtbare Änderung

- **Heute:** Das Ausliefern schließt das Issue immer, auch bei offenem nachgelagertem Kriterium.
- **Danach:** Bei offenem Kriterium verweist der PR-Text nur auf das Issue; es bleibt offen. Nach dem letzten Beleg erscheint ein Hinweis zum Schließen.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Ein Issue mit unbelegtem nachgelagertem Kriterium bleibt nach dem Ausliefern offen, andere Issues schließen wie bisher.

## Wie geprüft wird

Automatische Tests belegen alle vier Kriterien; ein echter Lauf gegen GitHub wird nicht nachgewiesen.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
