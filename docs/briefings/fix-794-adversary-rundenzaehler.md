---
spec_file: docs/specs/fast/fix-794-adversary-rundenzaehler.md
spec_sha256: 191b8ef87b85e5b5a918ac0228a115aab0c2b9a76799693360358036b3e63461
spec_frozen_sha256: 4430a1a1b51c25d7be520dc05c9494ae0459883bd6b8638854c26a0ab5bf7de1
---

# PO-Briefing: fix-794-adversary-rundenzaehler

- **Spec:** docs/specs/fast/fix-794-adversary-rundenzaehler.md
- **Issue:** #794
- **Erstellt:** 2026-12-08

## Was gebaut wird

Gescheiterte Prüfrunden werden dauerhaft gezählt; nach der zweiten fragt das Werkzeug dich, statt eine dritte vorzuschlagen.

## Definition of Done

Nach zwei gescheiterten Prüfrunden nennt der Workflow deine Entscheidung als nächsten Schritt, auch nach Sitzungswechsel und im Auto-Modus.

## Wie geprüft wird

Tests belegen Rückfrage, sonst unverändertes Verhalten, einmaliges Zählen doppelt gemeldeter Runden und die Anleitung; die Token-Ersparnis zeigt erst eine spätere Nachmessung.

## Kritische Anmerkungen

- Keine harte Sperre: eine dritte Prüfrunde bleibt möglich, nur der Vorschlag ändert sich, wie im Ticket gewünscht.
- Nach deinem „weiter“ bleibt die Rückfrage sichtbar, bis die Zusatzrunde ein Ergebnis liefert (bekannte Grenze).
- Die Nachmessung kann erst später im Epic erscheinen, falls bis zur Auslieferung kein neues Issue geprüft wurde.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
