---
spec_file: docs/specs/fast/alten-startweg-entfernen-1385.md
spec_sha256: 13fe3b0db5e390b75caf3a2b0eed7c13896cf027a89316b8f0aed6516066831a
spec_frozen_sha256: 8c192603619769a748d233bff086c13467a45bbd56e60a71c380c0d075c7ebcd
---

# PO-Briefing: alten-startweg-entfernen-1385

- **Spec:** docs/specs/fast/alten-startweg-entfernen-1385.md
- **Issue:** #1385
- **Erstellt:** 2026-12-22

## Was gebaut wird

Sitzungen starten nur noch über die neue Herdr-App; der tote Startweg des alten herdr wird entfernt.

## Definition of Done

Ein Start ohne Herdr-App-Ziel meldet „keine Herdr-App“ als Fehlschlag, die alten Hilfsfunktionen sind weg und die gesamte Testsuite ist grün.

## Wie geprüft wird

Neue Tests belegen Start mit App, klaren Fehlschlag ohne App und entfernte Helfer; der Fernstart-Dirigent wird nur durch bestehende Tests abgesichert.

## Kritische Anmerkungen

- Keine — Spec deckt die Anfrage ab, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
