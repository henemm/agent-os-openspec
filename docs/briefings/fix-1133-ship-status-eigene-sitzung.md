---
spec_file: docs/specs/fast/fix-1133-ship-status-eigene-sitzung.md
spec_sha256: 1acd52a2ca90b8aa72ed14809cbeb41812b3caf84c897da418fe92949a3978f9
spec_frozen_sha256: 6c273a3145cfd621b37d5f2f4d874fbf52ed8434fcfe7213dd5d2d0dd00899c3
---

# PO-Briefing: fix-1133-ship-status-eigene-sitzung

- **Spec:** docs/specs/fast/fix-1133-ship-status-eigene-sitzung.md
- **Issue:** #1133
- **Erstellt:** 2026-12-21

## Was gebaut wird

Eine Auslieferungsmeldung ohne Angabe trifft nur noch eigene Vorgänge, und die Ticketnummer findet Vorgänge auch ohne Namensnennung.

## Sichtbare Änderung

- **Heute:** Eine Meldung „ausgeliefert“ ohne Angabe kann in einem fremden Vorgang landen.
- **Danach:** Sie trifft nur Vorgänge der eigenen Sitzung oder passend zum Arbeitszweig (auch übergebene), sonst Abbruch mit Hinweis auf Nummer oder Name.
- **Was wegfällt oder schlechter wird:** Ältere abgeschlossene Vorgänge ohne Sitzungsvermerk und passenden Zweig brauchen Nummer oder Name. Ist eine andere Ticketnummer vermerkt, zählt die Nummer im Namen nicht mehr.

## Definition of Done

Ohne laufenden Vorgang wird nie ein fremder beschrieben, und die Ticketnummer findet den Vorgang auch ohne Nummer im Namen.

## Wie geprüft wird

Automatische Tests stellen fremde, eigene und übergebene Vorgänge samt Hauptzweig nach; echte parallele Sitzungen werden nicht erprobt.

## Kritische Anmerkungen

- Vorrang des Arbeitszweigs vor dem Sitzungsvermerk ist beschrieben, aber von keinem Abnahmekriterium ausdrücklich geprüft.
- Passen mehrere eigene abgeschlossene Vorgänge, ist nicht festgelegt, welcher die Meldung erhält.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
