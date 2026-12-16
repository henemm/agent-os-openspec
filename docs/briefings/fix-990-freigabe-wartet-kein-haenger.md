---
spec_file: docs/specs/fast/fix-990-freigabe-wartet-kein-haenger.md
spec_sha256: 64a01c6c4e5424c2af235d5ab291373813b1421308f2ad8f3d58b2bf4b4de710
spec_frozen_sha256: d60108cd8331d77100232cd70ef7ee7c136ccbbb2ec51e018841417a1890865c
---

# PO-Briefing: fix-990-freigabe-wartet-kein-haenger

- **Spec:** docs/specs/fast/fix-990-freigabe-wartet-kein-haenger.md
- **Issue:** #990
- **Erstellt:** 2026-12-16

## Was gebaut wird

Sitzungen, die auf deine Antwort warten, erscheinen unter „wartet auf dich“ statt als Hänger.

## Definition of Done

Eine auf Freigabe wartende Sitzung steht unter „wartet auf dich“, ohne Hänger-Meldung, Anstoß oder Fragesitzung.

## Wie geprüft wird

Automatische Tests prüfen die Einordnung mit nachgestellten Sitzungsdaten, nicht an einer echten wartenden Sitzung.

## Kritische Anmerkungen

- Breiter als verlangt: Auch ruhende Sitzungen mit anderen offenen Fragen an dich gelten als wartend.
- Folge: Hängt eine solche Sitzung wirklich, kommt keine Hänger-Meldung; sie steht nur unter „wartet auf dich“.

## Freigabe-Frage

Sollen neben Freigaben auch andere Fragen an dich als Warten gelten, obwohl dadurch echte Hänger unentdeckt bleiben können?

## Ampel

Ampel: rot
