---
spec_file: docs/specs/fast/dirigent-belegung-891.md
spec_sha256: 720fc2dc9604ca8ed23bd5968b00e3998d22c9d5e003b874d14e3d1495c82a14
spec_frozen_sha256: a3130a4ff497a345db193baf9d313aba2eb41e0c5dfd76f5e58db90c184a6fc1
---

# PO-Briefing: fix-891-dirigent-belegung

- **Spec:** docs/specs/fast/dirigent-belegung-891.md
- **Issue:** #891
- **Erstellt:** 2026-12-14

## Was gebaut wird

Der Dirigent zählt weder seine eigene Sitzung noch fertige Sitzungen als belegten Platz und schreibt nicht mehr in den Plugin-Cache.

## Definition of Done

Alle fünf Kriterien sind erfüllt, Tests und CI laufen grün, die Version ist veröffentlicht, und das Issue enthält einen Beleg-Kommentar.

## Wie geprüft wird

Je Kriterium ein automatischer Test; nicht nachgewiesen wird, dass im echten Server-Lauf nach dem Fix tatsächlich sofort wieder gestartet wird.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
