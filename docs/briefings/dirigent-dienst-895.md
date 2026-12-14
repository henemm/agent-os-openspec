---
spec_file: docs/specs/fast/dirigent-dienst-895.md
spec_sha256: 63f13756d9c8f07b419ac760e6cf7a655f500fc59b0df4a72e426c400b0c80ce
spec_frozen_sha256: edde5bb05517b8916472ab2b44537f0a372f3c46b17d1cafd05966d352005ece
---

# PO-Briefing: dirigent-dienst-895

- **Spec:** docs/specs/fast/dirigent-dienst-895.md
- **Issue:** #895
- **Erstellt:** 2026-12-14

## Was gebaut wird

Ein Skript führt den Dirigenten-Plan selbst aus, also Aufgaben starten und beenden, ohne dass eine Claude-Sitzung nötig ist.

## Definition of Done

Ein Testlauf startet die richtigen Aufgaben in richtiger Reihenfolge, schliesst erledigte, startet nichts doppelt und hinterlässt ein Protokoll.

## Wie geprüft wird

Automatische Tests mit Attrappen für herdr und GitHub prüfen jede Anforderung; echter Dauerbetrieb auf den echten Rechnern wird nicht getestet.

## Kritische Anmerkungen

- Dauerbetrieb fehlt noch: Das Skript läuft nur auf Aufruf, der automatische Takt folgt erst mit #896.
- Zusätzlich eingebaut: Seitenleisten-Aktualisierung; Meldungen und Fehler werden bis #896/#897 nur protokolliert, nicht weitergeleitet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
