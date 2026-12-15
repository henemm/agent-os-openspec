---
spec_file: docs/specs/fast/dirigent-cron-rechner-panes.md
spec_sha256: aa1138a163531fb14f5c8c089f10817eb4b2b9d5d966c25eec2ce5e6279e3f6c
spec_frozen_sha256: 1ca9a7a7e6a5a3e70b638a6bfaeb575e7f0244f87b16f9d3ca828677e0e9ff1a
---

# PO-Briefing: dirigent-cron-rechner-panes

- **Spec:** docs/specs/fast/dirigent-cron-rechner-panes.md
- **Issue:** #943
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dirigent erkennt Stillstand auch auf dem iMac und schliesst mit „starten“ geöffnete Bereiche ohne Claude-Agent im nächsten Takt.

## Definition of Done

Neue und bestehende Dirigent-Tests sind grün, und die veröffentlichte Version meldet iMac-Stillstand und räumt gestartete leere Bereiche ab.

## Wie geprüft wird

Automatische Tests mit nachgestellten Rechnern und Bereichen weisen Rechnerliste, Merken, Schliessen und Aufräumen nach, nicht aber den Echtlauf unter Cron.

## Kritische Anmerkungen

- Kein Test belegt, dass 15 Minuten iMac-Stillstand wirklich als Störung gemeldet werden; geprüft wird nur die Rechnerliste.
- Der Echtlauf mit einer PO-Frage (Soll 1) bleibt Nachweis nach Auslieferung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
