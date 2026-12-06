---
spec_file: docs/specs/feat-742-fast-track-standard.md
spec_sha256: 31f3eabe0ab10e341111ba94bfa77772cad088a20b1c9d12fe86d385a7d6d13d
spec_frozen_sha256: 047d906e2a68c1aa887dcb27f052da5f42e2cd40d23382ff9aa420d49a41200f
---

# PO-Briefing: feat-742-fast-track-standard

- **Spec:** docs/specs/feat-742-fast-track-standard.md
- **Issue:** #742
- **Erstellt:** 2026-12-06

## Was gebaut wird

Aufgaben laufen standardmäßig im Fast Track, und die Abschlussprüfung startet nur noch einen statt vier Prüfer.

## Definition of Done

Eine Aufgabe ohne Datenverlust-, Sicherheits- oder Kundenrisiko wird als Fast Track eingestuft, nur ein Prüfer startet, und Projekte mit alter Einstellung arbeiten unverändert.

## Wie geprüft wird

Automatische Tests prüfen Befehlstexte und Einstellungen; ob die Einstufung im Alltag richtig getroffen wird, beweisen sie nicht.

## Kritische Anmerkungen

- Token-Vorher/Nachher ist nur Dokumentation ohne Test; belastbar erst mit Issue #741, ein Einzelwert ist nur Hinweis.
- Einstufung bleibt Modell-Anweisung ohne technische Sperre; Absicherung ist "im Zweifel Ja" bei den Risikofragen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
