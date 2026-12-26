---
spec_file: docs/specs/fast/hook-python-pfad-1673.md
spec_sha256: 77f05fcbd6c383d2c22d97141d63e77dbdbe395fe62068da825aec051d8846d7
spec_frozen_sha256: 1391fee7c139dae2f459c354026ebe86c6873a1777812146bf84361cd5980859
---

# PO-Briefing: hook-python-pfad-1673

- **Spec:** docs/specs/fast/hook-python-pfad-1673.md
- **Issue:** #1673
- **Erstellt:** 2026-12-26

## Was gebaut wird

Hooks finden selbst ein neues Python, und Sitzungen ohne Fenster starten mit vollständigem Suchpfad, damit die Schutzregeln wieder greifen.

## Sichtbare Änderung

- **Heute:** Startet eine Sitzung ohne Fenster mit kurzem Suchpfad, melden Hooks nur „hook failed“ und lassen alles durch.
- **Danach:** Hooks starten sich mit einem passenden Python neu. Fehlt eines, erscheint eine klare Meldung, und Schreiben oder Bash wird gesperrt.
- **Was wegfällt oder schlechter wird:** Nichts. Lesen bleibt immer frei. Ohne neues Python ist auch harmloses Bash gesperrt.

## Definition of Done

Eine Sitzung ohne Fenster mit kurzem Suchpfad wird von den Schutzregeln geprüft oder schreibende Aktionen werden mit klarer Meldung gesperrt.

## Wie geprüft wird

Automatische Tests mit echtem Python 3.9 und kurzem Suchpfad belegen Neustart, Sperre und Lesefreiheit; echte Sitzungsstarts bleiben ungeprüft.

## Kritische Anmerkungen

- Ist die Hook-Eingabe unlesbar oder leer, wird nicht gesperrt (Exit 1); in diesem Sonderfall bleibt eine Lücke.
- Die Tests der Startbefehl-Änderung (AC-4) sind nur allgemein als „Tests zu Leitstand-Start“ benannt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
