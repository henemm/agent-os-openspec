---
spec_file: docs/specs/fast/dirigent-startsperre-960.md
spec_sha256: c657cf66c5a31ed04512e829ae007ce09199a7bf2126c456558cd223a38ae88d
spec_frozen_sha256: a54b2bd5a2012afb6e5982c02c1c5f44d4444cc2803a7bec43230c0ce0ffb269
---

# PO-Briefing: dirigent-startsperre-960

- **Spec:** docs/specs/fast/dirigent-startsperre-960.md
- **Issue:** #960
- **Erstellt:** 2026-12-16

## Was gebaut wird

Die Startsperre läuft trotz weiterer Versuche nach 60 Minuten ab und gilt je Projekt getrennt.

## Definition of Done

Ein gesperrtes Issue startet 61 Minuten nach dem zweiten Start wieder, gleiche Nummern anderer Projekte bleiben ungesperrt.

## Wie geprüft wird

Automatische Tests spielen Sperrablauf und zwei gleich nummerierte Projekte nach; den echten Betrieb prüfen sie nicht.

## Kritische Anmerkungen

- Dauerhaft scheiternde Aufgaben werden künftig zweimal je Stunde neu gestartet, mit Störungsmeldung.
- Direkt nach Auslieferung ist einmalig ein zusätzlicher Start möglich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
