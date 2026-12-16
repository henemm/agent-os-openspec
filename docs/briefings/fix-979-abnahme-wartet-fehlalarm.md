---
spec_file: docs/specs/fast/dirigent-abnahme-wartet-979.md
spec_sha256: 9345b6e8b315a51f0f4215ef07edf28cca64755c1093ac6b624c4eba81dd0994
spec_frozen_sha256: 8bb6ec851e103ee57c785263a268f5b5b5d552e326c684dfa82f70cf920f3324
---

# PO-Briefing: fix-979-abnahme-wartet-fehlalarm

- **Spec:** docs/specs/fast/dirigent-abnahme-wartet-979.md
- **Issue:** #979
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Dirigent schlägt bei absichtlich wartenden Abnahmen keinen Fehlalarm mehr und hakt bei ausbleibendem Ergebnis erneut nach.

## Definition of Done

Wartende Abnahmen bleiben bis zu drei Stunden unbehelligt; bleibt das Ergebnis aus, klärt der Dirigent erneut und fragt schliesslich dich.

## Wie geprüft wird

Tests mit nachgestellten Sitzungen prüfen Warten, Obergrenze und erneutes Nachfragen; das Verhalten im echten Betrieb weisen sie nicht nach.

## Kritische Anmerkungen

- Bei blockierter Sitzung ruht das Nachfragen ohne genannte Zeitgrenze; dafür fehlt ein Abnahmekriterium.
- Auch das Pausieren, wenn eine bereits gemeldete Sitzung erneut wartet, hat kein eigenes Abnahmekriterium.
- Die Änderung gilt auch für Abnahmen ganzer Vorhaben (Epics), nicht nur einzelner Aufgaben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
