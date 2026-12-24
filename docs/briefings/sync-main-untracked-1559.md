---
spec_file: docs/specs/fast/sync-main-untracked-1559.md
spec_sha256: bb1b8214c856e410f4c24889e7b813763d48f23d68f59aa4e9d15cdd403ca3d5
spec_frozen_sha256: df06e6baa8eadedd05989977902a7231c1d39b1ac83d373a26da4b81eef6debd
---

# PO-Briefing: sync-main-untracked-1559

- **Spec:** docs/specs/fast/sync-main-untracked-1559.md
- **Issue:** #1559
- **Erstellt:** 2026-12-24

## Was gebaut wird

Der Befehl zum Zurückholen des Hauptordners sichert mit der Sicherungs-Option auch abweichende, nicht versionierte Dateien und kommt dann auf main.

## Sichtbare Änderung

- **Heute:** Liegt im Hauptordner eine nicht versionierte Datei, die in main anders aussieht, bleibt der Ordner trotz Sicherungs-Option auf dem alten Zweig.
- **Danach:** Mit der Option wandert die Datei in den Reste-Ordner, der Hauptordner steht auf main, die Meldung nennt jede Datei einzeln.
- **Was wegfällt oder schlechter wird:** Nichts. Ohne Option bleibt alles wie bisher, gelöscht wird nie.

## Definition of Done

Der Hauptordner am iMac steht nach dem Befehl sauber auf main, die abweichende Datei liegt gesichert im Reste-Ordner.

## Wie geprüft wird

Tests mit Wegwerf-Repos belegen vier Fälle; der echte iMac-Fall wird erst nach der Veröffentlichung von Hand nachgewiesen.

## Kritische Anmerkungen

- Der Echtbeleg am iMac (AC-5) hat keinen automatischen Test und folgt erst nach dem Release.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
