---
spec_file: docs/specs/fast/fix-815-doppelte-nachfolge.md
spec_sha256: 20561528606e5816d0d978699f72a7d5d0b2733a5f5e64011209b6e0cb5e4425
spec_frozen_sha256: 68e2c06ab403082a6614ff8865fb82dfa8657b7c37f8f62f6b616ce73f05dd20
---

# PO-Briefing: fix-815-doppelte-nachfolge

- **Spec:** docs/specs/fast/fix-815-doppelte-nachfolge.md
- **Issue:** #815
- **Erstellt:** 2026-12-08

## Was gebaut wird

Eine Sitzung, die ihre Arbeit schon übergeben hat, startet keine zweite Nachfolgerin mehr.

## Definition of Done

Nach einer Übergabe meldet ein erneuter Startversuch derselben Sitzung „schon übergeben“, und es läuft nur eine Nachfolgerin.

## Wie geprüft wird

Tests stellen den Vorfall nach und prüfen erste Übergabe, Weitergabe durch die Nachfolgerin und Cloud; echte Startumgebung wird nicht geprüft.

## Kritische Anmerkungen

- Die Frage aus dem Ticket, ob eine bereits laufende Sitzung erkannt wird, löst die Spec anders: Doppelstart wird vorher verhindert.
- Die Sperre, die den Befehl über eine Kurzform übersah, bleibt bewusst lückenhaft, gemäss Leitlinie keine neue Abwehr.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
