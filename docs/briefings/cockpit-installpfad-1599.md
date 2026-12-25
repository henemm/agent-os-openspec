---
spec_file: docs/specs/cockpit-installpfad-1599.md
spec_sha256: 51be3ea2e8c1d91f8ed24c79d0a2fbcd26a4042952a3d657cd58f8f99c74e94d
spec_frozen_sha256: 6b877c8007384bd8aafce5f09c9906ef568327a12f1623b4107179b8f04f8b20
---

# PO-Briefing: cockpit-installpfad-1599

- **Spec:** docs/specs/cockpit-installpfad-1599.md
- **Issue:** #1599
- **Erstellt:** 2026-12-25

## Was gebaut wird

Das Cockpit zeigt wieder die Auslastung der Rechner, und Prüfläufe können die echte Einrichtung nicht mehr verbiegen.

## Sichtbare Änderung

- **Heute:** Die Tabelle „Auslastung der Rechner“ fehlt, weil die Einrichtung auf einen gelöschten Ordner zeigt. wild-server hat ein Mac-Symbol.
- **Danach:** Die Tabelle erscheint. Server wie wild-server zeigen ein Server-Symbol, Macs ein Monitor-Symbol, ohne feste Namen. Nach jedem Plugin-Update richtet sich das Cockpit selbst neu ein.
- **Was wegfällt oder schlechter wird:** Nichts. Einrichten aus einem Temp-Ordner wird mit Fehlermeldung verweigert, außer bei gesetztem Testordner.

## Definition of Done

Nach Auslieferung zeigt das laufende Cockpit die Tabelle „Auslastung der Rechner“, belegt per Bildschirmfoto, und wild-server trägt ein Server-Symbol.

## Wie geprüft wird

Automatische Tests belegen Temp-Sperre, Symbolwahl und Neueinrichtung nach Update; die Tabelle im laufenden Fenster belegt nur das manuelle Bildschirmfoto.

## Kritische Anmerkungen

- Die Spec nennt nicht, woher die Messung die Rechnerart (Linux/Mac) nimmt; nur das Ergebnis ist getestet.
- Die Zeile „Es arbeiten:“ bleibt umbrechend ohne Änderung; als Known Limitation dokumentiert, im Ticket nur „prüfen“.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
