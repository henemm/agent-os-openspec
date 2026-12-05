---
spec_file: docs/specs/fix-437-allowlist-haertung.md
spec_sha256: 46d799a42f3b38553473a482e9d25fb771a6403fe34805ded497ce633ddaed5d
spec_frozen_sha256: 13cb53c8dd5efa64d2a93142543fe49283dd8e952f5c00f72e8873d5cf47853e
---

# PO-Briefing: fix-437-allowlist-haertung

- **Spec:** docs/specs/fix-437-allowlist-haertung.md
- **Issue:** #437
- **Erstellt:** 2026-12-05

## Was gebaut wird

Dateien über einen Symlink-Umweg oder mit ".gitignore" mitten im Namen gelten nicht mehr fälschlich als ohne Prüfung bearbeitbar.

## Definition of Done

Code-Änderungen über relative Symlink-Pfade werden genauso geprüft wie über absolute Pfade, und nur echte .gitignore-Dateien bleiben frei.

## Wie geprüft wird

Automatische Tests belegen beide Fälle, die Sperre im Gate und die bestehenden Regeln; reale Claude-Code-Sitzungen werden nicht nachgestellt.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
