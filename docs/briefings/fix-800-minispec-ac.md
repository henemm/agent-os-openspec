---
spec_file: docs/specs/fast/fix-800-minispec-ac.md
spec_sha256: 448ff061d97bfe6fbb67eff93f317ed91d2644b57f2329730943522be4bfd47e
spec_frozen_sha256: c9ff3e018864a84f7aa20456850cb4460b69f00f0cafd34014d09ae71535d9fd
---

# PO-Briefing: fix-800-minispec-ac

- **Spec:** docs/specs/fast/fix-800-minispec-ac.md
- **Issue:** #800
- **Erstellt:** 2026-12-08

## Was gebaut wird

Die Vorlage für Schnell-Aufträge erhält die Form, die die Sperre verlangt, damit vorlagentreue Aufträge nicht mehr blockiert werden.

## Definition of Done

Ein nach der Vorlage ausgefüllter Schnell-Auftrag darf ohne Sperre mit dem Programmieren beginnen; die Sperre selbst bleibt unverändert.

## Wie geprüft wird

Ein Test füllt die Vorlage aus und lässt die Sperre urteilen; der neue Erklärhinweis in der Vorlage wird nicht automatisch geprüft.

## Kritische Anmerkungen

- Zusatz: auch die Anleitung zum Spec-Schreiben nennt künftig die Pflichtform – passt zum Ticketziel, war aber nicht wörtlich verlangt.
- Der Hinweis „mindestens 30 Zeichen je Eintrag" in der Vorlage hat keinen eigenen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
