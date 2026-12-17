---
spec_file: docs/specs/modules/ac-ankreuzkaestchen-758.md
spec_sha256: 155731ac2f124e8e474a45a1e252f2294188e9e8e3e5ef02cf020ea34a96194b
spec_frozen_sha256: b8e347bd6a43c96ae6627acc892540fdf301d1fe8d2989bb36ef38c8ae1ab705
---

# PO-Briefing: issue-758-ac-ankreuzkaestchen

- **Spec:** docs/specs/modules/ac-ankreuzkaestchen-758.md
- **Issue:** #758
- **Erstellt:** 2026-12-17

## Was gebaut wird

Acceptance Criteria mit Ankreuzkästchen werden von Prüfer, Edit-Gate und Spec-Prüfung wie normale Einträge erkannt.

## Definition of Done

Eine Spec mit Kästchen-ACs wird vom Prüfer vollständig aufgelistet, das Edit-Gate sperrt nicht, und der Regressionslauf ist grün.

## Wie geprüft wird

Automatische Tests belegen jede Acceptance Criterion; nachgewiesen wird das Erkennungsverhalten, nicht der Einsatz in einem echten Projekt.

## Kritische Anmerkungen

- Zusatz: Die Vorlage für neue Specs wird ebenfalls geändert, das verlangte das Ticket nicht.
- Kästchen-ACs unter 30 Zeichen werden neu als zu kurz gemeldet; das kann in Projekten Freigaben bremsen.

## Freigabe-Frage

Soll die nicht angefragte Änderung an der Spec-Vorlage für neue Specs in diesem Ticket mitgebaut werden?

## Ampel

Ampel: rot
