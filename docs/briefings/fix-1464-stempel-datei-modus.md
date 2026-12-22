---
spec_file: docs/specs/fast/fix-1464-stempel-datei-modus.md
spec_sha256: 5bb0506d142c32f87ca4738dad10b3f7b7cd7771eb3b031d81627b2cba155f38
spec_frozen_sha256: 40c2171d64b45fd0d58e4ea878914571458f5c8d6e71eafa7ae07f9b3808b93f
---

# PO-Briefing: fix-1464-stempel-datei-modus

- **Spec:** docs/specs/fast/fix-1464-stempel-datei-modus.md
- **Issue:** #1464
- **Erstellt:** 2026-12-22

## Was gebaut wird

Ein Prüfstempel aus vorhandener Testausgabe gilt auch in der Abschlussprüfung, sodass kein zweiter 14-Minuten-Gesamtlauf nötig ist.

## Sichtbare Änderung

- **Heute:** Die Abschlussprüfung meldet einen Datei-Stempel als veraltet und verlangt einen neuen Gesamtlauf.
- **Danach:** Passt die Testausgabe zum aktuellen Code, meldet die Prüfung „ok" und spart die 14 Minuten. Wurde der Code seither geändert, bleibt es „veraltet".
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Die Abschlussprüfung akzeptiert einen passenden Datei-Stempel ohne Neulauf, die Version ist veröffentlicht, #1464 geschlossen und #1456 kommentiert.

## Wie geprüft wird

Automatische Tests belegen alle fünf Kriterien; ob der echte Ablauf in einer Sitzung 14 Minuten spart, wird nicht gemessen.

## Kritische Anmerkungen

- #1456 wird nicht gelöst, nur im Issue als Projekt-Konfigurationsthema abgegrenzt; das Problem bleibt dort bestehen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
