---
spec_file: docs/specs/fast/feat-1097-lagebild-sitzung.md
spec_sha256: a1601c895a14781c70a3b278c8667c17cd64a04986028ebe92a503e742ccd6ea
spec_frozen_sha256: ba7c8f034d81594d77ce3e35f03ee6528434fbbb708800c96740196a3a90f32d
---

# PO-Briefing: feat-1097-lagebild-sitzung

- **Spec:** docs/specs/fast/feat-1097-lagebild-sitzung.md
- **Issue:** #1097
- **Erstellt:** 2026-12-17

## Was gebaut wird

Deine Leitstand-Sitzung erfährt bei jeder Nachricht, wie ihre eigenen Vorhaben stehen und was sich geändert hat.

## Definition of Done

Sitzung und Lage-Anzeige nennen für gezeigte eigene Aufgaben denselben Stand; ohne Änderung erscheint nur eine kurze Zeile.

## Wie geprüft wird

Automatische Tests mit erfundenen Daten sollen alle neun Kriterien prüfen, nicht aber das Verhalten in einer echten Leitstand-Sitzung.

## Kritische Anmerkungen

- Auch ein zweiter Tab im selben Arbeitsbereich bekommt das Lagebild, nicht nur die anmeldende Sitzung.
- Was nicht in die Längengrenze passt, wird nur gezählt, gilt als gemeldet und kommt nicht wieder.
- Ob neue oder einzeln fertige Aufgaben als Änderung gemeldet werden, legt kein Kriterium ausdrücklich fest.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
