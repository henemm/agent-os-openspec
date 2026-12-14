---
spec_file: docs/specs/fast/ship-closes-vermerk.md
spec_sha256: 375b0923903a24c073e118109bef4cc5ed2e4e7788452ffe76e728a986acebb8
spec_frozen_sha256: 6d1350a752ae799faa88b59798501c98362537695543471b7baefb0a772ea442
---

# PO-Briefing: ship-closes-vermerk

- **Spec:** docs/specs/fast/ship-closes-vermerk.md
- **Issue:** #906
- **Erstellt:** 2026-12-14

## Was gebaut wird

Die Auslieferung stellt sicher, dass jeder PR das zugehörige Issue schliesst, und bricht ab, wenn die Nummer fehlt.

## Definition of Done

Ein mit dem Auslieferungsskript gemergter PR trägt den Schliess-Vermerk, das Issue ist danach geschlossen, und ohne bekannte Nummer wird nicht gemergt.

## Wie geprüft wird

Automatische Tests ohne Netz prüfen alle fünf Kriterien; das tatsächliche Schliessen auf GitHub wird nicht getestet.

## Kritische Anmerkungen

- Unklar, was bei einem PR-Text mit Vermerk auf eine andere Issue-Nummer passiert; die Spec prüft nur das Vorhandensein.
- Die Definition of Done verlangt den Beleg, dass das Issue nach dem Merge wirklich geschlossen wird, nicht ausdrücklich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
