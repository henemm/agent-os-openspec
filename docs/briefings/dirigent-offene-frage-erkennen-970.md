---
spec_file: docs/specs/fast/fix-970-offene-frage-erkennen.md
spec_sha256: 3a590532844c078d5e9d86c7d25757d58b3732e708a7ff976d2c75bf9f77fc8d
spec_frozen_sha256: d6fefdb997df299724ce89d26d8597ba35d4f1f14e3991b3ea48c91458f151bb
---

# PO-Briefing: dirigent-offene-frage-erkennen-970

- **Spec:** docs/specs/fast/fix-970-offene-frage-erkennen.md
- **Issue:** #970
- **Erstellt:** 2026-12-16

## Was gebaut wird

Deine offene Frage bleibt trotz nachträglicher Systemhinweise erkannt, und die wartende Sitzung bleibt offen.

## Definition of Done

Eine Sitzung mit offener Frage und mehrfachen Systemhinweisen bleibt über 30 Minuten offen; beantwortete werden weiterhin geschlossen.

## Wie geprüft wird

Nachgestellte Bildschirme prüfen Erkennen, Behalten und Vergessen der Frage, nicht eine echte wartende Sitzung.

## Kritische Anmerkungen

- Tippst du einen Befehl ausser Nachladen, gilt die Frage als beantwortet, auch ohne Antwort.
- Nachweis nach Auslieferung prüft nur das Erkennen; die letzte Abnahme scheiterte im Betrieb.
- Bleibt eine Antwort unbemerkt, könnte „wartet auf dich“ fälschlich stehenbleiben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
