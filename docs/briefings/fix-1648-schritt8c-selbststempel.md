---
spec_file: docs/specs/qa-gate-selbstregistrierung-1648.md
spec_sha256: a070714976cf7e6ebc21e9f9fbd1ea877dda0f3f04c09fd139dfca5fcafc8f3a
spec_frozen_sha256: 02da8b994a5a9bfcf0a1d7bb5cbd550ac225e0f6f8b02287302a5377db414b98
---

# PO-Briefing: fix-1648-schritt8c-selbststempel

- **Spec:** docs/specs/qa-gate-selbstregistrierung-1648.md
- **Issue:** #1648
- **Erstellt:** 2026-12-26

## Was gebaut wird

Nach bestandener Gegenprüfung registriert das Prüftool das Protokoll selbst, sodass die Hauptsitzung im Auto-Modus nicht mehr gesperrt wird.

## Definition of Done

Nach dem Prüflauf ist das Protokoll ohne weiteren Befehl der Hauptsitzung registriert, und die Anleitung verlangt keinen Selbststempel mehr.

## Wie geprüft wird

Automatische Tests belegen Registrierung, Wiederholung und Ablehnung ungültiger Protokolle sowie die Anleitung; ob der Auto-Modus wirklich nicht mehr sperrt, prüft kein Test.

## Kritische Anmerkungen

- Kein Test simuliert die Auto-Modus-Sperre; der Praxisnachweis, dass die Sitzung nicht mehr hängt, bleibt manuell.
- Gültigkeitsregeln bleiben unverändert, wie verlangt; nur die Zuständigkeit für die Registrierung wandert zum Prüftool.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
