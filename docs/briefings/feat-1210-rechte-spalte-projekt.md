---
spec_file: docs/specs/fast/rechte-spalte-projekt-1210.md
spec_sha256: ef0d4f1bd006a179b6b30b6eade3e23246720c1cd61d9e1829247a97eb005c1d
spec_frozen_sha256: 1b3c04fe457f8dca9a2b80394070f74480ed3e2ef831f3c34381a42627f6e873
---

# PO-Briefing: feat-1210-rechte-spalte-projekt

- **Spec:** docs/specs/fast/rechte-spalte-projekt-1210.md
- **Issue:** #1210
- **Erstellt:** 2026-12-18

## Was gebaut wird

Ein Klick auf ein Projekt in der linken Leiste zeigt rechts nur dessen Ticket-Karten, Fragen-Karten bleiben oben.

## Definition of Done

Der Wechsel des Projekts links stellt die Karten rechts sofort um, ein zweiter Klick zeigt wieder alle, belegt durch Bildschirmfotos hell und dunkel.

## Wie geprüft wird

Automatische Tests belegen Auswahl-Umschalten und Filtern der Karten; das sofortige Umstellen und das Aussehen werden nur manuell auf dem MacBook geprüft.

## Kritische Anmerkungen

- Zusatz: Klick auf eine Sitzungszeile wählt ebenfalls das Projekt; das steht nicht im Ticket.
- Sofortiges Umstellen ohne Warten hat keinen automatischen Test, nur manuelle Abnahme.
- Die Lese-Schnittstelle für die Auswahl ist noch ungeprüft und wird erst auf dem MacBook verifiziert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
