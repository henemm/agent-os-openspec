---
spec_file: docs/specs/feat-444-ci-nachweis.md
spec_sha256: b926e96080ce3c824286ccbf46d4a006ecadfc53a88c1011a722de6be642aa05
spec_frozen_sha256: e79d3c7a319d56bac879c029916300410bba05fd5704915b41064b72704dffd4
---

# PO-Briefing: feat-444-ci-nachweis

- **Spec:** docs/specs/feat-444-ci-nachweis.md
- **Issue:** #444
- **Erstellt:** 2026-12-05

## Was gebaut wird

Tickets mit Nachweis nur aus der CI kommen ohne zweimal "override" bis zum Merge und zum Abschluss.

## Definition of Done

Ein CI-Nachweis-Ticket läuft ohne override bis zum Merge, ein Nachweis nach dem Merge hält nur den Abschluss auf, Version 4.33.0 ist veröffentlicht.

## Wie geprüft wird

Automatische Tests belegen jede Anforderung, einschliesslich Gate-Verhalten auf Ticket-Zweigen und in der CI; ein echter CI-Lauf wird nicht nachgestellt.

## Kritische Anmerkungen

- Zusatz zum Ticket: ein lokaler Merge-Schutz ohne Freigabe-Urteil. Er schliesst die durch die Lockerung entstehende Lücke.
- Bewusst offen: Direktes Hochladen auf main bleibt ungesperrt, Folge-Ticket vorgesehen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
