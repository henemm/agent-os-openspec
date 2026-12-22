---
spec_file: docs/specs/fast/ship-nacheinander-1426.md
spec_sha256: a6827308d30db4aab0fa28e4d91e15fd465613edd567e73cebebe70c10c4da07
spec_frozen_sha256: 54b93259343d1d1410f95dfb4411232cc9eed890d89718e75e7d9cb9626bc963
---

# PO-Briefing: ship-nacheinander

- **Spec:** docs/specs/fast/ship-nacheinander-1426.md
- **Issue:** #1426
- **Erstellt:** 2026-12-22

## Was gebaut wird

Vor jeder Auslieferung wird der Änderungszweig auf den neuesten Stand gebracht und neu getestet, damit die Veröffentlichung nicht ausbleibt.

## Sichtbare Änderung

- **Heute:** Die Auslieferung führt sofort nach grüner Prüfung zusammen, auch wenn die Hauptlinie inzwischen weitergewandert ist.
- **Danach:** Liegt der Zweig zurück, wird er nachgezogen und die Prüfung läuft erneut; erst dann wird ausgeliefert. Die Ausgabe zeigt „UPDATED=1".
- **Was wegfällt oder schlechter wird:** Nichts weggenommen; Auslieferungen dauern bei nachgezogenem Zweig länger, und bei Konflikt oder nach drei Runden bleibt die Auslieferung aus.

## Definition of Done

Neue Tests sind grün, der Branch-Schutz verlangt aktuellen Stand, und der nächste Hilfszweig-Lauf zeigt „SCOPE=short".

## Wie geprüft wird

Tests mit Attrappen weisen das Nachziehen-Verhalten nach; Branch-Schutz und Hilfszweig-Lauf werden nur im Betrieb geprüft.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test; nur AC-7 wird bewusst im Betrieb belegt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
