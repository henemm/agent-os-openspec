---
spec_file: docs/specs/fast/fix-984-ship-sweep-failed.md
spec_sha256: d3a7acdbe4eda106047e837e8e6681c4d650e5cd6dda9af04585e68b4a728831
spec_frozen_sha256: f2e288e155f53b07f9c83a77c22a494268a3706ce5a9a62a134273a0fac76cb3
---

# PO-Briefing: fix-984-ship-sweep-failed

- **Spec:** docs/specs/fast/fix-984-ship-sweep-failed.md
- **Issue:** #984
- **Erstellt:** 2026-12-16

## Was gebaut wird

Nachweislich ausgelieferte Aufgaben zeigt der Plan nach dem Aufräumen beim Sitzungsstart als erledigt.

## Definition of Done

Die fünf bekannten Fälle stehen auf beiden Rechnern als erledigt, im Issue belegt, während laufende Auslieferungen unverändert bleiben.

## Wie geprüft wird

Automatische Tests spielen die Zustände mit nachgeahmtem GitHub durch; die fünf echten Fälle werden erst nach Veröffentlichung von Hand geprüft.

## Kritische Anmerkungen

- Ohne Pull-Request-Nummer im Vermerk und bei wieder offenem Issue bleibt „fehlgeschlagen“ dauerhaft stehen, entgegen der Anfrage.
- Unbelegt, ob Fall #970 diese Nummer hat; ohne sie bliebe er trotz Aufräum-Ziel liegen.
- Kein Test prüft, dass bei unklarer Auskunft zum Pull Request wirklich nichts verändert wird.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
