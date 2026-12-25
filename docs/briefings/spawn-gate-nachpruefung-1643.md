---
spec_file: docs/specs/fast/spawn-gate-nachpruefung-1643.md
spec_sha256: f55752086fda4f4c2bc5ece1585a01ed31ce9cbd93116531b23d7cc7b3b6993d
spec_frozen_sha256: 0e3f33f85638208977bf00b9f3664fcaf9df3516d9de3d22122800fa1a89eb7a
---

# PO-Briefing: spawn-gate-nachpruefung-1643

- **Spec:** docs/specs/fast/spawn-gate-nachpruefung-1643.md
- **Issue:** #1643
- **Erstellt:** 2026-12-26

## Was gebaut wird

Nach einem VERIFIED mit fälliger Nachprüfung darf genau eine weitere Gegenprüfung starten, auch wenn früher dreimal BROKEN kam.

## Sichtbare Änderung

- **Heute:** Nach drei BROKEN und letztem VERIFIED bleibt eine fällige Nachprüfung gesperrt; nur dein Override hilft.
- **Danach:** Nach einem Merge mit main startet die Nachprüfung einmal ohne Override, danach gilt wieder die Sperre.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Eine Gegenprüfung nach BROKEN x4, VERIFIED und Merge startet ohne Override, und die Sperre greift danach wieder.

## Wie geprüft wird

Automatische Tests belegen Erlauben und Sperren in fünf Verlaufsfällen; das echte Verhalten im Fremdprojekt prüfen sie nicht.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
