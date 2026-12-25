---
spec_file: docs/specs/fast/qa-gate-vorabpruefung.md
spec_sha256: 4a26960d5c41c199c85771222a1a0c52f07298f5a063a7eb4dde3ca083cb6af9
spec_frozen_sha256: 322033821cda880a05c385abe8f0f4babe2f0013fed74c487bc34d2b41e589d2
---

# PO-Briefing: qa-gate-vorabpruefung

- **Spec:** docs/specs/fast/qa-gate-vorabpruefung.md
- **Issue:** #1602
- **Erstellt:** 2026-12-25

## Was gebaut wird

Das QA-Gate prüft Protokoll und Screenshot vor dem langen Testlauf, damit formale Fehler nicht erst nach 35 Minuten auffallen.

## Definition of Done

Ein Protokoll mit offenem Punkt, fehlendem Verdict oder schlechtem Screenshot bricht sofort ab, ohne dass der Testlauf startet.

## Wie geprüft wird

Automatische Tests belegen Abbruch ohne Testlauf und unveränderten Ablauf bei gültigem Protokoll; der Hinweis in der Arbeitsanleitung ist nicht getestet.

## Kritische Anmerkungen

- Der verlangte Hinweis zu validate nach stamp in der Arbeitsanleitung steht im Text, hat aber keine Acceptance Criterion und keinen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
