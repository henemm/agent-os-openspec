---
spec_file: docs/specs/fast/kontext-abfragen-1178.md
spec_sha256: e4da7a76a5da3e0ae05f4ea5aded4e949930dd02f03a3ad2720eb8d59d596603
spec_frozen_sha256: e6a88c986b5e81e21747ec5d4b181a60045a25ddfd112387701e8e0a9be0f417
---

# PO-Briefing: kontext-abfragen-1178

- **Spec:** docs/specs/fast/kontext-abfragen-1178.md
- **Issue:** #1178
- **Erstellt:** 2026-12-19

## Was gebaut wird

Eine Sitzung leert sich selbst, auch wenn der gelieferte Bildschirm mit Terminal-Abfragen beginnt.

## Definition of Done

Je eine Wegwerf-Sitzung auf MacBook Pro und iMac leert sich selbst und arbeitet danach mit dem gesicherten Stand weiter.

## Wie geprüft wird

Automatische Tests belegen alle fünf Kriterien; der Echtlauf auf beiden Rechnern bleibt manuell und ist nicht automatisch nachgewiesen.

## Kritische Anmerkungen

- Grauer Vorschlag und Ersatzsitzungs-Grenze stützen sich auf bestehende Tests; der Betriebsfall wird erst im Echtlauf bestätigt.
- Der Testplan nennt nur AC-1 und AC-2 ausdrücklich, AC-3 bis AC-5 nur im Kriterientext.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
