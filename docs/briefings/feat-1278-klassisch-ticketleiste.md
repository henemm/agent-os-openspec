---
spec_file: docs/specs/feat-1278-klassisch-ticketleiste.md
spec_sha256: 3f1e7157f22d5ac03837f5fcb176459b354c39df7c6b3028bfe236d9366a70ab
spec_frozen_sha256: a727e811689f72c935da44faab470a6ffb330a3afc97c62867b99f4b1e808c6a
---

# PO-Briefing: feat-1278-klassisch-ticketleiste

- **Spec:** docs/specs/feat-1278-klassisch-ticketleiste.md
- **Issue:** #1278
- **Erstellt:** 2026-12-19

## Was gebaut wird

In „Klassisch“ zeigt eine rechte Leiste das Ziel und die Eckdaten des Tickets der gewählten Sitzung.

## Definition of Done

Die Leiste erscheint im echten Fenster mit Tickets, auch aus „The Wild“, lässt sich ausblenden und weicht in schmalen Fenstern.

## Wie geprüft wird

Automatische Tests und ein Durchlauf mit Bildern belegen jede Anforderung; die Zusammenfassungstexte selbst entstehen erst mit #1283 und werden hier nicht geprüft.

## Kritische Anmerkungen

- Bis #1283 und #1284 fertig sind, zeigen die meisten Tickets nur den Hinweis „noch nicht zusammengefasst“.
- Das automatische Weichen unter 1200 Pixel ist in der Spec festgelegt; die Breite stammt nicht aus der Anfrage.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
