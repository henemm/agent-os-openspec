---
spec_file: docs/specs/fast/fix-970-frage-nur-als-auswahl.md
spec_sha256: 3b236846618df9ad61bb1d508c1ff41f02c0094e3652215025d2ba16b05c325c
spec_frozen_sha256: aa172f42dc00cf41aa70714ded0072932a715e8693d0dba1c3789ca9cb6cb98c
---

# PO-Briefing: dirigent-frage-nur-als-auswahl-970

- **Spec:** docs/specs/fast/fix-970-frage-nur-als-auswahl.md
- **Issue:** #970
- **Erstellt:** 2026-12-16

## Was gebaut wird

Fragesitzungen stellen dir Fragen nur noch als Auswahlfrage, damit sie als wartend erkannt werden und offen bleiben.

## Definition of Done

Eine echte Frage aus einem Hänger-Fall erscheint beim ersten Anlauf als wartend und ist nach über 30 Minuten noch offen.

## Wie geprüft wird

Tests belegen, dass jeder Auftrag die Vorgabe enthält; ob Sitzungen sie befolgen, zeigt erst ein echter Fall nach Auslieferung.

## Kritische Anmerkungen

- Nur eine Anweisung: Fragt eine Sitzung trotzdem als Freitext, wird sie weiterhin geschlossen und die Frage verschwindet.
- Der Nachweis im Betrieb deckt nur eine Störungsart ab; die übrigen bleiben dort unbelegt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
