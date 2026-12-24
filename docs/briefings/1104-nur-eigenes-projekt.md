---
spec_file: docs/specs/fast/nur-eigenes-projekt-1104.md
spec_sha256: 3e34dc92c1ed849fb0e32b63dad7dc39f4a16486b79fdf62206c9954249d30bc
spec_frozen_sha256: 8be6f5de83fdc94ea1efb376885cb4ccb0f56736744a17d5ca071f42fe69fd01
---

# PO-Briefing: 1104-nur-eigenes-projekt

- **Spec:** docs/specs/fast/nur-eigenes-projekt-1104.md
- **Issue:** #1104
- **Erstellt:** 2026-12-24

## Was gebaut wird

Sitzungen bekommen im Start-Hinweis die Anweisung, nur Sitzungen des eigenen Projekts aufzulisten, zu lesen oder anzuschreiben.

## Sichtbare Änderung

- **Heute:** Der Start-Hinweis jeder Sitzung enthält keine Regel zu Sitzungen anderer Projekte.
- **Danach:** Eine zusätzliche Zeile sagt „nur das eigene Projekt“ und liefert einen Befehl, der nur Sitzungen unter dem Ordner des eigenen Projekts zeigt. Ausnahme: Du nennst die andere Sitzung.
- **Was wegfällt oder schlechter wird:** Nichts. Der Hinweis wird um etwa 200 Zeichen länger.

## Definition of Done

Jede neue Sitzung zeigt im Start-Hinweis die Regel, den gefilterten Befehl und die Ausnahme, ohne dass irgendeine Sperre hinzukommt.

## Wie geprüft wird

Automatische Tests prüfen Regel, Ordnerermittlung inklusive Worktree und Längengrenze; ob Sitzungen sich tatsächlich daran halten, wird nicht geprüft.

## Kritische Anmerkungen

- Die Zeichengrenze des Hinweises steigt von 600 auf 800; das ist eine technische Zusatzänderung, im Ticket nicht verlangt.
- Reine Anweisung ohne Sperre: Eine Sitzung kann fremde Sitzungen weiterhin sehen, wenn sie die Regel ignoriert.
- Die Dokumentationsänderung (AC-5) hat keinen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
