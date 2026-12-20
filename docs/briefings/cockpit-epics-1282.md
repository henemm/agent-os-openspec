---
spec_file: docs/specs/fast/cockpit-epics-1282.md
spec_sha256: 8e8006ae118b67fd1fceba7a4075065fa7cd094d643a0c88365b967cbe1578aa
spec_frozen_sha256: b2126a1c77580134d02956b8fc1efc1cd52163af822f0330be2bd012ac7aacbb
---

# PO-Briefing: cockpit-epics-1282

- **Spec:** docs/specs/fast/cockpit-epics-1282.md
- **Issue:** #1282
- **Erstellt:** 2026-12-19

## Was gebaut wird

Die Cockpit-Übersicht zeigt je Projekt die Epics mit selbsterklärendem Fortschrittsbalken und Legende; die rechte Ansicht bleibt bis #1314 unverändert.

## Definition of Done

Im echten Fenster auf dem iMac zeigen Übersicht, ruhendes Projekt und Projekt mit mehr als drei Epics, hell und dunkel, die richtigen Balken.

## Wie geprüft wird

Automatische Tests prüfen Zählung, Sichtbarkeitsregel und Texte; Aufklappen und Hilfetext beim Darüberfahren sind ohne Klick im Fenster nicht prüfbar.

## Kritische Anmerkungen

- Rechte Ansicht („Alle Schritte“, Terminal-Box) wird erst mit #1314 umgebaut; bis dahin bleibt sie wie heute, nur mit dem Wort „Epic“.
- Issue #1282 bleibt bis zum Abschluss von #1314 offen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
