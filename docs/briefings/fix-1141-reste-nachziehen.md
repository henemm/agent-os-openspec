---
spec_file: docs/specs/fix-1141-reste-nachziehen.md
spec_sha256: 6a2ffb81dbdd0f0e6171316c4fdb31a8ddf257c6eb2f74eb147a8ea9cf581f09
spec_frozen_sha256: 88af305a6f2792f5e300a921412efd51c1c19f93d3cd25dae27a914bdcd71ee2
---

# PO-Briefing: fix-1141-reste-nachziehen

- **Spec:** docs/specs/fix-1141-reste-nachziehen.md
- **Issue:** #1141
- **Erstellt:** 2026-12-18

## Was gebaut wird

Ein nach Abbruch halb nachgezogener Hauptordner erkennt seine Reste, sichert sie und zieht danach selbstständig auf den neuesten Stand nach.

## Definition of Done

Ein Hauptordner mit nachweislichen Resten zieht nach, die Kopien liegen gesichert; bei einer abweichenden Datei bleibt alles unverändert und sie wird genannt.

## Wie geprüft wird

Automatische Tests mit echtem Git belegen jede Regel; der Betrieb auf Server und iMac wird nicht getestet, sondern erst nach Release geprüft.

## Kritische Anmerkungen

- Betriebsnachweis auf Server und iMac liegt nach dem Release, nicht in der Fertig-Definition; Spec benennt das als Einschränkung.
- Verglichen wird nur mit dem neuesten Stand, nicht mit Zwischenfassungen; strenger als das Ticket, Heilung greift seltener.
- Die verschärfte Absicherung (Vielfaches von 4096) ist umgesetzt; mit dem Approval gilt sie als aufgenommen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
