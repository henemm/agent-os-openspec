---
spec_file: docs/specs/fast/wortlaut-tests-823.md
spec_sha256: d5eefd2b79403e6a48e6b4b6f67ebd64c8b336d5865e615669a0fbd0eb0715a5
spec_frozen_sha256: 4a06ea95c34a519b6a68ac1ef69d551c6f94c66adec0fc5a9e3511cab2e2807f
---

# PO-Briefing: wortlaut-tests-823

- **Spec:** docs/specs/fast/wortlaut-tests-823.md
- **Issue:** #823
- **Erstellt:** 2026-12-08

## Was gebaut wird

27 Prüfungen brechen nicht mehr bei harmlosen Umformulierungen, sondern prüfen nur noch feste Befehle und Kennzeichen.

## Definition of Done

Alle 27 Prüfungen sind umgestellt, begründet gestrichen oder bewusst markiert, die ganze Prüfsammlung läuft grün, neue Version ist veröffentlicht.

## Wie geprüft wird

Probeweise umformulierte Überschriften lassen die Prüfungen grün; entfernte Befehle machen sie rot, letzteres allerdings nur stichprobenartig an vier Stellen.

## Kritische Anmerkungen

- Rotprobe nur an vier Stichproben; ob jede der 27 umgestellten Prüfungen noch anschlägt, wird nicht vollständig belegt.
- Vollständigkeit der 27 und unveränderte Befehlstexte werden durch Durchsicht geprüft, nicht durch eigene Prüfung.
- Vier Prüfungen entfallen ersatzlos; Begründung steht erst im PR, gestützt auf vorhandene gleichwertige Prüfungen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
