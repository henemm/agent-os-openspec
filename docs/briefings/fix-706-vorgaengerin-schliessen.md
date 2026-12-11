---
spec_file: docs/specs/fast/fix-706-vorgaengerin-schliessen.md
spec_sha256: 8ca983f71f1c0e7c2a18c71f9732f8ffaae760f7de83d3330f76c8a606c6d356
spec_frozen_sha256: eb92a6036fe234da333937d60ac28c0b97ea419bafecd6d8cb83ea9c04133773
---

# PO-Briefing: fix-706-vorgaengerin-schliessen

- **Spec:** docs/specs/fast/fix-706-vorgaengerin-schliessen.md
- **Issue:** #706
- **Erstellt:** 2026-12-11

## Was gebaut wird

Jede neue Sitzung bekommt als Pflichtschritt 1 den Auftrag, die übergebende Sitzung zu schließen und zu prüfen.

## Definition of Done

Nach einer Übergabe ist die alte Sitzung weg, auch bei letzter Marke ❗ oder anfangs laufender Arbeit; arbeitende oder fragende Sitzungen bleiben unberührt.

## Wie geprüft wird

Automatische Tests decken die Protokollfälle ab; die echte Übergabe auf anderem Rechner wird nur manuell abgenommen.

## Kritische Anmerkungen

- Zusatz: neuer Unterbefehl zum Schließen und bis zu 12 Stunden Dauerbeobachtung; ein Beobachter läuft entsprechend lange.
- Issue-Fehler 2 (zweite Übergabe) wird nicht geändert, da schon behoben und getestet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
