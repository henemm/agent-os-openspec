---
spec_file: docs/specs/fast/fortsetzung-arbeitskopie-1586.md
spec_sha256: 1449ba0ce6d53d09553834051b31366ada62c39c6e3f6b4d7e520a5a3fc69c91
spec_frozen_sha256: d94b1493545fd21bc777a9a7aeaa1e911511ac5767abf223379befa9b2ec7af8
---

# PO-Briefing: fortsetzung-arbeitskopie-1586

- **Spec:** docs/specs/fast/fortsetzung-arbeitskopie-1586.md
- **Issue:** #1586
- **Erstellt:** 2026-12-25

## Was gebaut wird

Nach dem automatischen Leeren arbeitet die Sitzung in der Arbeitskopie des Workflows weiter, nicht mehr im Hauptordner.

## Definition of Done

Nach einem automatischen Leeren arbeitet die neue Sitzung in der Arbeitskopie; ohne Arbeitskopie bleibt alles wie bisher.

## Wie geprüft wird

Automatische Tests prüfen den Fortsetzungsauftrag mit und ohne Arbeitskopie; der Nachweis in einer echten Sitzung folgt erst nach der Auslieferung.

## Kritische Anmerkungen

- Echter Beleg (Sitzung nach Leeren arbeitet wirklich in der Arbeitskopie) ist nachgelagert; die Tests prüfen nur den Auftragstext.
- Die Unverändert-Zusage für bestehende Aufrufer stützt sich auf ältere Tests, nicht auf einen neuen eigenen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
