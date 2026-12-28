---
spec_file: docs/specs/fast/framework-schalter-behaelt-kontext-1710.md
spec_sha256: 2f73dd1acc5239e4532bdac8151bde2ffbd51deac9861bed264dfafb5580180f
spec_frozen_sha256: ac1525caea7d9a5d02e515cd334b87d7c08a728228c96e0617b2987c3bde8133
---

# PO-Briefing: framework-schalter-behaelt-kontext

- **Spec:** docs/specs/fast/framework-schalter-behaelt-kontext-1710.md
- **Issue:** #1710
- **Erstellt:** 2026-12-28

## Was gebaut wird

Der Schalter „Framework aus“ schaltet nur noch den Ablauf ab; Kontext-Sicherung, Wartet-auf-dich, Selbstschliessen und Leitstand laufen weiter.

## Sichtbare Änderung

- **Heute:** Bei „Framework aus“ fehlen Kontext-Sicherung, Wartet-auf-dich-Meldung, Selbstschliessen und Leitstand-Antworten.
- **Danach:** Diese Funktionen arbeiten auch dort; der Leitstand verlangt in solchen Projekten keine Freigabewörter wie „approved“.
- **Was wegfällt oder schlechter wird:** Nichts. Phasen und Gates bleiben dort aus.

## Definition of Done

In einem Projekt mit „Framework aus“ entstehen Kontext-Sicherung und Leitstand-Antwortdatei, während Phasen- und Edit-Gates weiterhin nicht eingreifen.

## Wie geprüft wird

Automatische Tests prüfen Hooks, Gates und Leitstand-Text; das echte Verhalten in einer Sitzung bleibt manuelle Abnahme.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
