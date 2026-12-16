---
spec_file: docs/specs/fast/dirigent-ausfall-983.md
spec_sha256: 60963f90983bf91b35add71ea08ed047395184acdd4970bcc0e9a939bc4131d4
spec_frozen_sha256: 3c548ff51b4ce961d72d969455269c466f50872ef541a25e1ae5a767069e3b08
---

# PO-Briefing: dirigent-ausfall-983

- **Spec:** docs/specs/fast/dirigent-ausfall-983.md
- **Issue:** #983
- **Erstellt:** 2026-12-16

## Was gebaut wird

Du erhältst eine Nachricht, sobald ein fester Rechner ausgefallen ist.

## Definition of Done

Ein Probelauf erzeugt genau eine Ausfallmeldung, alle Tests bestehen und die Änderung ist veröffentlicht.

## Wie geprüft wird

Nachgestellte Ausfälle prüfen das Meldeverhalten, nicht aber echte Zustellung oder echte Rechnererkennung.

## Kritische Anmerkungen

- Unverlangt: Bei anhaltendem Ausfall startet nach zehn Läufen keine Rückfrage-Sitzung mehr.
- Eigene Abfragefehler erkennt er nur am fehlenden Server oder fehlenden Daten; andere können Fehlalarm auslösen.
- Der Testplan nennt keinen Test dafür, dass ausgelastete Rechner keine Meldung auslösen.

## Freigabe-Frage

Soll bei Rechnerausfall die bisherige Rückfrage-Sitzung nach zehn Läufen entfallen, sodass nur die Ausfallmeldung bleibt?

## Ampel

Ampel: rot
