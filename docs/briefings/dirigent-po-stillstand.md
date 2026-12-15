---
spec_file: docs/specs/fast/dirigent-po-stillstand-943.md
spec_sha256: 5895ebee9030553d865e62ccb954c9f77bdb24c91fc8acb3689e886aec8bb0bb
spec_frozen_sha256: 4b2c4ecc02a1e45a1e1399b2c69f0cb1a720379523456b1fc69e9972c459604e
---

# PO-Briefing: dirigent-po-stillstand

- **Spec:** docs/specs/fast/dirigent-po-stillstand-943.md
- **Issue:** #943
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dirigent legt dir PO-Entscheidungen und Stillstand per Claude-Sitzung verständlich vor und räumt verwaiste Bereiche selbst auf.

## Definition of Done

Ein Issue in der Abnahme beim PO öffnet genau eine Sitzung mit Empfehlung; Stillstand nach 15 Minuten startet eine Klärung; tote Bereiche verschwinden.

## Wie geprüft wird

Automatische Tests mit Attrappen prüfen alle sieben Kriterien; das echte Zusammenspiel unter Cron zeigt erst ein Echtlauf nach dem Merge.

## Kritische Anmerkungen

- Echtlauf-Nachweis erst nach Merge und nur manuell; die Tests nutzen Attrappen statt echter Sitzungen.
- Erneutes Auftreten eines erledigten Falls (AC-2) steht nicht ausdrücklich in der Testliste.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
