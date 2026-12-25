---
spec_file: docs/specs/fast/plugin-fassung-schlank-1628.md
spec_sha256: cb5c880fb1764cd2229e9af631b1824fe4059280722ef9e2f3662e04d82ef2aa
spec_frozen_sha256: 42fcf6f194e8b21261306fec6d326d243ea576366939e505dbebbd0bc829de54
---

# PO-Briefing: plugin-fassung-schlank

- **Spec:** docs/specs/fast/plugin-fassung-schlank-1628.md
- **Issue:** #1628
- **Erstellt:** 2026-12-25

## Was gebaut wird

Die installierte Plugin-Fassung wird von 57 MB auf höchstens 20 MB verkleinert, ohne dass sich für Anwender etwas ändert.

## Sichtbare Änderung

- **Heute:** Jede Installation lädt das ganze Repository, rund 57 MB, samt Nachweisen und Tests.
- **Danach:** Ein eigener Auslieferungszweig enthält nur, was Befehle und Hooks brauchen. Die Installation wiegt höchstens 20 MB; Name, Befehle und Hooks bleiben gleich.
- **Was wegfällt oder schlechter wird:** In der installierten Fassung fehlen Nachweise, Spezifikationen, Kontext, Briefings und Tests. Auf dem Hauptzweig bleiben sie vollständig erhalten.

## Definition of Done

Die erste Version nach dem Merge liegt im Zwischenspeicher mit höchstens 20 MB, und die Sitzungsstart-Hooks laufen damit.

## Wie geprüft wird

Automatische Tests belegen Ausschlussliste, Hook-Lauffähigkeit, Zweig-Fortschreibung und Marktplatz-Eintrag; die echte Größe nach Auslieferung wird nur nachgelagert manuell belegt.

## Kritische Anmerkungen

- AC-6 (Größe im Zwischenspeicher, Erreichbarkeit der Nachweise) hat bewusst keinen automatischen Test, sondern wird nach der Auslieferung belegt.
- Migration: Der Auslieferungszweig muss vor dem Merge einmal angelegt werden, sonst zeigt der Marktplatz ins Leere.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
