---
spec_file: docs/specs/fast/epic-teile-repo-nummer-989.md
spec_sha256: 5c71037096cc7a31bd8935c31ef3c2fef6e9cf3257dc812f55675dedcd5b3c44
spec_frozen_sha256: 9c75764b3239eee16cb10bf15b24de54a76d2a1ac1ee0cf62f53903e1aa99439
---

# PO-Briefing: epic-teile-repo-nummer-989

- **Spec:** docs/specs/fast/epic-teile-repo-nummer-989.md
- **Issue:** #989
- **Erstellt:** 2026-12-16

## Was gebaut wird

Die Epic-Abnahme erkennt neue Teile aus anderen Repos, auch wenn deren Nummer schon bekannt ist.

## Definition of Done

Ein fremder Teil mit bekannter Nummer startet eine neue Abnahme; unveränderte Epics ohne fremde Teile starten keine.

## Wie geprüft wird

Automatische Tests mit nachgestelltem GitHub und Terminal belegen alle fünf Kriterien, aber keinen echten Lauf.

## Kritische Anmerkungen

- Gleiche Nummern aus zwei Repos bleiben in Planung und Stand verwechselbar; fremde Pull Requests werden übersehen.
- Nicht behoben: gleicher Repo-Name bei anderem Besitzer; im Issue nur theoretische Randnotiz, kein Fertig-Kriterium.
- Alte Einträge werden nur beim Lesen umgedeutet; nicht erreichte Epics mit fremdem Teil starten einmal zusätzlich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
