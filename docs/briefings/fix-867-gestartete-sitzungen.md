---
spec_file: docs/specs/fast/fix-867-gestartete-sitzungen.md
spec_sha256: 421932b9a4dc518d23bf7b1d1eacd79165bb11207fd5c24fd8bea15f18d4e059
spec_frozen_sha256: 1a1b0d721290a410a2a4bae3bc08b412b9acfff211d07ddb7867a7b13e72e1d1
---

# PO-Briefing: fix-867-gestartete-sitzungen

- **Spec:** docs/specs/fast/fix-867-gestartete-sitzungen.md
- **Issue:** #867
- **Erstellt:** 2026-12-09

## Was gebaut wird

Startet eine steuernde Sitzung eine Sitzung für ein Issue des eigenen Projekts, öffnet sich die rechte Übersicht automatisch und zeigt sie.

## Definition of Done

Paulas gestartete Sitzungen erscheinen ohne Handgriff rechts, und auf dem iMac zeigt Healthy Habits seine gestarteten Sitzungen ebenfalls an.

## Wie geprüft wird

Automatische Tests belegen Eintrag, Fernstart, fremde Projekte, Duplikate und Fehlerfälle; das Öffnen am echten Fenster und der iMac werden nur live geprüft.

## Kritische Anmerkungen

- Ihre Korrektur ist umgesetzt: fremde Repos entfallen, die Übersicht zeigt nur das eigene Projekt.
- Per Hand gestartete Sitzungen (ohne Framework-Aufruf) erscheinen weiterhin nicht; bewusst ausgeschlossen.
- Der iMac-Fall (AC-8) hat keinen eigenen automatischen Test, nur die Live-Probe nach Auslieferung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
