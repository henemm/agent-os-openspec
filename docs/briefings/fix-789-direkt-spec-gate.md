---
spec_file: docs/specs/fast/fix-789-direkt-spec-gate.md
spec_sha256: cf03b08624dc764535a42d84c5ab5e5a1cf667abc425bf95500b55e9f32acf50
spec_frozen_sha256: cd64cb3d442ca051a7321b2f6314340be6235cb68d1b453f0d5541cfb05ed70a
---

# PO-Briefing: fix-789-direkt-spec-gate

- **Spec:** docs/specs/fast/fix-789-direkt-spec-gate.md
- **Issue:** #789
- **Erstellt:** 2026-12-08

## Was gebaut wird

Kleine Aufgaben auf dem Direkt-Weg kommen beim Ausliefern ohne Handgriff durch die automatische Spec-Prüfung.

## Definition of Done

Eine Direkt-Aufgabe mit Codeänderung wird ausgeliefert, und die automatische Prüfung bleibt grün, ohne dass jemand nachhilft.

## Wie geprüft wird

Tests zeigen, dass der Vermerk nur bei Direkt-Aufgaben gesetzt, nie doppelt angelegt und vom Prüfer erkannt wird; ein echter Auslieferungslauf wird nicht getestet.

## Kritische Anmerkungen

- Der Vermerk entsteht nur beim Ausliefern über das übliche Auslieferungswerkzeug; andere Wege bleiben weiterhin rot.
- Die Spec ordnet den fünf Kriterien keine einzelnen Tests ausdrücklich zu, nennt aber eine eigene Testdatei.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
