# Mini-Spec: Neuer Dirigent 1/6 – ein Epic in Herdr abarbeiten (#1150)

Teil von #1149; Zuschnitt vom PO am 17.12.2026 freigegeben. Neues Programm ohne Sprachmodell
`core/hooks/dirigent_herdr.py <Repo> '#<Epic>'`, das als eigenes Terminal der neuen Herdr-App
läuft (eines je Epic). Der alte Dirigent bleibt unverändert.

## Acceptance Criteria

- **AC-1:** Given ein Epic mit Unter-Issues und „wartet auf #N“ / When das Programm läuft / Then startet es genau eine lokale Claude-Sitzung für die erste bereite Aufgabe in Epic-Reihenfolge (Regel wie `dirigent._bereit`), und erst nach deren Abschluss die nächste.
- **AC-2:** Given ein lebendes Terminal trägt die Aufgabe als Label (eigenes Label oder `openspec.ticket` im selben Repo, also auch eine Nachfolgerin ohne Epic-Label) / When neu geplant wird / Then gilt die Aufgabe als belegt und wird nicht gestartet; nach dem Ende des Terminals ist sie frei.
- **AC-3:** Given eine laufende Sitzung des Programms / When das Programm endet und neu gestartet wird / Then lebt die Sitzung weiter (`--outlive-parent`), wird über ihr Label wiedergefunden und nicht doppelt gestartet.
- **AC-4:** Given das Epic (oder eine seiner Aufgaben in einer Kette) ist beim alten Dirigenten angemeldet, oder ein anderes lebendes Terminal führt dasselbe Epic / When das Programm startet / Then verweigert es mit verständlichem Grund und startet nichts. Ist nicht prüfbar, ob der alte Dirigent es führt (Lagebild fehlt oder veraltet), verweigert es ebenfalls.
- **AC-5:** Given eine selbst gestartete Sitzung meldet 3 Minuten lang weder Status noch Workflow-Label / When die Startfrist abläuft / Then wird sie beendet und einmal neu gestartet; nach dem zweiten Start ohne Abschluss startet die Aufgabe nicht mehr und das Programm sagt das in einer Zeile.
- **AC-6:** Given das Issue einer selbst gestarteten Sitzung (oder ihrer nachweislichen Übergabe-Nachfolgerin) ist geschlossen und die Sitzung steht seit mindestens 60 Sekunden auf `idle` oder `done` / When neu geplant wird / Then beendet das Programm sie; fremde Terminals beendet es nie.
- **AC-7:** Given `hc` oder GitHub antwortet nicht lesbar / When eine Runde läuft / Then wird in dieser Runde nichts gestartet und nichts beendet.
- **AC-8:** Given ein echtes Wegwerf-Epic und echte Claude-Sitzungen in der Herdr-App / When das Programm läuft / Then werden zwei Aufgaben nacheinander abgearbeitet; der Ablauf ist als Kommentar in #1150 belegt.

## Was darf sich nicht ändern

- Alter Dirigent (`dirigent.py`, `dirigent_dienst.py`), Server und iMac; fremde Sitzungen.

## Manuelle Test-Schritte

1. Keine für den PO; Beleg durch AC-8.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_herdr_1150.py` mit Ersatz-`hc` und Ersatz-Aufgabenliste für AC-1 bis AC-7

## Scope

- Neu: `core/hooks/dirigent_herdr.py`, `tests/test_dirigent_herdr_1150.py`; Abschnitt in `docs/dirigent.md`, CHANGELOG, Version.
- Nicht: Fragen und Stillstand melden (#1151), Abnahme (#1152), Plätze und weitere Rechner (#1153), Erprobung und Umstellung.

## Definition of Done

- AC-1 bis AC-8 belegt, Testlauf grün, neue Version veröffentlicht.

## Test Plan

- `pytest -n 4 tests/test_dirigent_herdr_1150.py`, danach volle Suite.
- Echter Lauf in der Herdr-App mit Wegwerf-Epic (AC-8).
