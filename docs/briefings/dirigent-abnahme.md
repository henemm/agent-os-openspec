---
spec_file: docs/specs/feat-1152-dirigent-abnahme.md
spec_sha256: 1e7c53ae6dd48038c6a8c078bb5273c5819b5221373c119ffdd022445e648f23
spec_frozen_sha256: f5020bfc5174d52e07dba3ecaa6e9ad57e112fb4f34cedcb35325013087786d2
---

# PO-Briefing: dirigent-abnahme

- **Spec:** docs/specs/feat-1152-dirigent-abnahme.md
- **Issue:** #1152
- **Erstellt:** 2026-12-18

## Was gebaut wird

Nach jeder geschlossenen Aufgabe prüft eine frische Sitzung das Ziel; bei Misserfolg wird einmal wieder geöffnet, danach entscheidet der PO.

## Definition of Done

Ein Probelauf zeigt erreicht, erstes und zweites „nicht erreicht“, Schließen durch den PO und Zurückstellung korrekt behandelt; Tests grün, Version veröffentlicht.

## Wie geprüft wird

Automatische Tests mit Ersatz-Sitzungen und Ersatz-GitHub decken jedes Abnahmekriterium ab; echte Issues und echtes GitHub werden dabei nicht berührt.

## Kritische Anmerkungen

- Epic-Prüfung und Vorstellung (#1188) sowie Wartezeitpunkt (#1189) fehlen vorerst; das Epic endet weiter ohne Abschlussprüfung.
- Zusätzlich eingebaut: Freigabe alter Registrierungen vor dem Wiederöffnen, technisch nötig und in der Spec begründet.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
