---
spec_file: docs/specs/fast/fix-768-waitid-macos.md
spec_sha256: 3b6bc6ef76923c96cd0ffea0a57ede99638c775089604bbc88964ba37dfb125d
spec_frozen_sha256: a2f39b26857fdc0a43ce5afcb4a3b951e73d1504713206b47c95630d770d3ce5
---

# PO-Briefing: fix-768-waitid-macos

- **Spec:** docs/specs/fast/fix-768-waitid-macos.md
- **Issue:** #768
- **Erstellt:** 2026-12-07

## Was gebaut wird

Der automatische Testlauf der Qualitätsprüfung funktioniert künftig auch auf Macs mit älterem Python, ohne abzubrechen.

## Definition of Done

Auf dem iMac mit Python 3.12 laufen die bisher roten Testdateien grün; unter Linux verhält sich alles wie bisher.

## Wie geprüft wird

Tests simulieren einen Mac ohne die fehlende Funktion für grünen, roten und hängenden Lauf; der echte Mac-Nachweis erfolgt per Lauf auf dem iMac.

## Kritische Anmerkungen

- Andere Lösung als im Ticket beispielhaft genannt, begründet: der vorgeschlagene Weg könnte rote Testläufe fälschlich grün melden.
- Ticket nennt 26 fehlschlagende Tests, Spec hat 25 nachgestellt; kleine Abweichung, Ziel bleibt gleich.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
