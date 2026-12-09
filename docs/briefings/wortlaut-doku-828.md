---
spec_file: docs/specs/fast/wortlaut-doku-828.md
spec_sha256: 24fc772ea8a134cadd84c5886501c44a1b198b6830f15cc34a4f5c7857b7e91b
spec_frozen_sha256: a09946413046644591c4597bf48ee1981180dc079c37f408014401854960c8a2
---

# PO-Briefing: wortlaut-doku-828

- **Spec:** docs/specs/fast/wortlaut-doku-828.md
- **Issue:** #828
- **Erstellt:** 2026-12-09

## Was gebaut wird

Dreizehn Tests zu Doku- und Befehlstexten brechen künftig nicht mehr bei harmlosen Umformulierungen, prüfen aber weiter tragende Verweise.

## Definition of Done

Alle dreizehn Tests sind umgestellt, begründet gestrichen oder bewusst festgeschrieben; Testsuite grün, neue Patch-Version veröffentlicht, Issue geschlossen.

## Wie geprüft wird

Umformulierte Texte lassen die Tests grün, entfernte tragende Verweise machen sie rot; Doku-Inhalte selbst bleiben ungeprüft und unverändert.

## Kritische Anmerkungen

- Zwei Überschriften-Tests werden durch einen allgemeinen Verweis-Test ersetzt; Überschriften ohne Verweis darauf sind danach ungeschützt.
- Nur die Überschrift „Rollen und Zusammenarbeit“ bleibt wörtlich festgeschrieben, alle übrigen Pflicht-Überschriften entfallen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
