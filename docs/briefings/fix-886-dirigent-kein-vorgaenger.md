---
spec_file: docs/specs/fast/dirigent-kein-vorgaenger-886.md
spec_sha256: 2cf7c4701457d4f48fafcdc32f770ed4eb329968cea996511546ba1e9bfc9102
spec_frozen_sha256: b3bebe37a27b68f395233df163e61b0ac4343a506da78315d1c2a5eed581a041
---

# PO-Briefing: fix-886-dirigent-kein-vorgaenger

- **Spec:** docs/specs/fast/dirigent-kein-vorgaenger-886.md
- **Issue:** #886
- **Erstellt:** 2026-12-13

## Was gebaut wird

Der Dirigent startet Untersitzungen, ohne dass diese ihn als Vorgängerin behandeln und seinen Arbeitsbereich schließen.

## Definition of Done

Der Dirigent bleibt nach dem Start von Untersitzungen offen, echte Übergaben schließen die Vorgängerin weiterhin, Version 4.48.40 samt Changelog ist ausgeliefert.

## Wie geprüft wird

Automatische Tests prüfen die Startbefehle für Arbeitsbereich, Tab und Split mit und ohne Übergabe; das echte Zusammenspiel im Live-Betrieb prüfen sie nicht.

## Kritische Anmerkungen

- Nachlauf (Dirigent für Epic #690 neu starten, verwaisten Bereich schließen) ist manuell und ungetestet.
- Version und Changelog haben keinen eigenen automatischen Test.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
