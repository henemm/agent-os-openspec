---
spec_file: docs/specs/feat-759-session-modell.md
spec_sha256: 739170a27f8ad52c4f35ca5fcfe6cd879a3ef06fe7e93be74d38ad90c51b8a9f
spec_frozen_sha256: bd3012904eeb56c4d0718389883dd750cfec1ffe021857b3b4ea333addaf77a5
---

# PO-Briefing: feat-759-session-modell

- **Spec:** docs/specs/feat-759-session-modell.md
- **Issue:** #759
- **Erstellt:** 2026-12-06

## Was gebaut wird

Folgesitzungen nach der Übergabe starten mit einem einstellbaren Modell, etwa Sonnet, und der Token-Report zeigt das Modell.

## Definition of Done

Mit Einstellung startet die Folgesitzung im gewählten Modell, ohne oder bei ungültigem Eintrag wie bisher, und der Report zeigt Tokens je Modell.

## Wie geprüft wird

Automatische Tests mit Attrappe des Sitzungsstarters belegen alle Kriterien; ein echter Start mit herdr ist nicht getestet.

## Kritische Anmerkungen

- Sonnet ist nur aktiv, wenn die Einstellung gesetzt wird; ohne Eintrag läuft weiter das Standardmodell.
- Tippfehler im Modellnamen verhindert den Sitzungsstart; nur die Schreibweise wird geprüft, Kurznamen sind empfohlen.
- Zusatz: größeres Modell für Analyse und Spec bei voller Prozess-Stufe.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
