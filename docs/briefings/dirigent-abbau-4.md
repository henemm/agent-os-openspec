---
spec_file: docs/specs/fast/dirigent-abbau-4.md
spec_sha256: 909c8e94bfd52c3751d6477f13418348c15a7574ed3f513fb7ed01502cc412ef
spec_frozen_sha256: fbdfe18353aa30eb52d712784cdcab4c9133edb58147f655688f679badf54fbf
---

# PO-Briefing: dirigent-abbau-4

- **Spec:** docs/specs/fast/dirigent-abbau-4.md
- **Issue:** #1617
- **Erstellt:** 2026-12-25

## Was gebaut wird

Der seit 18.12. stillstehende alte Dirigenten-Dienst samt Befehl /dirigent wird restlos gelöscht, Auslastung, Messung und Rechner bleiben.

## Sichtbare Änderung

- **Heute:** Der Befehl /dirigent existiert noch, obwohl der Dienst angehalten ist. Die Anleitung beschreibt Dienst und Nutzungslimit.
- **Danach:** /dirigent wird nicht mehr angeboten; die Anleitung erwähnt weder Dienst noch Befehl.
- **Was wegfällt oder schlechter wird:** Der Befehl /dirigent, der Dienst-Hook beim Sitzungsstart, das Dienst-Skript und die Nutzungslimit-Absätze in der Anleitung. Nichts, was derzeit läuft.

## Definition of Done

Kein alter Dienst und kein /dirigent mehr vorhanden, Auslastung und Leitstand-Wartestellen laufen, Testsuite grün, Version veröffentlicht, Issue geschlossen.

## Wie geprüft wird

Ein neuer Test belegt die Löschungen, die Suite und echte Aufrufe belegen die bleibenden Teile; Anleitungstexte prüft kein Test.

## Kritische Anmerkungen

- Dass die Anleitung Dienst, Befehl und Limit-Absätze nicht mehr nennt (AC-4), ist ohne Test, nur per Durchsicht prüfbar.
- Parallel löscht #1615 andere Befehle; gemeinsame Zähltests können kollidieren, deshalb vorher den neuesten Stand holen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
