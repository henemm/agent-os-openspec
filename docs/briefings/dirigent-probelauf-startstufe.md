---
spec_file: docs/specs/modules/dirigent_probe.md
spec_sha256: 8f242b29271a233a72f951e20f7e1ab1de8301fc55d92e446cf94604e354e8b2
spec_frozen_sha256: 8324d2f1f9040192b6fe559a2a0c198a321c37c7109cf51d0660e0d904aee6a7
---

# PO-Briefing: dirigent-probelauf-startstufe

- **Spec:** docs/specs/modules/dirigent_probe.md
- **Issue:** #1062
- **Erstellt:** 2026-12-17

## Was gebaut wird

Der PO sieht per Befehl vorab, was der Dirigent im nächsten Lauf täte, ohne dass etwas startet oder geschrieben wird.

## Definition of Done

Der Probelauf zeigt Aufgaben, Sitzungen, Plätze und geplante Aktionen, auch ohne angemeldeten Auftrag, und hinterlässt danach keine geänderte Datei.

## Wie geprüft wird

Automatische Tests mit erfundenen Daten belegen jede Anforderung, einschließlich gleicher Startentscheidung wie der Dienst; echte Dienste und echtes GitHub werden nicht geprüft.

## Kritische Anmerkungen

- Startstufe und Grenzen fehlen bewusst; sie folgen in #1109, wie vom PO entschieden.
- Anstöße und Hänger-Meldungen zeigt die Probe nicht, solange der Dienst noch nie lief.
- Zusätzlich enthalten: Abschnitt „Danach an der Reihe“, nicht verlangt, aber harmlos.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
