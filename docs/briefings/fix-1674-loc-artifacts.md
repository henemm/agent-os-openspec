---
spec_file: docs/specs/fast/fix-1674-loc-artifacts.md
spec_sha256: b04da91126822109232b36a3942d7b980bb66cb4f4dbdbcd205963f5ae13bd3c
spec_frozen_sha256: 9bed1abe83b659ddb113a137c81332d9fbb4c7bcc2025a691a419a564c707c3c
---

# PO-Briefing: fix-1674-loc-artifacts

- **Spec:** docs/specs/fast/fix-1674-loc-artifacts.md
- **Issue:** #1674
- **Erstellt:** 2026-12-26

## Was gebaut wird

Die Zeilengrenze zählt Workflow-Nachweise und Architektur-Entscheidungen nicht mehr als App-Code, damit Sitzungen nicht zu Unrecht stehen bleiben.

## Sichtbare Änderung

- **Heute:** Nachweise unter dem Nachweis-Ordner und Architektur-Entscheidungen zählen zur 250-Zeilen-Grenze (Beispiel: 474/250 bei rund 305 Zeilen Code).
- **Danach:** Diese beiden Ordner zählen nicht mehr; 300 Zeilen Code neben Nachweisen blockt weiter mit 301/250.
- **Was wegfällt oder schlechter wird:** Nichts. Übrige Doku zählt weiter; Abschalten per Einstellung bleibt möglich.

## Definition of Done

Nachweise und Architektur-Entscheidungen erhöhen die Zeilenzählung nicht mehr, App-Code und übrige Doku zählen wie bisher, und alle Tests laufen grün.

## Wie geprüft wird

Automatische Tests prüfen alle fünf Kriterien einschliesslich Gegenproben; nicht geprüft wird ein Lauf in einem echten Fremdprojekt.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
