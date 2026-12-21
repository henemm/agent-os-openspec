---
spec_file: docs/specs/fast/tap-direktive-708.md
spec_sha256: 577dde0031b33b65a7e42f71867bd97984a762689548fdf88311c44f2bce9cc6
spec_frozen_sha256: 713bf940083906cc5eb57c826758be683c0631c601c3da4949f1e0ea1e126935
---

# PO-Briefing: tap-direktive-708

- **Spec:** docs/specs/fast/tap-direktive-708.md
- **Issue:** #708
- **Erstellt:** 2026-12-22

## Was gebaut wird

Echte fehlgeschlagene Testläufe werden nicht mehr als Platzhalter abgelehnt, nur weil der Test-Runner "# TODO" anhängt.

## Definition of Done

Ein Testlauf mit "not ok … # TODO" wird als gültiger Fehlschlag-Nachweis akzeptiert, echte Platzhalter werden weiterhin abgelehnt.

## Wie geprüft wird

Automatisierte Tests prüfen Direktive ignoriert, echte Platzhalter und freie TODO-Zeilen erkannt; die Spec nennt nur drei Fälle, keine Gesamtprüfung.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
