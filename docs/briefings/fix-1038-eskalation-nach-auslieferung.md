---
spec_file: docs/specs/modules/eskalation-nach-auslieferung.md
spec_sha256: 352211faa810c06837aef275c77994747831e540dbde5acdc750fcd6aecf5497
spec_frozen_sha256: 60daf81f00303d894a869477ae4d8400dac7649edaa806902927467fbf80bab2
---

# PO-Briefing: fix-1038-eskalation-nach-auslieferung

- **Spec:** docs/specs/modules/eskalation-nach-auslieferung.md
- **Issue:** #1038
- **Erstellt:** 2026-12-16

## Was gebaut wird

Nach der Auslieferung verlangt die Fußzeile keine Entscheidung mehr, und liegen gebliebene Arbeiten werden automatisch abgeschlossen.

## Definition of Done

Die Entscheidungsforderung erscheint nach Auslieferung nicht mehr, die Fälle #981 und #1011 werden nachweislich abgeschlossen, die neue Version ist veröffentlicht.

## Wie geprüft wird

Automatische Tests belegen Anzeige, Abschluss und Schutzregeln mit nachgeahmtem GitHub; die Fälle #981 und #1011 werden zusätzlich geprüft.

## Kritische Anmerkungen

- Frühere Festlegung gegen automatischen Abschluss entfällt: Auch ungeprüfte Arbeit wird archiviert und sieht wie geprüft aus.
- Abschluss braucht zusätzlich 24 Stunden Ruhe und übernommene Änderung; im Zweifel bleibt Arbeit liegen.
- Nachweis für #981 und #1011 darf an Kopien mit zurückdatierter Zeit statt an Originalen erfolgen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
