---
spec_file: docs/specs/fast/fix-1513-qa-stamp-pfad.md
spec_sha256: e031a57cad2251122b83d4db9d27af9fbe38cccc94adbe88b7ee0a3b86885b81
spec_frozen_sha256: a7fc5cc9040dda48d01c36fe029c48203cc98fa669a4f53a347a5b69cef6b46d
---

# PO-Briefing: fix-1513-qa-stamp-pfad

- **Spec:** docs/specs/fast/fix-1513-qa-stamp-pfad.md
- **Issue:** #1513
- **Erstellt:** 2026-12-24

## Was gebaut wird

Das Prüfgate merkt sich den Ausgabepfad künftig vollständig, damit Phase 7 den Prüfstempel nicht fälschlich als veraltet meldet.

## Definition of Done

Nach einer Prüfung im Datei-Modus meldet Phase 7 den Stempel nicht mehr als „stale“ und verlangt keinen zweiten Komplettlauf.

## Wie geprüft wird

Ein automatischer Test belegt den vollständigen Pfad im Stempel und die fehlende „außerhalb des Projekts“-Meldung; der Ablauf mit echtem Komplettlauf wird nicht geprüft.

## Kritische Anmerkungen

- Keine Ursprungs-Issue-Datei vorhanden; Abgleich nur gegen die im Auftrag genannte Beschreibung. Sie ist in der Spec vollständig abgedeckt.
- Spec enthält keinen eigenen Test-Plan-Abschnitt; Tests liegen als separate Datei vor und decken die drei Kriterien.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
