# Cockpit: Antwort bleibt stehen, Auswahl ohne Treffer (#1269, #1268)

Zwei Fehler im Cockpit der Herdr-App (core/herdr-app/openspec-cockpit), dazu die offenen Punkte aus #1264.

## Acceptance Criteria

- **AC-1:** Hat der Leitstand die Nachricht fertig beantwortet (neuer Zug seit dem Senden, Antworttext gefunden), zeigt das Gespräch weiter die Antwort, auch wenn der Leitstand danach wieder arbeitet; „arbeitet“ steht nur am Empfänger.
- **AC-2:** Eine fertige Antwort wird gemerkt (gemeinsamer Mod-Zustand) und steht nach einem Neuladen des Cockpits wieder da, ohne dass der Bildschirm sie noch enthalten muss.
- **AC-3:** Eine Kachel mit Zahl 0 (oder ohne Zahl) lässt sich nicht als Auswahl einschalten; eine schon aktive Auswahl lässt sich weiter abschalten.
- **AC-4:** Passt die aktive Auswahl auf kein Projekt mehr, gelten von selbst wieder alle Projekte.
- **AC-5:** Eine aktive Auswahl ist über der Liste erkennbar und hat den Knopf „Alle anzeigen“.
- **AC-6:** Eingabefeld: Für eine Projektgruppe mit Anzeigename (z. B. „The Wild“ aus `anzeige`) erscheint genau ein Empfänger, und er ist der laufende Leitstand, sobald einer läuft (Test mit erfundenen Namen, Gruppe mit zwei Ordnern und einem laufenden Leitstand).
- **AC-7:** Rechte Leiste: Zu einem Ticket eines Repos der Gruppe (z. B. Repo `playground-x` unter dem Eintrag `issues` der Gruppe) liefert `issueRepos` das Repo, aus dem der Inhalt geladen wird; Test mit erfundenen Namen.
- **AC-8:** Unter-Epics stehen im Cockpit unter ihrem übergeordneten Epic, und Repos, die nicht im Eintrag `anzeige` stehen, bilden nie eine zusätzliche Zeile der Gruppe; Test mit erfundenen Namen. Ist ein Punkt schon erfüllt, steht ein Regressionstest dafür da; sonst wird er behoben.

## Testplan

Vor dem Bau rot: `tests/test_herdr_app_antwort_auswahl_1269.py` (node-Tests für AC-1 bis AC-5, der Fehler aus #1269 wird dort als „beantwortet, arbeitet danach weiter“ nachgestellt). AC-6 bis AC-8 als Tests in derselben Datei. AC-5 und die Anzeige zusätzlich im abgetrennten App-Lauf mit eigenen Daten (`herdr-app shot`).

## Nicht-Ziele

Kein neues Aussehen der Liste außer der Auswahlzeile; keine Änderung an Leitstand-Sitzungen von The Wild.
