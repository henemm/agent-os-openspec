---
spec_file: docs/specs/fast/space-close-nur-mit-id-1254.md
spec_sha256: 55df5bc514b7ff7f1cb16c93e4a9e7271010980be3b08b285afe0255da4a8d8f
spec_frozen_sha256: 71b9189943f7e1086d349b0178a9b0751359482ea7ce4f3af2574e62838729b7
---

# PO-Briefing: space-close-id-1254

- **Spec:** docs/specs/fast/space-close-nur-mit-id-1254.md
- **Issue:** #1254
- **Erstellt:** 2026-12-19

## Was gebaut wird

Sitzungen erfahren in Hinweisen und Anleitungen nur noch, wie sie ausschliesslich ihren eigenen Bereich schliessen, immer mit Kennung.

## Definition of Done

Start-Hinweis, Leitstand-Anleitung und Bedienungsanleitung nennen das Schliessen nur noch mit Kennung, Tests laufen grün, Änderung ist ausgeliefert.

## Wie geprüft wird

Tests suchen die Anleitungen nach dem Befehl ohne Kennung ab und sichern das Selbst-Schliessen ab; echtes Verhalten im Betrieb prüft kein Test.

## Kritische Anmerkungen

- Die globalen Regeln liegen ausserhalb dieses Repos, sind laut Spec bereits angepasst und verteilt; hier nicht prüfbar.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
