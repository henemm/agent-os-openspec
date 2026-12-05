---
spec_file: docs/specs/feat-444-ci-nachweis.md
spec_sha256: 7165d77d2604cac4203fe4e3793e4ce900260174a3b4d8d42ac943bc8095ca2e
spec_frozen_sha256: da09b845d4815759aa39cb1c2c083fb24f1a86c42a6c77d359222cb68b5c70c0
---

# PO-Briefing: feat-444-ci-nachweis

- **Spec:** docs/specs/feat-444-ci-nachweis.md
- **Issue:** #444
- **Erstellt:** 2026-12-05

## Was gebaut wird

Tickets mit reinem CI-Nachweis laufen ohne Sondererlaubnis bis zum Merge; Nachweise nach dem Merge halten nur den Abschluss auf.

## Definition of Done

Ein CI-only-Ticket erreicht den Merge ohne override, ein Merge ohne Prüfergebnis bleibt lokal gesperrt, und der Abschluss wartet auf nachgelagerte Nachweise.

## Wie geprüft wird

Automatische Tests mit echtem Git-Arbeitsverzeichnis decken alle 28 Anforderungen ab; sie prüfen nicht den Einsatz in fremden Projekten.

## Kritische Anmerkungen

- Zusatz: lokale Merge-Sperre ohne Prüfergebnis, im Ticket nicht verlangt, wirkt in allen Projekten; schließt die durch den Commit entstehende Lücke.
- Direktes Pushen auf main bleibt ungesperrt; die GitHub-Pflichtprüfung ist als Folge-Ticket ausgelagert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
