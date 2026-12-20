# Adversary Dialog — backlog-reihenfolge-1266
Spec: docs/specs/fast/backlog-reihenfolge-1266.md
Datum: 2026-12-20 20:02

## Checkliste
- [ ] **AC-1:** Given gespeicherte Reihenfolge und nicht einsortierte Einträge / When das Backlog gezeigt wird / Then steht Einsortiertes zuerst in dieser Folge, der Rest nach Priorität und Nummer, und Teile eines Epics stehen in der Reihenfolge von GitHub.
- [ ] **AC-2:** Given eine Gruppe ohne gespeicherte Folge / When ein Eintrag umgeordnet wird / Then enthält die neue Liste ihn und alle darüber in der gezeigten Folge, und Einträge anderer Projekte behalten ihre Folge.
- [ ] **AC-3:** Given ein Issue / When es zugeordnet, in ein anderes Epic verschoben oder herausgenommen wird / Then entsteht genau die passende GitHub-Änderung, Ziele in anderen Projekten werden abgelehnt.
- [ ] **AC-4:** Given eine gespeicherte Änderung / When Rückgängig gewählt wird / Then sind vorheriges Epic und vorheriger Platz wiederhergestellt.
- [ ] **AC-5:** Given das Speichern schlägt fehl oder der Stand wurde woanders geändert / When eine Änderung abgeschickt wird / Then zeigt die Liste den wirklichen Stand und die passende Meldung, und fremde Änderungen werden nicht überschrieben.
- [ ] **AC-6:** Given das Backlog ist offen / When gezogen wird oder ⌥↑, ⌥↓, E, ⌘Z gedrückt werden / Then wirken Maus und Tastatur gleich; mit Filter ist nur Umordnen gesperrt, ohne GitHub alles; bestehende Tasten der anderen Ansichten bleiben unverändert.
- [ ] **AC-7:** Given eine gespeicherte Reihenfolge / When nach dem nächsten Ticket gefragt wird / Then nennt der Vorschlag das oberste freie, auch vor einem mit höherer Priorität; ohne Datei bleibt der Vorschlag wie bisher.
- [ ] **AC-8:** Given Wegwerf-Issues in einem privaten Test-Repo / When Umordnen, Zuordnen, Verschieben, Herausnehmen, Rückgängig, Fehlerfall und gleichzeitige Änderung im echten Fenster durchgespielt werden / Then stimmt der Stand auf GitHub jeweils mit der Anzeige überein.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
