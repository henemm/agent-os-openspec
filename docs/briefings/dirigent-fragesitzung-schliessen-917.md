---
spec_file: docs/specs/fast/dirigent-fragesitzung-schliessen-917.md
spec_sha256: 1c6fd19fa815cd3f0e953e7169d4b9052d434cb73e384786ba4e0f74fcc35580
spec_frozen_sha256: e688c1f44e1d4af439de996d70e102cb2ddb1a7995c7b6deda7d5f5d82be6005
---

# PO-Briefing: dirigent-fragesitzung-schliessen-917

- **Spec:** docs/specs/fast/dirigent-fragesitzung-schliessen-917.md
- **Issue:** #917
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dienst schließt Fragesitzungen selbst, sobald die Störung weg ist oder 30 Minuten Leerlauf herrschen, und vermerkt die letzte Ausgabe im Issue.

## Definition of Done

Eine Fragesitzung verschwindet nach Störungsende oder 30 Minuten Leerlauf, das Issue enthält ihre letzte Ausgabe, und sie belegt keinen Umsetzungsplatz.

## Wie geprüft wird

Tests mit Attrappen decken alle neun Kriterien ab; das echte Verhalten auf dem iMac zeigt nur das Server-Protokoll nach Veröffentlichung.

## Kritische Anmerkungen

- Der Vermerk enthält nur die letzte Ausgabe, keine Aussage „Ergebnis vorhanden ja/nein"; bei Fragesitzungen ohne Issue-Bezug entfällt der Vermerk.
- Wartet eine Sitzung dauerhaft auf den PO, wird sie nie geschlossen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
