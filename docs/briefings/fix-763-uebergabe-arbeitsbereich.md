---
spec_file: docs/specs/fast/fix-763-uebergabe-arbeitsbereich.md
spec_sha256: cee589395f9b7e7b55944a5c1717e2cf1725b9b7149324985cc45eaabc74f4b7
spec_frozen_sha256: 0635a9132d1727e844cbbbd7c5079e89d96309bcd7853d1a8c815d2703433b7d
---

# PO-Briefing: fix-763-uebergabe-arbeitsbereich

- **Spec:** docs/specs/fast/fix-763-uebergabe-arbeitsbereich.md
- **Issue:** #763
- **Erstellt:** 2026-12-06

## Was gebaut wird

Bei jedem Phasenwechsel erscheint die neue Sitzung als eigener Eintrag in der Seitenleiste, ohne doppelten Start und ohne Reste.

## Definition of Done

Nach drei Phasenwechseln bleibt genau ein Seitenleisten-Eintrag mit einer Sitzung, und die Aufgabenliste läuft in der neuen Sitzung weiter.

## Wie geprüft wird

Automatische Tests mit simuliertem herdr prüfen Start, Aufräumen, Doppelstart-Sperre, Wiederholung und Auftragsübernahme; echtes herdr wird nicht getestet.

## Kritische Anmerkungen

- Der Text von Issue #763 war nicht lesbar; die Spec wurde nicht gegen die Ursprungsanfrage geprüft.
- Die Doppelstart-Sperre stammt aus #756; dieses Ticket ergänzt dazu nur Tests.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
