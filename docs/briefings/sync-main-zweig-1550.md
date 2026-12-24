---
spec_file: docs/specs/fast/sync-main-zweig-1550.md
spec_sha256: 6f66c96a8151165057f7cba2779c8da29fb411a13cfb79af99552def421957a2
spec_frozen_sha256: 4cade2fe8906bf4d24c9d10be7b453c8bebe27221fd934d3744e858129bc055b
---

# PO-Briefing: sync-main-zweig-1550

- **Spec:** docs/specs/fast/sync-main-zweig-1550.md
- **Issue:** #1550
- **Erstellt:** 2026-12-24

## Was gebaut wird

Der Befehl `sync-main` holt den iMac-Hauptordner selbst vom veralteten Arbeitsstand zurück auf den aktuellen Hauptstand.

## Sichtbare Änderung

- **Heute:** Steht der Hauptordner auf einem alten, schon ausgelieferten Arbeitsstand, meldet `sync-main` nur den Grund und ändert nichts. Von Hand kommt man nicht heraus.
- **Danach:** `sync-main` wechselt zurück auf den Hauptstand und legt gleichwertige Reste in einen Sicherungsordner. Weicht eine Datei ab, bleibt alles unberührt und der Pfad wird genannt. Nur mit `sync-main --abweichende-sichern` werden auch abweichende Dateien gesichert, einzeln gemeldet.
- **Was wegfällt oder schlechter wird:** Nichts. Es wird nie gelöscht, nur verschoben.

## Definition of Done

Der iMac-Hauptordner steht nach `sync-main` sauber auf dem Hauptstand, die Reste liegen gesichert daneben, und #1550 sowie #1034 sind geschlossen.

## Wie geprüft wird

Tests mit Wegwerf-Ordnern belegen alle Fälle; der echte iMac-Ordner wird erst nach der Auslieferung von Hand nachgewiesen.

## Kritische Anmerkungen

- Der Echtbeleg am iMac (AC-4) hat keinen automatischen Test und folgt erst nach Auslieferung.
- Die Definition of Done in der Spec nennt die neue Option (AC-6, AC-7) nicht ausdrücklich, die Tests decken sie aber ab.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
