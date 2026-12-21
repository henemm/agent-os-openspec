---
spec_file: docs/specs/fast/issue-1371-projektbloecke.md
spec_sha256: 829c81f7a120c7a88cb034d7f1122a4e91c8e0f528ef2f49745e7cef26d1f58c
spec_frozen_sha256: cc9c5adee7086925c7af26f0ca35ec9e3891a0f15324c913f2fae3a05692ff18
---

# PO-Briefing: issue-1371-projektbloecke

- **Spec:** docs/specs/fast/issue-1371-projektbloecke.md
- **Issue:** #1371
- **Erstellt:** 2026-12-21

## Was gebaut wird

Jedes Projekt steht in der Übersicht als eigener, eingeklappt gleich hoher Block mit zwei Zeilen.

## Sichtbare Änderung

- **Heute:** Projekte gehen ineinander über, sind verschieden hoch, Zeilen werden teils abgeschnitten.
- **Danach:** Gerahmte Blöcke mit großem Projektnamen, zwei Zeilen und Fußzeile, etwa „+ 9 weitere Epics“. Ein Klick zeigt alle.
- **Was wegfällt oder schlechter wird:** Eingeklappt sind höchstens zwei Einträge sichtbar. Laut Entwurf entfallen die Wörter „Epic“ und „Unter-Epic“ unter dem Titel; die Nummer steht daneben. Der Aufklapp-Pfeil ruhender Projekte entfällt, und sie brauchen so viel Platz wie aktive.

## Definition of Done

Auf dem MacBook Pro sind eingeklappte Projektblöcke gleich hoch und klar getrennt, ohne abgeschnittene Zeilen, mit nur einem Rollbalken.

## Wie geprüft wird

Automatische Tests prüfen Höhe, Zeilenauswahl, Texte und Klappen; Rollbalken und Abschneiden belegt nur ein Fensterbild.

## Kritische Anmerkungen

- Bei drei wichtigen Epics bleibt eines verborgen; die Fußzeile meldet nur Fragen, keine arbeitenden Sitzungen.
- Fragen oder Sitzungen ohne Epic belegen die zweite Zeile, verdrängen also auch ein beauftragtes Epic.
- Warum heute Zeilen abgeschnitten werden und mehrere Rollbalken erscheinen, ist noch ungeklärt.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
