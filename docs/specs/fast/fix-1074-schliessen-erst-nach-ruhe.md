---
entity_id: fix-1074-schliessen-erst-nach-ruhe
type: bugfix
created: 2026-12-17
status: draft
---

# Dirigent schließt Sitzungen mit Workflow erst nach Ruhe (#1074)

## Approval

- [ ] Approved

## Purpose

Ist eine Aufgabe geschlossen, schließt der Dirigent-Dienst das Fenster ihrer Sitzung nicht mehr sofort, sondern erst, wenn es nach der Regel aus #1071 zehn Minuten ruht. Damit geht keine laufende Arbeit, kein Hintergrundlauf und keine offene Frage verloren.

Ursache: `dirigent._sitzung_aktion` liefert `schliessen` allein aufgrund des Aufgabenstatus, `dirigent_dienst._ausfuehren` führt das sofort aus.

## Scope

- `core/hooks/dirigent_dienst.py`: `_ausfuehren` schließt bei `schliessen` nicht selbst, sondern merkt das Fenster zum Schließen vor.
- `core/hooks/dirigent_fenster.py`: neue Vormerkung; der Schließlauf behandelt vorgemerkte Fenster mit Workflow wie Fenster ohne.
- `docs/dirigent.md`, `CHANGELOG.md`, Version, Tests (`tests/test_dirigent_schliessen_ruhe_1074.py`; bestehende Tests, die sofortiges Schließen im Dienst erwarten, werden angepasst).
- Unverändert: `dirigent.plan()`, der Weg ohne Dienst (`dirigent.py plan` / `handoff --close-prev`, prüft selbst).

## Implementation Details

- Vormerken: Eintrag `rechner|pane` in `fenster.json` erhält `zu`, Aufgabe und Projekt der Sitzung. Kein Protokolleintrag, kein Schließaufruf. Erneutes Vormerken ändert nichts an der laufenden Ruhefrist.
- Schließlauf für vorgemerkte Fenster: Regeln 2 bis 9 aus `dirigent_fenster_ohne_workflow`. Die Nummer im Bereichsnamen muss nicht passen: Bei Sitzungen mit Workflow nennt die Sitzung selbst ihre Aufgabe, der Name ist nur beim Start vergeben und bleibt stehen, wenn dieselbe Sitzung die nächste Aufgabe übernimmt. In #1071 ist der Name dagegen der einzige Hinweis, deshalb gilt die Prüfung dort weiter für Fenster ohne Workflow. Die vom PO für #1074 genannten Ruhebedingungen (10 Minuten, kein Hintergrundlauf, keine offene Frage) gelten vollständig; mit der Namensprüfung bliebe ein solches Fenster für immer offen, obwohl es heute geschlossen wird.
- Der Eintrag bleibt, wenn die Sitzung ihr Token verliert, auch bei abweichendem Bereichsnamen. Nennt das Token eine andere Aufgabe, entfällt die Vormerkung.
- Der Schließlauf braucht keinen Auftrag mehr: auch das Fenster der letzten Aufgabe eines Auftrags wird geschlossen.
- Protokoll beim Schließen mit Art `schliessen` (Wiederholungsregel aus #916 zählt weiter); nach Erfolg Freigabe der Registrierung (#966).

## Known Limitations

- Ein Fenster mit offener Frage, Wartevermerk oder mehreren Sitzungen im Bereich bleibt offen, bis sich das ändert.
- Zwischen Abschluss der Aufgabe und Schließen liegen mindestens 10 Minuten.

## Definition of Done

- [ ] Jede Acceptance Criterion ist durch einen automatischen Test belegt
- [ ] Eine noch arbeitende Sitzung bleibt trotz geschlossener Aufgabe offen und verschwindet erst nach zehn Minuten Ruhe
- [ ] Regressionslauf grün

## Test Plan

- `pytest tests/test_dirigent_schliessen_ruhe_1074.py` (Attrappen für herdr und `gh`, nur erfundene Daten)
- Regression: alle `tests/test_dirigent*.py`

## Acceptance Criteria

- **AC-1:** Given eine Sitzung mit Workflow, deren Aufgabe geschlossen ist, und die arbeitet / When der Dienst beliebig viele Läufe ausführt / Then wird ihr Fenster nicht geschlossen, und nach Ende der Arbeit beginnt die Zehn-Minuten-Frist neu.
- **AC-2:** Given eine solche Sitzung mit Hintergrundlauf / When der Dienst auch nach mehr als 600 Sekunden läuft / Then bleibt das Fenster offen.
- **AC-3:** Given eine solche Sitzung mit offener Frage oder Wartevermerk / When der Dienst auch nach mehr als 600 Sekunden läuft / Then bleibt das Fenster offen.
- **AC-4:** Given eine solche Sitzung, die 600 Sekunden ununterbrochen ruht / When der Lauf kommt / Then wird genau dieser Arbeitsbereich einmal geschlossen, ein Protokolleintrag `schliessen` geschrieben und die Registrierung zur Freigabe vorgemerkt.
- **AC-5:** Given das Fenster ist vorgemerkt und der Auftrag inzwischen abgemeldet / When die Sitzung danach 600 Sekunden ruht / Then wird das Fenster trotzdem geschlossen.
- **AC-6:** Given ein vorgemerktes Fenster, dessen Sitzung inzwischen eine andere, offene Aufgabe bearbeitet oder dessen Aufgabe wieder geöffnet wurde / When die Ruhefrist um ist / Then wird nichts geschlossen.
- **AC-7:** Given das Schließen eines vorgemerkten Fensters scheitert / When der Lauf endet / Then ist der Exit-Code 1, der Fehler steht im Protokoll und der nächste Lauf versucht es erneut.
- **AC-8:** Given ein vorgemerktes Fenster, dessen Name eine frühere Aufgabennummer nennt, während die Sitzung laut Workflow die geschlossene Aufgabe führt / When sie 600 Sekunden ruht / Then wird es geschlossen.
