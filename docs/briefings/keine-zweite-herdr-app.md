---
spec_file: docs/specs/fast/keine-zweite-herdr-app-1514.md
spec_sha256: 9976668f30b258ed6dc61a68674a1387c2c4c9de8965cda24356669604bd0774
spec_frozen_sha256: ce5e43cbe34e77b2fd147dcc588317d1e2da27a7ab3f09580aa13a948a7fd531
---

# PO-Briefing: keine-zweite-herdr-app

- **Spec:** docs/specs/fast/keine-zweite-herdr-app-1514.md
- **Issue:** #1514
- **Erstellt:** 2026-12-23

## Was gebaut wird

Auf dem Mac blockt eine Leitplanke jeden Befehl, der eine zweite Herdr-App startet, und die Regeltexte verbieten das Testfenster.

## Definition of Done

Die drei bekannten Startarten werden auf dem Mac mit Hinweis blockiert, Erlaubtes läuft weiter, beide Regeltexte verbieten das Testfenster, Version ist veröffentlicht.

## Wie geprüft wird

Automatische Tests simulieren Mac und Linux und prüfen Blocken, Durchlassen und Regeltexte; ein Lauf auf einem echten Mac findet nicht statt.

## Kritische Anmerkungen

- Nur drei Startarten werden erkannt; andere Wege (etwa Öffnen per Dateipfad oder Skript) bleiben möglich.
- Kein Ausweg per Override, gemäss Geräteregel; ein Fehlalarm lässt sich nur durch Anpassen der Leitplanke beheben.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
