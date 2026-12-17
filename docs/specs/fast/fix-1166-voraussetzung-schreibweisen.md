# Mini-Spec: Randschreibweisen der Zeile „Voraussetzung: #N“ (#1166)

Baut auf `dirigent.vorgaenger_refs` aus #1146 auf. Die Umsetzung beginnt erst, wenn #1146 gemergt
und dieser Zweig nachgezogen ist; die Funktion wird hier nicht neu angelegt.

## Scope

Nur die Erkennung der Vorgänger-Verweise in `core/hooks/dirigent.py` samt Test, Changelog und
Versionsnummer. Keine neuen Schreibweisen für „wartet auf“ und „blocked by“.

## Acceptance Criteria

- **AC-1:** Given „Voraussetzungen: #69 (Modell `foo()`) + #70“ mit Klammern in der Klammer / When die Verweise gelesen werden / Then zählen #69 und #70, Nummern im Klammertext nicht.
- **AC-2:** Given „Voraussetzung: **#12**“, „Voraussetzung: [#12](url)“ oder „Voraussetzung: Issue #12“ / When die Verweise gelesen werden / Then zählt genau #12, eine Nummer im Linkziel nicht.
- **AC-3:** Given eine Aufzählung mit „sowie“ oder „&“ wie „Voraussetzungen: #5 sowie #6 & #7“ / When die Verweise gelesen werden / Then zählen alle aufgeführten Nummern.
- **AC-4:** Given „Voraussetzungen: #69 – Listener läuft + #70“ mit Gedankenstrich-Text / When die Verweise gelesen werden / Then zählen #69 und #70; ohne Trennwort nach dem Text nur #69.
- **AC-5:** Given „Keine Voraussetzung: #12“ (auch fett, „keine offene“ oder „keine weiteren Voraussetzungen“) / When die Verweise gelesen werden / Then entsteht kein Vorgänger.

## Was darf sich nicht ändern

- Alle Fälle aus `tests/test_dirigent_wartet_1146.py` bleiben grün.
- „wartet auf #N“ und „blocked by #N“ werden wie bisher gelesen.
- Spätere Erwähnungen im Fließtext („… Danach #10.“) zählen nicht.

## Test Plan

Automatisiert mit pytest: je Schreibweise ein Test, zuerst rot, dann grün; dazu die bestehenden
Tests aus #1146 unverändert.

## Definition of Done

Alle Tests grün, Gegenprüfung bestanden, veröffentlicht; Issue #1166 geschlossen.

## Manuelle Test-Schritte

1. Keine; alles ist automatisiert geprüft.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_voraussetzung_1166.py`: je Schreibweise ein Test (AC-1 bis AC-5)
