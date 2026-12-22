---
spec_file: docs/specs/fast/herdr-texte-bereinigen.md
spec_sha256: 72061b0e7de361e710b5a265979286e1c910783eb71bfe3fc9fdb040d0cd5409
spec_frozen_sha256: e1e828be3c60d147ee210e4a6a621fb39960e06370466c6efff2e0a08a6ebb9b
---

# PO-Briefing: herdr-texte-bereinigen

- **Spec:** docs/specs/fast/herdr-texte-bereinigen.md
- **Issue:** #1387
- **Erstellt:** 2026-12-22

## Was gebaut wird

Anleitungen, Doku und Einstellungen nennen keine Befehle des abgeschalteten alten herdr mehr; die neue Herdr-App verhält sich unverändert.

## Definition of Done

Eine Suche nach den alten Befehlsnamen findet außerhalb der Dirigent-Dateien und Archive nichts mehr, die Tests sind grün, die Version ist veröffentlicht.

## Wie geprüft wird

Ein neuer Test sucht die alten Begriffe in Texten und Einstellungen und prüft den Start-Hinweis; Verhalten der Herdr-App wird nicht zusätzlich getestet.

## Kritische Anmerkungen

- Klarstellung neu: ältere Spezifikationen und Testbeschreibungen sind von der Suche ausgenommen; Tests dürfen die Unwirksamkeit der alten Einstellung prüfen.
- Issue-Text war nicht lesbar; Deckung gegen die Anfrage nur über die Spec geprüft.
- Dirigent-Texte behalten bewusst alte Befehle bis #1155.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
