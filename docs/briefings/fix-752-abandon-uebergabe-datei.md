---
spec_file: docs/specs/fast/fix-752-abandon-uebergabe-datei.md
spec_sha256: 4c0950dbbd31df56636ee0af062d98fbb5526bacf737c2dae978bacbc4fed916
spec_frozen_sha256: 5bdf444ce6a5b7506b4340da29cb8e6e47a68dfe9a8d166939659fd49cad1ad2
---

# PO-Briefing: fix-752-abandon-uebergabe-datei

- **Spec:** docs/specs/fast/fix-752-abandon-uebergabe-datei.md
- **Issue:** #752
- **Erstellt:** 2026-12-21

## Was gebaut wird

Beim Abbrechen eines Arbeitsablaufs bleibt keine ungenutzte Übergabe-Notiz mehr liegen.

## Sichtbare Änderung

- **Heute:** Wird ein Ablauf abgebrochen, bleibt seine Übergabe-Notiz als verwaiste Datei liegen.
- **Danach:** Die Notiz wird mit entfernt, ebenso wenn die Aufgabe anderswo erledigt wurde. Die Anleitung nennt zusätzlich „no“ und „off“ als Abschalter.
- **Was wegfällt oder schlechter wird:** Die Übergabe-Notiz eines abgebrochenen Ablaufs lässt sich nicht mehr nachlesen.

## Definition of Done

Nach einem Abbruch ist die eigene Notiz weg, fremde bleiben, und die korrigierte Anleitung ist veröffentlicht.

## Wie geprüft wird

Automatische Tests prüfen beide Abbruchwege; die Anleitung und das Weiterlaufen bei Löschfehlern bekommen keinen neuen Test.

## Kritische Anmerkungen

- Zusätzlich zum Ticket wird auch beim anderswo erledigten Abschluss aufgeräumt; gleicher Fehler, gleiche Stelle.
- Die Anleitungs-Korrektur lässt sich nur durch Lesen prüfen.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
