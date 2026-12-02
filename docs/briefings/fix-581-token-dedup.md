---
spec_file: docs/specs/fast/fix-581-token-dedup.md
spec_sha256: d9334cb40c045f03e0d02ac97df3d0be76cc729a28c9f30771504bb2dbf283ee
spec_frozen_sha256: b2cb9c929ce1537b40032099433c6e79357406d1dab0917113ec5263e7d7fdf3
---

# PO-Briefing: fix-581-token-dedup

- **Spec:** docs/specs/fast/fix-581-token-dedup.md
- **Issue:** #581
- **Erstellt:** 2026-12-02

## Was gebaut wird

Das Token-Messwerkzeug zählt Antworten aus fortgesetzten Sitzungen nur noch einmal statt doppelt.

## Definition of Done

Steckt dieselbe Antwort in mehreren Protokolldateien, zählt der Bericht sie einmal, mit den Werten der Zeile mit den meisten Ausgabe-Tokens.

## Wie geprüft wird

Drei neue automatische Tests decken alle vier Kriterien ab; die echten Zahlen (1721 gegen 1280) werden nicht nachgemessen.

## Kritische Anmerkungen

- Spec wählt die kleinere der zwei vorgeschlagenen Lösungen, begründet; kein Umstieg auf das andere Werkzeug.
- Gleichstand-Regel (zuerst gelesene Zeile gewinnt) ist ein Zusatz ohne Folgen für Ergebnisse.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
