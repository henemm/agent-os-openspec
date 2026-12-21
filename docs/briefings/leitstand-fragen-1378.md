---
spec_file: docs/specs/fast/leitstand-fragen-1378.md
spec_sha256: fabad6c87bce4114458cbdcf7c547fc06ce13130c9a93446e6722d44c4853147
spec_frozen_sha256: c5777bc354e262cc9e21454d469793639949ef631ce78006e6c5f4ca385a31b5
---

# PO-Briefing: leitstand-fragen-1378

- **Spec:** docs/specs/fast/leitstand-fragen-1378.md
- **Issue:** #1378
- **Erstellt:** 2026-12-21

## Was gebaut wird

Fragen deiner Arbeitssitzungen gehen zuerst an den Projekt-Leitstand; bleiben sie liegen, erscheinen sie bei dir.

## Sichtbare Änderung

- **Heute:** Wartende Sitzungen können als Karte bei dir landen, teils nur mit einem Standardsatz.
- **Danach:** Läuft im Projekt ein Leitstand, erscheint bei Rückfrage, Erlaubnis, Freigabe oder Arbeitsschritt zunächst keine Karte. Beispiel: Eine Sitzung wartet auf „go“; wartet sie nach 15 Minuten noch, siehst du die Karte. „override“ und „Test möglich“ kommen weiterhin sofort zu dir.
- **Was wegfällt oder schlechter wird:** Die sofortige Karte für Rückfrage, Erlaubnis, „approved“, „go“ und Arbeitsschritt. Braucht eine Sitzung dich und der Leitstand reicht nichts weiter, erfährst du es bis zu 15 Minuten später.

## Definition of Done

Eine Testfrage kommt beim Leitstand an, bei dir erscheint zunächst keine Karte, und ein Beleg steht im Ticket.

## Wie geprüft wird

Tests prüfen Ausblenden, Wiederauftauchen, Fragetext und Abweisen unvollständiger Fragen; ein echter Lauf das Zusammenspiel.

## Kritische Anmerkungen

- Anders als verlangt: Nach 15 Minuten kommen auch Technikfragen und Arbeitsschritte wieder zu dir.
- Verlangter Leitstand-Start fehlt (#1381); der Leitstand ist einverstanden, du hast nicht entschieden.
- Echten Fragetext gibt es nur mit „❗ Du:“-Zeile; sonst bekommt der Leitstand den Standardsatz.

## Freigabe-Frage

Reicht Schritt eins ohne automatischen Leitstand-Start, wobei nach 15 Minuten sowie bei „override“ und „Test möglich“ Karten bei dir landen?

## Ampel

Ampel: rot
