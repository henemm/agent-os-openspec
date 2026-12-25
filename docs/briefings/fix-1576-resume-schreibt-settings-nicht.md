---
spec_file: docs/specs/fast/resume-schreibt-settings-nicht.md
spec_sha256: ef66374ecb19801ba46fdaee13b8b3d47c563066c2e3cd8439fdc952d87ec6cd
spec_frozen_sha256: a77f980d088b62731de66ecfcecde6ed7239bc3279a1babd6712c491ab1aa6d7
---

# PO-Briefing: fix-1576-resume-schreibt-settings-nicht

- **Spec:** docs/specs/fast/resume-schreibt-settings-nicht.md
- **Issue:** #1576
- **Erstellt:** 2026-12-25

## Was gebaut wird

Fortsetzen im Hauptordner verändert eine versionierte Einstellungsdatei nicht mehr, sodass die automatische Auslieferung nicht wartet.

## Definition of Done

Fortsetzen im Hauptordner mit versionierter Einstellungsdatei lässt den Git-Status leer, Entfernen stellt den Inhalt bytegenau wieder her, die Version ist veröffentlicht.

## Wie geprüft wird

Fünf automatische Tests, je einer pro Kriterium, im Testprojekt; sie beweisen nicht den Echtlauf in henemm-infra.

## Kritische Anmerkungen

- Bytegenau gilt nur für Dateien im Format des Schreibers; von Hand anders eingerückte Dateien werden neu formatiert (Tech-Lead-Entscheidung, Randfall).
- Geprüft wird der Befehl zum Wechseln, nicht ausdrücklich das Fortsetzen selbst; dieses nutzt laut Spec denselben Weg.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
