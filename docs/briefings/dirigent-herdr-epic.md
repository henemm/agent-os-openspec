---
spec_file: docs/specs/fast/dirigent-herdr-epic.md
spec_sha256: abb427c34d21905e8745a441e60da668a9227763fddb9148b9a250995a7e43f5
spec_frozen_sha256: b8e6b4e15828e3da000e5004b3904e92fb58ff2e7c8d4a9294e2a6115c178336
---

# PO-Briefing: dirigent-herdr-epic

- **Spec:** docs/specs/fast/dirigent-herdr-epic.md
- **Issue:** #1150
- **Erstellt:** 2026-12-17

## Was gebaut wird

Ein Programm arbeitet die Aufgaben eines Vorhabens nacheinander ab, jede in einer eigenen Claude-Sitzung.

## Definition of Done

Zwei echte Probe-Aufgaben laufen nacheinander durch, der Ablauf steht im Ticket, und die neue Version ist veröffentlicht.

## Wie geprüft wird

Tests mit Attrappen prüfen die Regeln; der echte Lauf belegt nur das Nacheinander, nicht das Verhalten bei Neustart.

## Kritische Anmerkungen

- Ob Sitzungen einen Programm-Neustart wirklich überleben und nichts doppelt startet, wird nicht echt erprobt.
- Zusätzlich: Das Programm beendet fertige Sitzungen selbst, sobald ihr Ticket geschlossen ist und sie ruhen.
- Unklar bleibt, wie oft neu gestartet wird, wenn eine arbeitende Sitzung ohne geschlossenes Ticket endet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
