---
spec_file: docs/specs/fast/dirigent-doppelstart-938-nachtrag.md
spec_sha256: 9b80cf12b213a0e208386e074e53ba619a0d3ae975ce6c06b7fae7322aaaea74
spec_frozen_sha256: a2a355ec2aacdbefa43eec10cfb006dbce86af4245f78a00c98f6e5f16e83e05
---

# PO-Briefing: dirigent-doppelstart-cron

- **Spec:** docs/specs/fast/dirigent-doppelstart-938-nachtrag.md
- **Issue:** #938
- **Erstellt:** 2026-12-15

## Was gebaut wird

Der Dirigent erkennt lebende Sitzungen auch über das Bereichs-Label und lässt Ketten-Glieder mit "wartet auf" nicht vorzeitig starten.

## Definition of Done

Im Trockenlauf unter Cron auf dem Server gilt die Sitzung wE6 als besetzt, Tests sind grün, ausgeliefert und #938 kommentiert.

## Wie geprüft wird

Automatische Tests decken Label-Erkennung, Ausfall der Bereichsabfrage und Ketten-Vermerk ab; der Praxisnachweis auf dem Server bleibt manuell.

## Kritische Anmerkungen

- Ist ein Vorgänger-Issue nicht abfragbar, startet das Kettenglied trotzdem; ein Doppelstart bleibt in dem Fall möglich (bewusst entschieden).
- Das Label wird nur am Anfang als "#Nummer" gelesen; abweichend benannte Bereiche bleiben unerkannt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
