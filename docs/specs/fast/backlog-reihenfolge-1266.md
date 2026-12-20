# Mini-Spec: backlog-reihenfolge-1266 (Issue #1266)

Im Backlog des Cockpits lassen sich Issues und Epics umordnen und Issues einem Epic zuordnen, mit Maus
und Tastatur, mit Rückgängig. Die Reihenfolge wirkt: Der Vorschlag für das nächste Ticket richtet sich
danach. Bedienung und Texte: PO-Wahl vom 19.12.2026, **Entwurf A** (Kommentare in #1265, Bilder „Ziehen“
und „Zuordnen“).

## Scope

- In: reine Logik in neuer Datei `core/herdr-app/openspec-cockpit/reihenfolge.js`; Laden der Reihenfolge
  und Sortierung in `backlog.js`; Zeichnen, Ziehen, Tasten, Speichern in `main.js`; Eintrag in
  `scripts/herdr_app_cockpit.py` (`DATEIEN`); Auswahl in `core/hooks/next_suggestion.py`; ein Satz in
  `core/agents/leitstand.md` (samt Generat); Tests; `docs/bedienung.md`; `changes/1266-backlog-reihenfolge.md`.
- Out: neuer Dirigent (#1151 bis #1153) und jede Änderung an `dirigent*.py` (`_soll` übernimmt die
  Reihenfolge der Unter-Issues schon heute); Zuordnen über Projektgrenzen; Epics unter andere Epics hängen;
  `scripts/next-ticket.sh` in loose-ends (anderes Repo, eigenes Issue dort, siehe „Bekannte Grenzen“).
- Nebenwirkungen: Das Cockpit schreibt erstmals auf GitHub, nur Reihenfolge und Epic-Zuordnung. Neue Datei
  `backlog-reihenfolge.json` in einem privaten Daten-Repo. Keine neue Berechtigung, keine neue Abhängigkeit.
- Umfang: rund 370 Zeilen App-Code in 6 Dateien, über der Grenze von 250 Zeilen. Nicht geteilt, weil die
  Bedienung ohne Wirkung nur Anzeige wäre (Ziel des Issues).

## Wo die Reihenfolge liegt (weicht von der Analyse vom 19.12. ab)

| Ebene | Ort | Schreiben |
|---|---|---|
| Teile eines Epics | Reihenfolge der Unter-Issues auf GitHub | `reprioritizeSubIssue` |
| Epics eines Projekts, Issues ohne Epic | `backlog-reihenfolge.json` im privaten Repo `henemm/gate-audit-data`, eigener Zweig `backlog-reihenfolge` | `PUT contents` mit `sha` |
| Zuordnung | Eltern-Beziehung auf GitHub | `addSubIssue` (`replaceParent`), `removeSubIssue` |

- **Warum kein GitHub-Board:** iMac und Server haben kein Board-Recht (`project` fehlt, geprüft 20.12.2026),
  auch nicht zum Lesen; die Reihenfolge gälte dort nicht. Das Recht nachzutragen braucht je Rechner eine
  Anmeldung von Hand. Das Daten-Repo ist auf allen drei Rechnern mit vorhandenen Rechten erreichbar.
- Der frühere Einwand gegen eine Datei (gleichzeitige Änderungen überschreiben einander) entfällt: GitHub
  lehnt ein Schreiben mit veraltetem `sha` ab (409). Eigener Zweig, damit nichts anderes davon berührt wird.
- **Alternative:** Board, wenn die Rechte je Rechner einmal nachgetragen werden. Kein ADR kippt.
- Format: `{"version": 1, "epics": ["repo#nr", …], "ohneEpic": ["repo#nr", …]}`, je eine Liste über alle
  Projekte; die Reihenfolge eines Projekts ist die Teilfolge seiner Einträge.

## Was ändert sich

1. **Sortierung der Anzeige:** Epics und „Ohne Epic“ je Projekt: Einsortiertes zuerst in gespeicherter
   Folge, danach alles andere nach Priorität, dann Nummer. Teile eines Epics stehen in der Reihenfolge von
   GitHub (zweite Abfrage über die IDs der geladenen Epics); Unter-Epics bleiben wie heute vor den Issues.
2. **Beim ersten Umordnen** kommen der Eintrag und alle, die in seiner Gruppe darüber stehen, in die Datei.
   Einträge geschlossener oder inzwischen zugeordneter Issues werden beim Lesen ignoriert und beim nächsten
   Schreiben entfernt, aber nur, wenn ihr Repo vollständig geladen ist.
3. **Umordnen:** Zeile ziehen (Linie und Text zeigen das Ziel vor dem Loslassen), ⌥↑/⌥↓ auf der gewählten
   Zeile, rechts „↑ Höher“, „↓ Tiefer“, „Ganz nach oben“ und „Platz 1 von 4 in „Ohne Epic““. Nur innerhalb
   der eigenen Gruppe. Mit Filter gesperrt: „Reihenfolge ändern geht nur ohne Filter“.
4. **Zuordnen:** Issue auf ein Epic desselben Projekts bzw. zwischen dessen Teile ziehen, auf „Ohne Epic“
   ziehen (herausnehmen), oder Taste E bzw. „Epic zuordnen“: Auswahl mit Suchfeld „Epic in shop suchen“, das
   jetzige mit „jetzt hier“, dazu „Ohne Epic“. Geht auch mit Filter. Fremde Projekte nehmen nichts an.
   Über E landet das Issue am Ende des Epics.
5. **Rückgängig:** „Rückgängig ⌘Z“ in der Meldung nimmt die letzte Änderung zurück (vorheriges Epic und
   vorheriger Platz), einstufig, bis zur nächsten Änderung oder zum Neustart der App.
6. **Speichern:** Die Anzeige ändert sich sofort; bis zur Antwort ist keine zweite Änderung möglich. Vor dem
   Schreiben wird der Stand der betroffenen Gruppe neu gelesen. Weicht er ab (oder 409): nicht schreiben,
   neuen Stand zeigen. Schlägt das Schreiben fehl: Anzeige springt zurück, Meldung mit „Nochmal versuchen“.
   Besteht eine Änderung aus Zuordnen und Einreihen und scheitert nur das Einreihen, wird der wirkliche
   Stand neu geladen und gezeigt, nie der gewünschte.
7. **Gesperrt** ist Ändern, wenn GitHub nicht erreichbar oder die Reihenfolge nicht geladen ist; Umordnen
   außerdem in Projekten, deren Issues nicht vollständig geladen sind („Rest laden“).
8. **Vorschlag für das nächste Ticket (`next_suggestion.py`):**
   - Geschwister im selben Epic: Reihenfolge der Unter-Issues statt Meilenstein/Priorität.
   - Neue Stufe „Reihenfolge“ direkt nach den Epic-Geschwistern, nur aus Einsortiertem des eigenen Repos:
     erst die Epics in Folge, je Epic das erste freie Teil, dann „Ohne Epic“ in Folge. Mit gesetzter Spur
     nur Issues dieser Spur. Begründung: „steht im Backlog oben: <Titel>“.
   - Danach alles wie bisher. Datei fehlt, unlesbar oder keine Einträge: Verhalten wie heute (kein Fehler).
     Höchstens 10 Epics werden abgefragt, im bestehenden Zeitbudget.
9. **Leitstand (`leitstand.md`):** Was im Backlog oben steht, wird zuerst vorgeschlagen und gestartet;
   Reihenfolge geht vor Priorität.

## Texte, wörtlich

„Was oben steht, kommt als Nächstes dran.“ · „verschieben“ · „Epic zuordnen“ · „Reihenfolge“ · „↑ Höher“ ·
„↓ Tiefer“ · „Ganz nach oben“ · „Platz 1 von 4 in „Ohne Epic““ · „Reihenfolge ändern geht nur ohne Filter“ ·
„In „Bezahlen“ einordnen, Platz 2“ · „Epic in shop suchen“ · „jetzt hier“ ·
„#131 steht jetzt in „Bezahlen“, Platz 2.“ · „#131 gehört zu keinem Epic mehr.“ · „Rückgängig ⌘Z“ ·
„Nicht gespeichert: GitHub antwortet nicht. #131 steht wieder in „Ohne Epic“.“ · „Nochmal versuchen“ ·
„Inzwischen wurde die Reihenfolge woanders geändert. Du siehst jetzt den neuen Stand, #131 wurde nicht
verschoben.“ · „GitHub ist nicht erreichbar. Stand von 08:40 Uhr, Ändern ist gesperrt.“

## Acceptance Criteria

- **AC-1:** Given gespeicherte Reihenfolge und nicht einsortierte Einträge / When das Backlog gezeigt wird / Then steht Einsortiertes zuerst in dieser Folge, der Rest nach Priorität und Nummer, und Teile eines Epics stehen in der Reihenfolge von GitHub.
  - Test: `tests/test_backlog_reihenfolge_1266.py::test_sortierung`
- **AC-2:** Given eine Gruppe ohne gespeicherte Folge / When ein Eintrag umgeordnet wird / Then enthält die neue Liste ihn und alle darüber in der gezeigten Folge, und Einträge anderer Projekte behalten ihre Folge.
  - Test: `tests/test_backlog_reihenfolge_1266.py::test_erstes_umordnen`
- **AC-3:** Given ein Issue / When es zugeordnet, in ein anderes Epic verschoben oder herausgenommen wird / Then entsteht genau die passende GitHub-Änderung, Ziele in anderen Projekten werden abgelehnt.
  - Test: `tests/test_backlog_reihenfolge_1266.py::test_zuordnen`
- **AC-4:** Given eine gespeicherte Änderung / When Rückgängig gewählt wird / Then sind vorheriges Epic und vorheriger Platz wiederhergestellt.
  - Test: `tests/test_backlog_reihenfolge_1266.py::test_rueckgaengig`
- **AC-5:** Given das Speichern schlägt fehl oder der Stand wurde woanders geändert / When eine Änderung abgeschickt wird / Then zeigt die Liste den wirklichen Stand und die passende Meldung, und fremde Änderungen werden nicht überschrieben.
  - Test: `tests/test_backlog_reihenfolge_1266.py::test_fehler_und_konflikt`
- **AC-6:** Given das Backlog ist offen / When gezogen wird oder ⌥↑, ⌥↓, E, ⌘Z gedrückt werden / Then wirken Maus und Tastatur gleich; mit Filter ist nur Umordnen gesperrt, ohne GitHub alles; bestehende Tasten der anderen Ansichten bleiben unverändert.
  - Test: `tests/test_backlog_reihenfolge_1266.py::test_bedienung`
- **AC-7:** Given eine gespeicherte Reihenfolge / When nach dem nächsten Ticket gefragt wird / Then nennt der Vorschlag das oberste freie, auch vor einem mit höherer Priorität; ohne Datei bleibt der Vorschlag wie bisher.
  - Test: `tests/test_vorschlag_reihenfolge_1266.py::test_oberstes_zuerst`
- **AC-8:** Given Wegwerf-Issues in einem privaten Test-Repo / When Umordnen, Zuordnen, Verschieben, Herausnehmen, Rückgängig, Fehlerfall und gleichzeitige Änderung im echten Fenster durchgespielt werden / Then stimmt der Stand auf GitHub jeweils mit der Anzeige überein.
  - Test: Durchlauf-Protokoll und Bilder unter `docs/artifacts/backlog-reihenfolge-1266/`, danach Wegwerf-Issues geschlossen.

## Test Plan

- Unit (node über pytest wie `test_backlog_ansicht_1265.py`, GitHub-Antworten nachgestellt), zuerst rot.
- Bestehende Cockpit-Tests und die Tests zu `next_suggestion` (#589, #591, #610, #982, #1003) bleiben grün.
- Schreibweg als erster Bauschritt an Wegwerf-Issues erproben (API-Verhalten, `sha`-Konflikt, ⌘Z, Ziehen).

## Bekannte Grenzen

- Loose Ends: Das Backlog zeigt und speichert die Reihenfolge, der dortige Vorschlag (`next-ticket.sh`)
  sortiert weiter nach Priorität und eigenem Board, bis das eigene Issue in loose-ends umgesetzt ist.
- Der Vorschlag prüft weiter nur die ersten 100 offenen Issues eines Repos (wie bisher).

## Definition of Done

- Alle AC belegt, veröffentlicht, auf dem MacBook Pro eingeschaltet und im echten Fenster geprüft;
  Issue in loose-ends angelegt; Abweichung beim Speicherort als Kommentar in #1266.
