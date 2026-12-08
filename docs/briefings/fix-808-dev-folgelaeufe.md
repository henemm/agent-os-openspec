---
spec_file: docs/specs/fast/fix-808-dev-folgelaeufe.md
spec_sha256: 883f3d759844ec94c39987a450af71769c4b0b90fb7bd7255561af264c4cf9ee
spec_frozen_sha256: 3552c28b0be03b98e02135296bba61d992bfeddeaf122f797bfa8d73cc43a09e
---

# PO-Briefing: fix-808-dev-folgelaeufe

- **Spec:** docs/specs/fast/fix-808-dev-folgelaeufe.md
- **Issue:** #808
- **Erstellt:** 2026-12-08

## Was gebaut wird

Der Programmier-Helfer arbeitet nach den Tests und nach Prüf-Befunden weiter, statt jedes Mal neu zu starten und alles neu einzulesen.

## Definition of Done

Aufschlüsselung und Nachmessung stehen als Kommentar im Issue, die Anweisungen verlangen das Weiterarbeiten, und die neue Version ist veröffentlicht.

## Wie geprüft wird

Tests prüfen den Wortlaut der Anweisungen; ob tatsächlich Tokens gespart werden, zeigt nur die eine Nachmessung in diesem Durchlauf.

## Kritische Anmerkungen

- Die Nachmessung hat kein Sparziel; ein einzelner Messwert gilt als Erfolg, egal wie gross die Ersparnis ausfällt.
- Neue Messung zeigt eine andere grösste Gruppe als das Issue; die Spec behandelt die zwei grössten zusammen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
