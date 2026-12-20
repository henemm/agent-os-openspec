---
spec_file: docs/specs/fast/entscheidungskarte-1297.md
spec_sha256: bda75c278889476e4b3c2bcd82b12890094f69750441d739b93bb7e1b18e0e4b
spec_frozen_sha256: 19525b8c7325d619bd61b7cc4aa199d88ffcc68291a6b3c78c01e55691a3fd31
---

# PO-Briefing: entscheidungskarte-1297

- **Spec:** docs/specs/fast/entscheidungskarte-1297.md
- **Issue:** #1297
- **Erstellt:** 2026-12-20

## Was gebaut wird

Jede Frage von Claude erscheint im Cockpit als Karte mit Grundlage, Möglichkeiten samt Folgen, Empfehlung und Tickets.

## Definition of Done

Im echten Fenster erscheint eine Entscheidung mit allen Teilen, und eine ohne Grundlage zeigt den Kasten „Hier fehlt die Grundlage.“

## Wie geprüft wird

Automatische Tests prüfen Ablegen, Ablehnung, Kartenaufbau und Antworten; die Zeichnung im echten Fenster belegt nur die manuelle Abnahme.

## Kritische Anmerkungen

- Das Fenster-Beleg-Kriterium ist auf diesem Rechner nicht prüfbar; der Beleg folgt später über den Leitstand.
- „Warum die Frage jetzt ansteht“ hat kein eigenes Feld; die Karte kann es nur aus „Heute“ entnehmen.
- Der Klick auf ein Bild öffnet den Browser; dafür gibt es keinen automatischen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
