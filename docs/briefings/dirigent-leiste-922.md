---
spec_file: docs/specs/fast/dirigent-leiste-922.md
spec_sha256: 3e60cb12cd199b02039452ecf0d613feec914638c1d2741385d9f5150cd1282d
spec_frozen_sha256: be53f41e4f1e09d8febbb2c29a60dc0c0061870525f5d378fbb4721119f05f97
---

# PO-Briefing: dirigent-leiste-922

- **Spec:** docs/specs/fast/dirigent-leiste-922.md
- **Issue:** #922
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dirigent-Dienst zeigt je Auftrag genau eine Leiste in eigenem Bereich auf dem Server, auch unter Cron.

## Definition of Done

Der Dienst läuft unter Cron ohne Fehler "Nicht in herdr", jeder Auftrag hat genau eine Leiste, und fertige Aufträge verlieren ihren Bereich.

## Wie geprüft wird

Automatische Tests mit Attrappen decken alle sieben Kriterien ab; der echte Serverlauf unter Cron-Bedingungen wird einmal von Hand nachgewiesen.

## Kritische Anmerkungen

- Zusatz: Verwaiste Bereiche nach Kettenwechsel werden automatisch geschlossen; das steht nicht wörtlich im Ticket, folgt aber aus "ohne Doppelte".
- Echter Serverlauf ist nicht automatisiert, nur die Attrappen-Tests.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
