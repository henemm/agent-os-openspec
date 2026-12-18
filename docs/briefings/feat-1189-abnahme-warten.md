---
spec_file: docs/specs/fast/abnahme-warten-1189.md
spec_sha256: 4669f5bd9e6f3779388fe66d077fbe3d0a8694608fda0726f77f283dd6d39d96
spec_frozen_sha256: a46e2a4c8c65291d77afc711b640821f6883c9eec1304960a8b438c92c6ff1f7
---

# PO-Briefing: feat-1189-abnahme-warten

- **Spec:** docs/specs/fast/abnahme-warten-1189.md
- **Issue:** #1189
- **Erstellt:** 2026-12-18

## Was gebaut wird

Die Abnahme kann „warten bis Zeitpunkt“ melden; der Dirigent startet und alarmiert bis dahin nicht und prüft danach selbstständig erneut.

## Definition of Done

Vor dem Zeitpunkt gibt es weder Start noch Stillstand-Alarm, ab dem Zeitpunkt startet automatisch eine frische Prüfsitzung, beides per Test belegt.

## Wie geprüft wird

Tests mit Ersatz-Uhrzeit und Ersatz-GitHub belegen beide Zustände und den Lagebericht-Hinweis; ein echter Cron-Lauf wird nicht nachgewiesen.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
