bump: minor

### Changed — Übersicht zeigt offene Themen, Ansicht „Entscheidungen“ entfällt (#1380)

- Oben in der Cockpit-Übersicht steht „Mit dir zu klären“: je offenem Thema der Leitstände (#1379) eine Zeile mit Thema, Ticket, Wartezeit, den gleich gezeichneten Möglichkeiten samt Folge (die empfohlene nur mit „Empfehlung: <Grund>“) und „Nachfragen“; bei mehreren „Thema x von y“, ältestes zuerst.
- Ein Klick auf eine Möglichkeit schickt `[Thema <schlüssel>] Ich wähle: <Titel>` an den Leitstand; „Nachfragen“ stellt das Eingabefeld (#1257) auf ihn, vorbelegt mit `[Thema <schlüssel>] `.
- Darunter „Für dich entschieden“ (höchstens 5 Entscheidungen der letzten 7 Tage) mit „Anders machen“.
- Themen werden je Rechner mit laufendem Leitstand höchstens alle 15 Sekunden gelesen (lokal oder per `hc exec`); bei Fehlern bleibt der letzte Stand.
- Der Umschalter kennt nur noch „Cockpit“ (⌘1), „Klassisch“ (⌘2) und „Backlog“ (⌘3); „Antworten“ in „Jetzt gerade“ führt zum Thema des Tickets in der Übersicht, sonst in die Sitzung. Erneutes Einrichten (`herdr_app_cockpit.py einrichten`) stellt die Tasten um.
