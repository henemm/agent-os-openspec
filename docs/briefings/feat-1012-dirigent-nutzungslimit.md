---
spec_file: docs/specs/fast/dirigent-nutzungslimit-1012.md
spec_sha256: 34af0ddc8c3dee4973704bcd710041d2b445040e0dfbad6a124e3a60fbd35e8a
spec_frozen_sha256: 08925c79dea54814218c0fa4ace41972bfaa672363f71a9a459ffb2dfd18fa59
---

# PO-Briefing: feat-1012-dirigent-nutzungslimit

- **Spec:** docs/specs/fast/dirigent-nutzungslimit-1012.md
- **Issue:** #1012
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Dienst erkennt das Nutzungslimit, hält auf dem betroffenen Rechner still, zeigt die Pause einmal und setzt Sitzungen danach selbst fort.

## Definition of Done

Die Lage zeigt die Pause einmal je Rechner, und laut Dienstprotokoll arbeitet eine pausierte Sitzung nach der Rücksetzzeit ohne Zutun weiter.

## Wie geprüft wird

Automatische Tests über mehrere simulierte Dienstläufe belegen Erkennen, Stillhalten, Anzeige und Fortsetzen; das echte Verhalten zeigt erst das Dienstprotokoll.

## Kritische Anmerkungen

- Die Sperre gilt je Rechner, nicht je Konto; ein zweiter Rechner mit gleichem Konto läuft weiter, bis er selbst die Meldung sieht.
- Der Test der Lage-Anzeige liegt im anderen Repo und steht nicht im Test Plan dieser Spec.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
