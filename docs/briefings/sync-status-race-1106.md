---
spec_file: docs/specs/fast/sync-status-race-1106.md
spec_sha256: 071c56b0b116f85095b59d6d95a17574f839bb79fff5a6dd0201978ed782a7ae
spec_frozen_sha256: ce46adda0195e6409176bbc351a8a4eaa154836f113ddef1210d10dff5de6454
---

# PO-Briefing: sync-status-race-1106

- **Spec:** docs/specs/fast/sync-status-race-1106.md
- **Issue:** #1106
- **Erstellt:** 2026-12-20

## Was gebaut wird

Der gleichzeitige Abgleich des Hauptordners meldet nicht mehr fälschlich ungespeicherte Änderungen, wenn ein zweiter Abgleich gerade läuft.

## Definition of Done

Der bisher zufällig fehlschlagende Test läuft in mindestens 30 Wiederholungen, auch unter Zusatzlast, fehlerfrei und bleibt unverändert.

## Wie geprüft wird

Neue Tests belegen Nachmessen, Blockieren bei echtem Schmutz und sofortiges Erkennen sauberer Ordner; die Dauerprobe belegt Stabilität, aber nicht auf der Linux-Prüfung.

## Kritische Anmerkungen

- Die Korrektur liegt im Banner-Code, nicht im im Auftrag genannten Wächter; die Spec belegt die Ursache dort.
- Echter Schmutz wird bis etwa 1 Sekunde später gemeldet; die Zeitgrenze ist nur als „etwa“ formuliert.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
