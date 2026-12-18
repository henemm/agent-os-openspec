---
spec_file: docs/specs/fast/leitstand-hauptordner-1236.md
spec_sha256: 5a7df77f9856e4b476d2f8e0d44958081a3309b3b22e6a50025d393b609e060a
spec_frozen_sha256: 1ec9a55f060f7a4b074980d010aeacfd18c5075aa04e00fa199cff9f3ca7c45d
---

# PO-Briefing: fix-1236-leitstand-hauptordner

- **Spec:** docs/specs/fast/leitstand-hauptordner-1236.md
- **Issue:** #1236
- **Erstellt:** 2026-12-18

## Was gebaut wird

Eine Leitstand-Sitzung im Hauptordner darf Befehle wie hc ls ausführen, ohne dass die Worktree-Sperre greift.

## Definition of Done

Die Leitstand-Sitzung führt hc ls und gh issue create im Hauptordner ohne Override aus, normale Sitzungen bleiben gesperrt, Version läuft auf dem MacBook Pro.

## Wie geprüft wird

Automatische Tests prüfen Ausnahme, weiter geltende Sperre und Sichtbarkeit der Sitzung; die Aktivierung auf dem MacBook Pro wird nicht getestet.

## Kritische Anmerkungen

- Nur die Ticket-Zusammenfassung lag vor, Issue-Kommentare konnte ich nicht lesen; Abgleich damit unvollständig.
- Aktivierung auf dem MacBook Pro ist nur manuell nachprüfbar, kein Test dafür.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
