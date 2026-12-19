---
spec_file: docs/specs/feat-1264-cockpit-projektgruppen.md
spec_sha256: 01c160d19db4a4c198d8c9ca25dc664d1aa34c672382f861cfab2d6ba9ce0ac8
spec_frozen_sha256: f018e15307e6d4e39918a3ec723cf6c47ae1239458d040a1db678365525eef85
---

# PO-Briefing: cockpit-projektgruppen

- **Spec:** docs/specs/feat-1264-cockpit-projektgruppen.md
- **Issue:** #1264
- **Erstellt:** 2026-12-19

## Was gebaut wird

Das Cockpit zeigt jedes Projekt als eine Zeile mit Sitzungen, Vorhaben und Fortschritt, auch bei abweichenden Namen.

## Definition of Done

Im echten Cockpit steht jedes Projekt genau einmal, flash-u_ontologie ohne den alten playground-Namen, mit Sitzungen und Fortschritt in derselben Zeile.

## Wie geprüft wird

Automatische Tests belegen jede Anforderung einschliesslich Aufschlagen und Ziel-Merker; das echte Zusammenspiel auf dem Rechner prüft nur die manuelle Abnahme.

## Kritische Anmerkungen

- Git-Erkennung gilt nur für Repos des Besitzers henemm; andere fallen auf Namensvergleich zurück.
- Echte Rechner-Zuordnung ist nur manuell abgenommen, nicht automatisch getestet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
