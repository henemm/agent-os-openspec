---
spec_file: docs/specs/fast/fix-835-spaete-freigabe.md
spec_sha256: 6942a0760d92ab67536338cf237d0db858763324a35ec6a4704221109a9e1e90
spec_frozen_sha256: 28f23122e401a412032deea33d18b21f2c871972647f066ba0c7fc969ac353fd
---

# PO-Briefing: fix-835-spaete-freigabe

- **Spec:** docs/specs/fast/fix-835-spaete-freigabe.md
- **Issue:** #835
- **Erstellt:** 2026-12-08

## Was gebaut wird

Ein schlichtes „approved“ startet die Umsetzung sofort in einer frischen Sitzung, ohne dass die alte nochmals teuer nachlädt.

## Definition of Done

Nach einem reinen „approved“ läuft die Arbeit in einem neuen Tab weiter, die Messung steht im Issue, die Version ist veröffentlicht.

## Wie geprüft wird

Automatische Tests prüfen alle sechs Fälle; die tatsächliche Token-Ersparnis wird danach nicht erneut gemessen.

## Kritische Anmerkungen

- Für dich sichtbar: dein „approved“ wird im alten Tab mit Hinweis angehalten, weiter geht es im neuen.
- Gilt nur im Auto-Modus mit herdr; Freigaben mit Zusatztext oder in Cloud-Sitzungen kosten weiterhin.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
