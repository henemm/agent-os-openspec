---
spec_file: docs/specs/fix-774-handoff-doppelstart.md
spec_sha256: 89a2a3da6605fc5f4ee6248c3dad65809c4b87e2de720eebc5fe01724bfbf453
spec_frozen_sha256: 0ace81b5f1e772e3e675f2dd52e11c4585adf9755a1158ca5794f1127cc37b95
---

# PO-Briefing: fix-774-handoff-doppelstart

- **Spec:** docs/specs/fix-774-handoff-doppelstart.md
- **Issue:** #774
- **Erstellt:** 2026-12-07

## Was gebaut wird

Nach einer Übergabe arbeitet nur noch die frische Sitzung weiter; die alte wird angehalten, Doppelstarts unterbleiben.

## Definition of Done

Eine übergebene Sitzung kann keinen Schritt mehr starten, und eine dritte Sitzung erhält beim erneuten Übergeben "schon erledigt" statt eines Neustarts.

## Wie geprüft wird

Automatische Tests mit nachgebildeter Sitzungsverwaltung decken alle Kriterien ab; ein Echtlauf mit der echten Sitzungsverwaltung wird nicht geprüft.

## Kritische Anmerkungen

- Die gestartete Nachfolgerin darf dieselbe Phase nochmals übergeben; gewollt für Weitergabe, sonst startet nichts doppelt.
- Bereits offene, untätige Doppel-Sitzungen räumt die Änderung nicht auf; sie verhindert nur neue.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
