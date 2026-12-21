---
spec_file: docs/specs/fast/fix-1382-schliessen-ssh.md
spec_sha256: 95440e70f65f65eff630a8b7166a0fd6d50a5b5725cba7e2f53b4b7f6159128f
spec_frozen_sha256: 39eccf1cb9b70f37a5f731f265994bd004225f9b53fb6fe5a7ac493e7f754af7
---

# PO-Briefing: fix-1382-schliessen-ssh

- **Spec:** docs/specs/fast/fix-1382-schliessen-ssh.md
- **Issue:** #1382
- **Erstellt:** 2026-12-21

## Was gebaut wird

Beim Wechsel auf einen anderen Rechner wird die alte Sitzung über die neue Herdr-App geschlossen.

## Sichtbare Änderung

- **Heute:** Das Schließen über Rechnergrenzen meldet „nicht geschlossen“, die alte Sitzung bleibt offen.
- **Danach:** Beispiel: Die Arbeit wechselt vom Server aufs MacBook, die ruhende alte Sitzung mit Übergabe-Beleg wird beendet. Ohne Beleg bleibt sie offen.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Ein im Ticket belegter echter Lauf zeigt: Die Test-Vorgängerin wird vom anderen Rechner aus geschlossen und verschwindet aus der Sitzungsliste.

## Wie geprüft wird

Tests mit Attrappe plus ein echter Schließ-Lauf zwischen zwei Rechnern; ein vollständiger Arbeitswechsel wird nicht durchgespielt.

## Kritische Anmerkungen

- Wirkt derzeit nur beim Wechsel aufs MacBook; andere Fernstarts scheitern am alten Programm und starten lokal.
- Der echte Lauf nutzt den Entwicklungsstand, nicht die veröffentlichte Fassung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
