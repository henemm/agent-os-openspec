---
spec_file: docs/specs/fast/feat-1188-epic-vorstellen.md
spec_sha256: c979d0bb106e76d3bd36faa4c0be6e66a44ed3bd63bd29e6e1f4ee49a6c74a27
spec_frozen_sha256: 5d1b0d986687b635930530fd14ec17c4d2fdeb94608cf72b74c944224e83aed6
---

# PO-Briefing: feature-1188-epic-vorstellen

- **Spec:** docs/specs/fast/feat-1188-epic-vorstellen.md
- **Issue:** #1188
- **Erstellt:** 2026-12-18

## Was gebaut wird

Sind alle Aufgaben abgenommen, prüft eine frische Sitzung das Epic-Ziel, und das Epic schließt erst nach deiner Bestätigung.

## Definition of Done

Ein Epic zeigt Urteil „erreicht“ oder „nicht erreicht“ mit Beleg, schließt nur nach „Epic: bestätigt“, und Zurückgestelltes löst keine Frage aus.

## Wie geprüft wird

Automatische Tests mit Ersatz-Systemen belegen jede Anforderung und einen Gesamtdurchlauf; ob die Prüfsitzung inhaltlich gut urteilt, belegen sie nicht.

## Kritische Anmerkungen

- Bei „nicht erreicht“ öffnet nichts automatisch neu; du fügst Aufgaben hinzu oder kommentierst „Epic: neu“ (bewusste Entscheidung, im Ticket nicht verlangt).
- Zusätzlich eingebaut: Marker „Epic: neu“ und 30-Minuten-Meldung bei fehlendem Urteil; im Ticket nicht genannt, aber unkritisch.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
