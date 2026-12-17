---
spec_file: docs/specs/fast/fix-1146-wartende-sitzung.md
spec_sha256: e33862ec849006dc2954c2ce0cc4b767c8757a4236ff9a4142e16b9fa4aa8dbd
spec_frozen_sha256: 2802285f831bc2cb3dd467563d7ee64ccfd8495c0fe474a389093e9ac062f2c6
---

# PO-Briefing: fix-1146-wartende-sitzung-kein-fehlstart

- **Spec:** docs/specs/fast/fix-1146-wartende-sitzung.md
- **Issue:** #1146
- **Erstellt:** 2026-12-17

## Was gebaut wird

Der Dirigent erkennt mehr offene Voraussetzungen und schliesst im Hintergrund wartende Sitzungen nicht mehr.

## Definition of Done

Teile mit „Voraussetzung: #N“ starten erst nach deren Abschluss; im Hintergrund wartende Sitzungen bleiben offen und ungesperrt.

## Wie geprüft wird

Automatische Tests sollen alle sieben Kriterien belegen; eine Abnahme im echten Betrieb ist nicht vorgesehen.

## Kritische Anmerkungen

- Wartet eine Sitzung ohne laufenden Hintergrundbefehl, wird sie trotz geleisteter Arbeit weiterhin als Fehlstart geschlossen.
- Jeder Hintergrundbefehl schont, auch ein hängender; solange er läuft, zählt nie ein Fehlstart.
- Voraussetzungen nur als Überschrift werden weiter übersehen; die Startsperre ist nur für Epic-Teile und Kettenaufträge zugesichert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
