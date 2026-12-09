---
spec_file: docs/specs/fast/wortlaut-tests-825.md
spec_sha256: 4650f33c07226bf2409c3bac436637b21dee4d206c7d1099080cb5996d977be0
spec_frozen_sha256: c3f07f7bf2cb1483a0c8f54d9f732a718e7abe226f03ce635a38d4037a2667d8
---

# PO-Briefing: wortlaut-tests-825

- **Spec:** docs/specs/fast/wortlaut-tests-825.md
- **Issue:** #825
- **Erstellt:** 2026-12-09

## Was gebaut wird

28 Prüfungen zu Autonomie-Kette, Übergabe und Kontext brechen nicht mehr bei harmlosen Umformulierungen, sondern prüfen feste Befehle.

## Definition of Done

Alle 28 Prüfungen sind umgestellt, begründet gestrichen oder bewusst markiert, die ganze Prüfsammlung läuft grün, neue Version ist veröffentlicht.

## Wie geprüft wird

Umformulierte Überschriften lassen die Prüfungen grün; entfernte Befehle machen sie rot, letzteres nur stichprobenartig an vier Stellen.

## Kritische Anmerkungen

- Rotprobe nur an vier Stichproben; ob jede umgestellte Prüfung noch anschlägt, wird nicht vollständig belegt.
- Bei zwei Prüfungen entscheidet erst die Umsetzung zwischen Behalten und Umstellen; Begründung steht dann im PR.
- Bis zu drei Prüfungen entfallen ersatzlos, gestützt auf vorhandene gleichwertige Prüfungen; unveränderte Befehlstexte werden nur per Durchsicht geprüft.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
