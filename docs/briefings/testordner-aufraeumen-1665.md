---
spec_file: docs/specs/fast/testordner-aufraeumen-1665.md
spec_sha256: 873b02eb76c52695fc758b16e8aefd5d5224e51123fa6eb6f183bf78b57d87fd
spec_frozen_sha256: 6ef300b2c347713a94d5a179d6037fe4867d0a3393cbd88f17041c346316ff69
---

# PO-Briefing: testordner-aufraeumen-1665

- **Spec:** docs/specs/fast/testordner-aufraeumen-1665.md
- **Issue:** #1665
- **Erstellt:** 2026-12-26

## Was gebaut wird

Jeder neue Testlauf löscht Testordner hart abgebrochener Läufe, und der größte Einzeltest räumt seinen Repo-Klon selbst weg.

## Definition of Done

Nach einem hart abgebrochenen Lauf verschwindet dessen Ordner beim nächsten Teststart, ein laufender Lauf behält seinen, und der große Test hinterlässt keinen Klon.

## Wie geprüft wird

Automatische Tests mit echten Unterprozessen belegen AC-1 bis AC-6; die Messung auf dem iMac nach zwei Arbeitstagen bleibt eine spätere manuelle Prüfung.

## Kritische Anmerkungen

- Die 2-Stunden-Grenze gilt nur, wo getestet wird; ohne neuen Lauf bleibt ein Rest liegen. Von dir entschieden, Netz folgt als henemm-infra#969.
- Messung nach zwei Arbeitstagen hat keinen automatischen Test, ist aber als nachgelagerter Nachweis am Issue vorgesehen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
