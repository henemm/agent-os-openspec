---
spec_file: docs/specs/fast/dirigent-eigene-rechnerdatei.md
spec_sha256: e21f169afb80773328034979f5435bc1a9aad86723cb2e7f376d8a0626702ecc
spec_frozen_sha256: c57014e083c704d610c69868216adc9e8a708818b004507b318825beacd0ed13
---

# PO-Briefing: dirigent-eigene-rechnerdatei

- **Spec:** docs/specs/fast/dirigent-eigene-rechnerdatei.md
- **Issue:** #1049
- **Erstellt:** 2026-12-17

## Was gebaut wird

Der Dirigent liest Rechner, Plätze und Ortsregeln aus einer eigenen Datei und braucht das private Infrastruktur-Repo nicht mehr.

## Definition of Done

Alle zehn Tests laufen grün, und das Dienstprotokoll zeigt nach der Veröffentlichung drei fehlerfreie Läufe ohne Übergangshinweis.

## Wie geprüft wird

Automatische Tests belegen jede Anforderung, auch den Betrieb ohne Infra-Repo; der echte Dienst des PO wird nur per Protokoll beobachtet.

## Kritische Anmerkungen

- Ticket verlangt, dass das Plugin die Auslastung selbst misst; die Spec verschiebt das auf Folge-Issue #1066, bis dahin bleibt der alte Weg.
- Die Seitenleiste zeigt den iMac künftig vor dem Server, weil sie der Dateireihenfolge folgt.

## Freigabe-Frage

Ist es in Ordnung, dass die eigene Auslastungsmessung aus Ticket #1049 erst im Folge-Issue #1066 kommt?

## Ampel

Ampel: rot
