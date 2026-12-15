---
spec_file: docs/specs/footer-erledigt-restfehler.md
spec_sha256: 16d96e208c8159702c870be8a8c839f0949455e3ae489a0a508c2edce2489d1e
spec_frozen_sha256: 5b89759fe9225ebb5346dd9303f9e6f15a06747ab738e86bf7839beafe760f6c
---

# PO-Briefing: footer-erledigt-restfehler

- **Spec:** docs/specs/footer-erledigt-restfehler.md
- **Issue:** #948
- **Erstellt:** 2026-12-15

## Was gebaut wird

Wird vor Phase 8 „Erledigt“ gemeldet, nennt die Beanstandung im Auto-Modus dieselbe Korrekturzeile wie der Endstand-Befehl.

## Definition of Done

In Phase 3, 6 und 7 zeigt die Beanstandung im Auto-Modus die ⏳-Zeile des Endstand-Befehls, und der Regressionslauf ist grün.

## Wie geprüft wird

Automatische Tests vergleichen die Meldung mit der echten Ausgabe des Endstand-Befehls und prüfen Phase 8, Archiv und Schleifenschutz; Phasen 1, 2, 4, 5 nicht einzeln.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
