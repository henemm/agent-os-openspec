---
spec_file: docs/specs/fast/fix-1445-alte-hook-eintraege.md
spec_sha256: 2c82e362624dd74671b2756d1aa91f0c594b7f2242f013b2226a826ca2612280
spec_frozen_sha256: af9dd29ae1940cc75604f80c8da663c449074447dc45e7cd82668cd738d8f2e1
---

# PO-Briefing: fix-1445-alte-hook-eintraege

- **Spec:** docs/specs/fast/fix-1445-alte-hook-eintraege.md
- **Issue:** #1445 (zusammen mit #1444)
- **Erstellt:** 2026-12-22

## Was gebaut wird

Das Einrichtungswerkzeug entfernt alte, wirkungslose Hook-Einträge aus den Projekteinstellungen und lässt alles andere unangetastet.

## Sichtbare Änderung

- **Heute:** Alte Einträge (im Buchführungs-Projekt 28) bleiben stehen und verursachen Hook-Fehler beim Sitzungsstart.
- **Danach:** Sie sind nach dem Einrichtungslauf weg; eigene Hooks und übrige Einstellungen bleiben.
- **Was wegfällt oder schlechter wird:** Nichts.

## Definition of Done

Veröffentlicht, auf dem iMac im Buchführungs-Ordner gelaufen, keine alten Einträge mehr, Sitzung startet ohne Hook-Fehler, beide Tickets geschlossen.

## Wie geprüft wird

Automatische Tests prüfen Entfernen, Erhalten eigener Einträge, Wiederholbarkeit und unlesbare Dateien; der iMac-Lauf bleibt manuelle Abnahme.

## Kritische Anmerkungen

- Klarstellung K-1: Jeder Eintrag mit dem Platzhalter-Pfad zu den Hooks gilt als alt, auch als Argument oder ohne Dateiendung.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
