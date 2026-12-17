---
spec_file: docs/specs/fast/feat-1098-dienst-steuern.md
spec_sha256: 801a8a4667f8e334477d673719768ce647508a7f975c5e0b6a58e48fafcfa42b
spec_frozen_sha256: bea8e6f38f4b125c0a2c0b833412074bfe2747423d2e1e0bd6cf1c25bbc93986
---

# PO-Briefing: feat-1098-dienst-steuern

- **Spec:** docs/specs/fast/feat-1098-dienst-steuern.md
- **Issue:** #1098
- **Erstellt:** 2026-12-17

## Was gebaut wird

Eine Sitzung kann Vorhaben anhalten, fortsetzen und umsortieren, und jede Änderung erscheint sofort im Lagebild.

## Definition of Done

Ein neu aufgenommenes oder angehaltenes Vorhaben erscheint ohne weiteren Befehl und ohne Dienstlauf im Lagebild, und angehaltene Vorhaben starten keine neuen Aufgaben.

## Wie geprüft wird

Automatisierte Prozesstests mit erfundenen Daten decken alle zwölf Kriterien ab; die Anzeige in der Herdr-App wird nicht geprüft.

## Kritische Anmerkungen

- Spec ergänzt ungefragt Kurzschreibweise für Vorhaben, eigene Sperre und Feld „neu“; reine Umsetzungsdetails ohne Folge für den PO.
- Die Testdatei ist noch nicht geschrieben; die Abdeckung ist bisher nur zugesagt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
