---
spec_file: docs/specs/fix-516-worktree-grenze.md
spec_sha256: 3b67b51177b6a905b5f2d222c93497cdfe732505c09cc6d03d5b99e70b4b3c60
spec_frozen_sha256: 81963cedf9e484469bd98a562e30aebcb66fe4202155d382055d7ac61bbbd32f
---

# PO-Briefing: fix-516-worktree-grenze

- **Spec:** docs/specs/fix-516-worktree-grenze.md
- **Issue:** #516
- **Erstellt:** 2026-12-02

## Was gebaut wird

Eine Arbeitssitzung kann keine Prüfbelege mehr aus dem Arbeitsbereich einer anderen Sitzung als eigene Nachweise registrieren.

## Definition of Done

Belege aus fremden Arbeitsbereichen werden abgelehnt, eigene und Hauptordner-Belege funktionieren weiter, und alle bestehenden Tests bleiben grün.

## Wie geprüft wird

Automatische Tests belegen jede Ablehnung und jeden weiter erlaubten Fall; nicht verschärft werden absolute Pfade außerhalb des Projekts bei Testprotokollen.

## Kritische Anmerkungen

- Information: Eine Hauptordner-Sitzung kann Belege aus Hilfs-Arbeitsbereichen nicht mehr registrieren; laut Ticket gewollt.
- Information: Absolute Pfade außerhalb des Projekts bleiben bei Testprotokollen erlaubt; die Verschärfung wird ein Folge-Ticket.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
