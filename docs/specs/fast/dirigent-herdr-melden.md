# Mini-Spec: Neuer Dirigent 2/6 – Fragen und Stillstand als „Needs you“ (#1151)

Teil von #1149, baut auf #1150 auf. Der neue Dirigent meldet seinen eigenen Zustand per
OSC 7501 (`msg` Base64) und steht unter „Needs you“, wenn er den PO braucht. Der alte bleibt
unverändert.

Belegt vorab (17.12.2026, echte Claude-Sitzungen): offene Frage → `blocked` mit Fragetext;
laufender Hintergrundbefehl → `working` („1 shell still running“).

„Die Antwort im Terminal wirkt“ heißt: im Terminal, das fragt. Fragen einer Aufgaben-Sitzung
beantwortet der PO in ihrem Terminal (der Dirigent nennt es), Fragen des Dirigenten im Terminal
des Dirigenten. Das folgt aus bestehenden PO-Vorgaben, keine neue Entscheidung: „herdr zeigt an und
startet, tippt aber nie in eine Sitzung“ (globale Regeln des PO) und „Freigaben tippst du weiterhin
selbst, in der Sitzung der Aufgabe“ (`docs/dirigent.md`, „Was er von dir braucht“).
Fremd belegende Sitzungen werden bei Fragen gemeldet, aber nicht auf Ruhe überwacht: Sie führt
nicht dieser Dirigent.

## Acceptance Criteria

- **AC-1:** Given das Programm läuft und niemand braucht den PO / When eine Runde endet / Then meldet es `working`; die Meldung wird nur bei Änderung neu gesendet und `msg` ist Base64-kodiert.
- **AC-2:** Given eine Sitzung zu einer Aufgabe des Epics (eigene oder fremd belegende) steht auf `blocked` oder `error` / When neu geplant wird / Then meldet das Programm `blocked` mit Aufgabennummer, Terminal und dem Text der Frage; ist sie beantwortet, meldet es wieder `working`.
- **AC-3:** Given eine Aufgabe startet nach den erlaubten Versuchen nicht mehr / When das Programm das feststellt / Then meldet es `blocked`; tippt der PO eine Zeile in das Terminal des Programms, gelten die Versuche neu, die Aufgabe startet und der Status ist wieder `working`.
- **AC-4:** Given eine eigene Sitzung ruht 15 Minuten lang bei offener Aufgabe / When neu geplant wird / Then meldet das Programm `blocked` mit Nummer und Terminal; arbeitet sie wieder oder tippt der PO eine Zeile, endet die Meldung (die Frist beginnt neu).
- **AC-5:** Given eine Sitzung steht auf `working` (auch nur wegen eines Hintergrundbefehls) / When weniger als 3 Stunden seit dem letzten Statuswechsel vergangen sind / Then entsteht keine Meldung; ab 3 Stunden meldet das Programm sie als vermutlich hängend.
- **AC-6:** Given es liegt keine Aufgabennummer vor (Epic ohne startbare Aufgabe seit 15 Minuten, `hc`/GitHub seit 15 Minuten unlesbar, Epic nicht führbar) / When das Programm läuft oder startet / Then meldet es `blocked` mit verständlichem Grund; bei Verweigerung am Start prüft es nach einer Eingabe erneut.
- **AC-7:** Given alle Aufgaben sind erledigt / When das Programm endet / Then meldet es `done` und hält im Terminal offen, bis der PO eine Zeile tippt; ohne Terminal-Eingabe (Tests, Pipe) endet es sofort.
- **AC-8:** Given echte Terminals der Herdr-App (Aufgabenliste und Aufgaben-Sitzung als Ersatz) / When das Programm eine Rückfrage braucht und der PO antwortet / Then steht es sichtbar unter „Needs you“ und danach wieder auf `working`; Beleg als Kommentar in #1151.

## Was darf sich nicht ändern

- Alter Dirigent, Server, iMac, fremde Sitzungen. Verhalten aus #1150 (Start, Beenden, Verweigern).

## Manuelle Test-Schritte

1. Keine für den PO; Beleg durch AC-8.

## Inline-Test (wird während Implementierung geschrieben)

- [ ] `tests/test_dirigent_herdr_1151.py` mit Ersatz-`hc` und Ersatz-Aufgabenliste für AC-1 bis AC-7

## Scope

- Neu `core/hooks/dirigent_meldung.py` (Gründe, Statusmeldung, Eingabe), kleine Änderungen an
  `core/hooks/dirigent_herdr.py`; Tests, `docs/dirigent.md`, CHANGELOG, Version.
- Nicht: Abnahme (#1152), Plätze und weitere Rechner (#1153), Erprobung und Umstellung.

## Test Plan

- `pytest -n 4 tests/test_dirigent_herdr_1151.py tests/test_dirigent_herdr_1150.py`, danach volle Suite.
- Echter Lauf in der Herdr-App (AC-8).

## Definition of Done

- AC-1 bis AC-8 belegt, Testlauf grün, neue Version veröffentlicht.
