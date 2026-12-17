---
spec_file: docs/specs/modules/dirigent_fenster_nacharbeit.md
spec_sha256: 504a918a66ef2994d4df955ac2814502dbcc9e437301c467a152247b1308d1fa
spec_frozen_sha256: a5d92bfc97bc1c6d05e105c115ede0cbbc5bb1b65f775e72ccc08dd9c4fa844a
---

# PO-Briefing: fix-1076-nacharbeit-nach-abnahme

- **Spec:** docs/specs/modules/dirigent_fenster_nacharbeit.md
- **Issue:** #1076
- **Erstellt:** 2026-12-17

## Was gebaut wird

Nach „nicht erreicht“ schließt der Dirigent das ruhende alte Fenster, damit die Nacharbeit selbst startet.

## Definition of Done

Das Dienstprotokoll zeigt nach einem „nicht erreicht“, dass das alte Fenster schließt und genau eine neue Sitzung startet.

## Wie geprüft wird

Nachgestellte Tests belegen genau einen Neustart und offen bleibende beschäftigte Fenster; den echten Betrieb zeigt erst das Protokoll.

## Kritische Anmerkungen

- Vor Auslieferung bereits wiedergeöffnete Aufgaben löst der Fix nicht; deren altes Fenster musst du schließen.
- Weiter still liegen bleibt es bei offener Frage, neu angestoßener Abnahme oder zuvor unerreichbarem Rechner.
- Der Neustart kommt frühestens nach zehn Minuten Ruhe; die bestehende Startbremse gilt weiter.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
