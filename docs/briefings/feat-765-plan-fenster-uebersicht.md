---
spec_file: docs/specs/fast/feat-765-plan-fenster-uebersicht.md
spec_sha256: 6facbd1398a3d278e667fd738ab6d73eacaa4312e3bf5325feef94cec3e51558
spec_frozen_sha256: 50100f2cd15bfa29e9af9cbcf88625ab88bce1eaa0e3a084d545c5a0bc2e3ac0
---

# PO-Briefing: feat-765-plan-fenster-uebersicht

- **Spec:** docs/specs/fast/feat-765-plan-fenster-uebersicht.md
- **Issue:** #765
- **Erstellt:** 2026-12-06

## Was gebaut wird

Eine steuernde Sitzung ohne eigenen Workflow zeigt rechts automatisch eine Übersicht aller Aufgaben mit Rechner, Zustand und Phase.

## Definition of Done

Mit einem Auftrag öffnet sich rechts selbständig die Übersicht: laufende Aufgaben (Server und iMac), erledigte und offene ohne Sitzung, auch nach Neustart.

## Wie geprüft wird

Automatische Tests mit Attrappen prüfen Anzeige, Fensteröffnung, Wiederverwendung und Ausfall eines Rechners; die echte iMac-Verbindung wird nicht live getestet.

## Kritische Anmerkungen

- Zusatz: Eine neue Aufgabe im Auftrag öffnet das Fenster sofort; das hat niemand verlangt, ist aber harmlos.
- Neustart wird nur als "Fenster wird wiederverwendet, nicht verdoppelt" getestet, nicht mit echtem Neustart.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
