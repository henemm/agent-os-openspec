---
spec_file: docs/specs/fast/fix-1499-unborn-head.md
spec_sha256: d240003692ab8c61fdacdf7a81a0af11d5087f443a1a5f2f4d13e5c4f24d6c90
spec_frozen_sha256: b93dbe75e7a554763f5204027763a62496e676c1f47ee1f02aabf2555b9d2e6a
---

# PO-Briefing: fix-1499-unborn-head

- **Spec:** docs/specs/fast/fix-1499-unborn-head.md
- **Issue:** #1499
- **Erstellt:** 2026-12-23

## Was gebaut wird

In neuen Projekten ohne ersten Speicherstand kannst du arbeiten, ohne dass die Sperre blockiert.

## Sichtbare Änderung

- **Heute:** Ein neu angelegtes Projekt sperrt alle Schreibaktionen und verlangt eine Arbeitskopie, die dort nicht entstehen kann.
- **Danach:** Dort kann man Dateien anlegen und den ersten Speicherstand erzeugen, danach gilt die Sperre wieder. Dasselbe gilt für einen neuen, völlig leeren Seitenzweig in einem bestehenden Projekt.
- **Was wegfällt oder schlechter wird:** Auf so einem leeren Seitenzweig greift die Sperre bis zum ersten Speicherstand nicht mehr.

## Definition of Done

Die veröffentlichte Version erlaubt Schreiben in neuen Projekten und sperrt ab dem ersten Speicherstand wie bisher.

## Wie geprüft wird

Automatische Tests prüfen neue, gespeicherte und Sonderfall-Projekte; leeren Seitenzweig und den Ablauf bis zum ersten Speichern nicht.

## Kritische Anmerkungen

- Leere Seitenzweige in bestehenden Projekten werden frei; das Ticket nannte nur neue Projekte.
- Neue Projekte im seltenen Speicherformat „reftable“ bleiben gesperrt, das Problem besteht dort weiter.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
