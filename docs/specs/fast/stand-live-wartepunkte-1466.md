# Mini-Spec: Wartepunkte nach dem Leeren kommen aus dem Live-Zustand, nicht aus der Stand-Datei (#1466)

Abgeteilt aus #1459. Berührt `herdr_kontext.py` (Stand-Sicherung #1178); #1459 ändert diese Datei nicht (nur Wartehinweis-Prüfung und eigene Testdatei, Absprache mit t88 geprüft).

## Problem

Die Stand-Sicherung bittet die Sitzung, „Offenes“ in die Stand-Datei zu schreiben. Dort landen Sätze wie „wartet auf dein approved“. Nach `/clear` übernimmt der Leitstand sie als Wahrheit und wiederholt sie, obwohl der PO sie längst in der Sitzung beantwortet hat.

## Acceptance Criteria

- **AC-1:** Given eine Sitzung wird geleert, When der Auftrag nach dem Leeren gebaut wird, Then enthält er den Satz, dass Wartepunkte und offene Fragen an den PO anderer Sitzungen in der Stand-Datei veraltet sind und nicht übernommen werden, und die Anweisung zur Stand-Sicherung verbietet, solche Punkte in den Stand zu schreiben.
- **AC-2:** Given andere Terminals des Projekts zeigen laut `hc ls --json` in diesem Moment den Status `blocked` (App `openspec`), When der Auftrag gebaut wird, Then hängt er einen Abschnitt „Wartepunkte laut hc (jetzt)“ an, der genau diese Terminals mit Adresse und ihren `openspec.frage.*`-Labels nennt; das eigene Terminal und nicht wartende Terminals fehlen.
- **AC-3:** Given kein Terminal wartet oder `hc ls` ist nicht lesbar, When der Auftrag gebaut wird, Then nennt der Abschnitt „keine Wartepunkte laut hc“ bzw. „nicht ermittelbar“ und der Helfer läuft normal weiter (fail-open); ein in der Stand-Datei vermerkter, erledigter Punkt erscheint nirgends als Wartepunkt.

## Scope

- **Affected Files:** `core/hooks/herdr_kontext.py` (neue Funktion `_live_wartepunkte`, Erweiterung von `_auftrag` und der beiden Stand-Anweisungen), `tests/test_herdr_kontext_wartepunkte_1466.py`, `changes/1466-stand-live-wartepunkte.md`.
- **Estimated Changes:** ~40 LoC App-Code. Keine neuen Berechtigungen, Abhängigkeiten oder Umgebungsvariablen.

## Test Plan

Fake-`hc` mit `ls --json` (zwei wartende, eine laufende, eigenes Terminal) und Stand-Datei mit „wartet auf approved“: Auftrag nennt nur die live wartenden, nicht den Stand-Punkt (AC-1/2); `hc ls` liefert Müll oder Exit 1 (AC-3); Anweisungstext enthält das Verbot (AC-1).

## Definition of Done

- [ ] Jede AC durch automatischen Test belegt
- [ ] Betroffene Tests (`test_herdr_kontext_1178.py`) grün
- [ ] Veröffentlicht (Notizdatei, `release.yml`)
