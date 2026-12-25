---
spec_file: docs/specs/fast/sync-main-setup-reste-1627.md
spec_sha256: 100951ec39ea17300eda6ca7997fdfea777cdf9d024ea9c0766ea0d2894cf194
spec_frozen_sha256: 6533980e183931535ba772be2c29b0724e16fc49fa4f1d91b0cf54fe8ace6ae5
---

# PO-Briefing: sync-main-setup-reste-1627

- **Spec:** docs/specs/fast/sync-main-setup-reste-1627.md
- **Issue:** #1627
- **Erstellt:** 2026-12-25

## Was gebaut wird

Der Befehl sync-main sichert alte Setup-Reste unter .claude/ als Patch und zieht den Hauptordner dann auf den neuesten Stand.

## Sichtbare Änderung

- **Heute:** Weicht eine versionierte Datei unter .claude/ ab, bleibt der Hauptordner dauerhaft stehen und sync-main meldet ungespeicherte Änderungen.
- **Danach:** Liegen alle Abweichungen nur unter .claude/, wird ein Patch gespeichert, diese Dateien werden zurückgesetzt und der Ordner wird nachgezogen. Die Meldung nennt Patch-Pfad und Dateien.
- **Was wegfällt oder schlechter wird:** Nichts. Änderungen außerhalb .claude/ führen weiter zum Abbruch ohne Eingriff, das automatische Nachziehen bleibt unverändert.

## Definition of Done

Ein Hauptordner mit nur Setup-Resten steht nach sync-main auf dem neuesten Stand, der Patch liegt gesichert, das Ticket ist geschlossen.

## Wie geprüft wird

Neue Tests in Wegwerf-Repos belegen alle vier Fälle samt Rückspielen bei Fehlschlag; die echte Arbeitskopie wird nicht getestet.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
