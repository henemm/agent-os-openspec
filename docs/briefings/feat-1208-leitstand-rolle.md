---
spec_file: docs/specs/fast/feat-1208-leitstand-rolle.md
spec_sha256: 8ddbada272f1a4e104284a1db1e179adeb6c56904fd08454231e9268a159810d
spec_frozen_sha256: 1e08d846be464baab97ebfd1ae4f5aa10184d97bebc9f0baeeb043efbf0c9de1
---

# PO-Briefing: feat-1208-leitstand-rolle

- **Spec:** docs/specs/fast/feat-1208-leitstand-rolle.md
- **Issue:** #1208
- **Erstellt:** 2026-12-18

## Was gebaut wird

Per Plus-Knopf oder Befehlssuche startet der PO je Projekt einen Leitstand, der steuert, aber keine Dateien ändert.

## Definition of Done

Ein Leitstand startet per Knopf auf dem iMac, ein zweiter Klick springt zum bestehenden, und ein Schreibversuch wird abgelehnt (Beleg im Issue).

## Wie geprüft wird

Automatische Tests prüfen Projektliste, Doppelstart-Erkennung, Installation und einen echten Schreibversuch; der echte Knopfklick in der App wird nur manuell geprüft.

## Kritische Anmerkungen

- Der Plus-Knopf hängt an Ticket #1207; bis dahin gibt es nur die Befehlssuche.
- Shell bleibt erlaubt: Dateiänderungen per Shell werden nicht technisch verhindert (PO-Entscheid 17.12.).
- Anschreiben und Beenden von Sitzungen haben keinen eigenen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
