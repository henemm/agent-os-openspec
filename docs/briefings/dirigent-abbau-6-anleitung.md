---
spec_file: docs/specs/fast/dirigent-abbau-6-anleitung.md
spec_sha256: d1f3d7fb3247a9259e784043dce3d842abffbc75ce1ad679f6b3caca8f98c6da
spec_frozen_sha256: 66dc83ec9189174f7ac380c59067199ad0ad87f26da9b7fcf285676784e918a0
---

# PO-Briefing: dirigent-abbau-6-anleitung

- **Spec:** docs/specs/fast/dirigent-abbau-6-anleitung.md
- **Issue:** #1619
- **Erstellt:** 2026-12-25

## Was gebaut wird

Die Bedienungsanleitung beschreibt nur noch den heutigen Ablauf ohne Dirigent; die alte Dirigent-Anleitung entfällt.

## Sichtbare Änderung

- **Heute:** Eine eigene Dirigent-Anleitung existiert; die Bedienungsanleitung hat einen Absatz „Ganze Vorhaben“.
- **Danach:** Die Bedienungsanleitung enthält Rechnerdatei, Auslastung, Wartestellen, Label-Vertrag und den Abschnitt „Heutiger Standard“ (Leitstand je Projekt, eine Sitzung je Ticket).
- **Was wegfällt oder schlechter wird:** Die Datei der Dirigent-Anleitung und der Absatz „Ganze Vorhaben“ entfallen; der Dirigent bleibt nur als ein Satz Historie.

## Definition of Done

Die Dirigent-Anleitung ist weg, die Bedienungsanleitung zeigt den heutigen Ablauf, und #1161 sowie Epic #1156 sind mit Begründung geschlossen.

## Wie geprüft wird

Automatische Tests prüfen Dateien und Inhalte der Anleitung; die Issues in henemm-infra und das Schliessen werden nur per Kommentar belegt.

## Kritische Anmerkungen

- Die Definition of Done der Spec nennt die henemm-infra-Aufgaben (AC-5) nicht ausdrücklich; sie sind nur per Kommentar prüfbar.
- Zusätzlich zur Anfrage wird auch die Workflow-Anleitung angepasst; unkritisch.

## Freigabe-Frage

Keine – Ampel gruen.

## Ampel

Ampel: gruen
