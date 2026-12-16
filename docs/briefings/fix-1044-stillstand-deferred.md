---
spec_file: docs/specs/fast/fix-1044-stillstand-deferred.md
spec_sha256: acc2d8b808ec47d2ecfb77f2235627ce4619fcf422fb025e42515a5bf45bb762
spec_frozen_sha256: 8cc3c77a87e662046b8f192be680746694231cdf66ff549f12a9b9207837b7c7
---

# PO-Briefing: fix-1044-stillstand-deferred

- **Spec:** docs/specs/fast/fix-1044-stillstand-deferred.md
- **Issue:** #1044
- **Erstellt:** 2026-12-16

## Was gebaut wird

Der Dirigent meldet keinen Stillstand mehr, wenn alle offenen Aufgaben eines Vorhabens absichtlich zurückgestellt sind.

## Definition of Done

Ist nur Zurückgestelltes offen, kommen weder Stillstandsmeldung noch Fragesitzung, und die Korrektur ist als neue Version veröffentlicht.

## Wie geprüft wird

Tests zeigen: Nur Zurückgestelltes löst keine Fragesitzung aus, ein zusätzliches offenes Teil genau eine; Beobachtung im laufenden Betrieb ist nicht vorgesehen.

## Kritische Anmerkungen

- Zurückgestelltes kann still liegen bleiben: Automatisches Wiederaufnehmen zum Termin gehört nicht dazu (separat: #1043).

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
