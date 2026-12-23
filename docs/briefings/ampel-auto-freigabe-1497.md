---
spec_file: docs/specs/fast/ampel-auto-freigabe-1497.md
spec_sha256: 4de300a49936a4b84a39f278f62234f55d7d5887a7449be1e0e47150eb069470
spec_frozen_sha256: 0e176a0bcd0496bc2e9f44f5f2e300cbde4de3f772cfebdae778296c31123c88
---

# PO-Briefing: ampel-auto-freigabe-1497

- **Spec:** docs/specs/fast/ampel-auto-freigabe-1497.md
- **Issue:** #1497
- **Erstellt:** 2026-12-23

## Was gebaut wird

Bei grüner Ampel gibt sich die Spec in jedem Modus selbst frei, ohne dass der PO „approved" tippt.

## Sichtbare Änderung

- **Heute:** Im Modus manual endet die Spec-Phase auch bei grüner Ampel mit der Bitte, „approved" zu tippen.
- **Danach:** Bei grüner Ampel läuft der Workflow sofort weiter, zum Beispiel direkt in die Umsetzung. Gelb, rot, geänderte Spec oder offene Fragen gehen weiter zuerst an den Leitstand, dann an den PO.
- **Was wegfällt oder schlechter wird:** Der Satz „Keine offene Frage, nur Bestätigung" und die Bestätigungsbitte bei grün entfallen. Der Leitstand wird bei grüner Ampel nicht mehr angeschrieben, sonst gäbe es eine doppelte Freigabe. Ein getipptes „approved" wirkt weiter.

## Definition of Done

Im Modus manual wird eine Spec mit grüner Ampel ohne Tippen freigegeben, gelbe oder rote warten weiter, und die Version läuft auf allen drei Rechnern.

## Wie geprüft wird

Vier automatische Tests decken alle Abnahmekriterien ab; die Einrichtung auf MacBook Pro, iMac und Server prüfen sie nicht.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
