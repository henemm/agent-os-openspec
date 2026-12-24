---
spec_file: docs/specs/fast/prune-nach-update-751.md
spec_sha256: 939f49ac72cd2beac9efda0ce320dddbcd992b3502db8fb94abf0be0e0f08cbc
spec_frozen_sha256: f4c525b203f984cac5deecb5bc4355c33f4a5d8eabbc8594d01f3c54938f4125
---

# PO-Briefing: fix-751-prune-nach-update

- **Spec:** docs/specs/fast/prune-nach-update-751.md
- **Issue:** #751
- **Erstellt:** 2026-12-24

## Was gebaut wird

Beim Plugin-Update werden veraltete Installationseinträge im selben Lauf entfernt, nicht erst beim nächsten Lauf.

## Definition of Done

Nach einem Update mit neuer Version ist der verwaiste Eintrag sofort weg, die Änderung des Updates bleibt erhalten, und die Tests sind grün.

## Wie geprüft wird

Automatische Tests mit einem Fake-Update decken Update-mit-Änderung, unveränderte Datei, Änderung beim Schreiben und deaktiviertes Aufräumen ab; echte Plugin-Updates nicht.

## Kritische Anmerkungen

- Eine bestehende Prüfung ändert ihre Bedeutung: Änderungen während des Updates bleiben erhalten, aber der verwaiste Eintrag wird trotzdem entfernt (im Auftrag vorab genannt).
- Keine weiteren Funde: Anfrage ist gedeckt, kein Zusatz, jede Anforderung hat einen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
