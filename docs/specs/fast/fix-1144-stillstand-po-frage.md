# Mini-Spec: Stillstand ohne Aufgabennummer erreicht den PO (#1144)

Problem: Eine Störung ohne eigene Aufgabennummer (`stillstand`, `fehler`) führt nach drei
Fragesitzungen ohne Ergebnis zu keiner Frage an den PO (`ohne_issue`), danach bleibt es still.

Lösung: Solche Störungen bekommen ein Anker-Issue. Epic: das Epic-Issue. Kette: das erste
offene Glied. Dorthin gehen Ergebnis und Schlussfrage; der Fall steht danach als
„wartet auf dich“ in `wartet.json`, `stand.json` und Lagebild. Kein Telegram (PO 2026-12-13).

## Scope

- `core/hooks/dirigent_stoerung.py`, `dirigent_dienst.py`, `dirigent_lagebild.py` (etwa 70 Zeilen).
- `docs/dirigent.md`, `CHANGELOG.md`, `.claude-plugin/plugin.json`.
- `tests/test_dirigent_stillstand_1144.py` (neu).

## Acceptance Criteria

- **AC-1:** Given ein Epic-Auftrag mit `stillstand` / When drei Fragesitzungen ohne Ergebnis enden / Then steht genau eine Schlussfrage am Epic-Issue, auch nach weiteren Läufen, ohne Telegram.
- **AC-2:** Given eine Kette ohne Epic mit `stillstand` / When drei Fragesitzungen ohne Ergebnis enden / Then steht genau eine Schlussfrage am ersten offenen Glied der Kette.
- **AC-3:** Given eine gestellte Schlussfrage oder offene Frage am Anker / When der Lauf endet / Then enthalten `wartet.json`, `stand.json` und Lagebild genau einen Eintrag „wartet auf dich“ für das Anker-Issue.
- **AC-4:** Given eine Störung ohne Nummer mit Anker / When eine Fragesitzung geschlossen wird / Then landet ihr Ergebnis als Kommentar am Anker-Issue, nicht mehr „kein Issue“.
- **AC-5:** Given die Schlussfrage am Anker / When sie gestellt wird / Then nennt der Text „Vorhaben steht still“ und „nochmal“, bittet das Issue nicht zu schließen und fordert nie zum Schließen auf.
- **AC-6:** Given ein Kommentar „nochmal“ am Anker nach der Schlussfrage / When der nächste Lauf die Störung noch sieht / Then startet eine neue Fragesitzung mit Anlauf 1.
- **AC-7:** Given ein Altbestand-Eintrag mit `ohne_issue` und `issue: ""` / When der nächste Lauf die Störung noch sieht / Then wird die Schlussfrage am Anker nachgeholt.
- **AC-8:** Given eine gefragte Kette, deren Anker-Glied inzwischen geschlossen ist / When die Störung weiter besteht / Then wird einmal am neuen ersten offenen Glied gefragt und die Wartezeile hängt nicht am geschlossenen Issue.
- **AC-9:** Given eine Störung `fehler` (Soll/Ist nicht ermittelt) mit Schlussfrage / When der Lauf wegen Ausfalls endet / Then bleibt der bisherige Stand von `wartet.json` erhalten und der Anker-Eintrag kommt einmal dazu.
- **AC-10:** Given ein Kettenauftrag, dessen Issue-Status nicht lesbar ist / When die Schlussfrage fällig ist / Then wird nichts gesendet oder als erschöpft markiert und der nächste Lauf versucht es erneut.

## Umsetzung

- Anker im Störungs-Eintrag ablegen (`issue` plus Merker `anker`); Kommentar, Schlussfrage und
  „nochmal“ nutzen dasselbe Issue. Geschlossener Anker: `erschoepft` verwerfen, neu verankern.
- Fehlerpfad ohne Soll: Glieder per `issue_status` lesen; nicht lesbar = noch kein Anker.
- `ohne_issue` sperrt nicht, es unterdrückt nur die wiederholte Protokollzeile.
- Lagebild `GRUENDE` um `stillstand` und `fehler` ergänzen.

## Was darf sich nicht ändern

- Störungen mit Aufgabennummer: Ablauf und Fragetext `PO_FRAGE` bleiben unverändert.
- Pseudo-Auftrag `wiederholung` (ohne Epic und Glieder) bleibt bei der Protokollzeile.
- PO-Fälle (`abnahme_po`, `epic_po`) bleiben unverändert.

## Nicht Teil dieser Änderung

- Fehlalarm selbst (#1077).
- Störungen mit Aufgabennummer nach der Schlussfrage zusätzlich in `wartet.json` führen.

## Test Plan

- Je AC ein Test in `tests/test_dirigent_stillstand_1144.py` mit den Attrappen aus `tests/test_dirigent_po_943.py`, zuerst rot.
- Keine manuellen Tests.

## Definition of Done

- [ ] AC-1 bis AC-10 durch Tests belegt, gesamte Testsuite grün.
- [ ] Anleitung, CHANGELOG und Versionsnummer angepasst.
