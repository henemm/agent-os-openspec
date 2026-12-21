# Mini-Spec: Fragen der Arbeitssitzungen gehen an den Leitstand (#1378)

## Acceptance Criteria
- **AC-1:** Given eine Sitzung wartet (aktiver Workflow im Endzustand `you`, oder die letzte Antwort endet mit einer eigenen „❗ Du:“-Zeile) / When sie anhält / Then legt `herdr_needs_you.py` ihre **ganze letzte Antwort unverkürzt** (Text und Bildverweise) mit Ticketnummer und Thema in `~/.openspec/antworten/<terminal>.json` ab (nur für den eigenen Benutzer lesbar), auch ohne „❗ Du:“-Zeile. Die Statusmeldung bleibt ein Kurztext: die „❗ Du:“-Zeile, ersatzweise der Standardsatz des Workflows.
- **AC-2:** Given ein Projekt hat eine laufende Leitstand-Sitzung (Label `openspec.rolle=leitstand`) / When eine andere Sitzung dieses Projekts auf eine Rückfrage, Erlaubnis, Freigabe (`approved`, `go`) oder einen Arbeitsschritt wartet / Then erzeugt das Cockpit für sie in den ersten 15 Minuten des Wartens keine Karte beim PO (danach AC-8).
- **AC-3:** Given derselbe Aufbau / When die wartende Sitzung `override` oder „Test möglich“ braucht (Wörter, die nur der PO geben kann) / Then bleibt die Karte beim PO.
- **AC-4:** Given ein Projekt ohne Leitstand-Sitzung, oder die Karte gehört dem Leitstand selbst, oder sie wurde abgelegt (`openspec.frage.*`) / When das Cockpit den Stapel baut / Then bleibt die Karte wie bisher sichtbar; ein Leitstand eines anderen Projekts blendet nichts aus.
- **AC-5:** Given die Anleitung `core/agents/leitstand.md` / When der Leitstand eine Wartemeldung bekommt / Then verlangt sie: die genannte Antwortdatei ganz lesen (andere Rechner per `ssh`), Technisches selbst entscheiden, Arbeitsschritte fortsetzen, an den PO nur Produktfragen (Richtung/Umfang, Entwurfsauswahl, Geräte, Kosten, Unumkehrbares) über `scripts/entscheidung.py ablegen` mit Ticket und Thema, ein Thema je Antwort, unvollständige Fragen an den Absender zurück, nie `AskUserQuestion`, nie ein nacktes `hc label openspec.frage`.
- **AC-6:** Given eine Frage ohne Ticketnummer (`--ticket`), ohne Thema (`--thema`, neues Pflichtfeld) oder ohne Möglichkeiten mit Folgen, Empfehlung oder Grund / When `entscheidung.py ablegen` läuft / Then Exit 1, kein Label und keine Datei; die Meldung sagt, dass die Frage an den Leitstand zurückgeht und was zu ergänzen ist. `--ohne-ticket` wird mit diesem Hinweis abgewiesen.
- **AC-7:** Given eine Arbeitssitzung wartet und hat eine Antwortdatei / When `leitstand_warten.py` die Sitzungen abgleicht / Then enthält die Weckmeldung an den Leitstand den Kurztext sowie Rechner und Pfad der Antwortdatei.
- **AC-8:** Given eine nach AC-2 ausgeblendete Sitzung wartet seit 15 Minuten oder länger (Leitstand reagiert nicht oder darf nicht freigeben), oder ihr Wartebeginn ist unbekannt / When das Cockpit den Stapel baut / Then erscheint die Karte wieder beim PO.
- **AC-9:** Given eine Wegwerf-Sitzung in einem Projekt mit laufendem Leitstand / When sie mit Erklärung, vier Bildverweisen und Schlussfrage anhält (echter Lauf, führt die Sitzung selbst aus) / Then liegt als Kommentar in #1378 ein Beleg: die Weckmeldung nennt die Antwortdatei, die Datei enthält die ganze Antwort, der Cockpit-Stapel enthält keine Karte dieser Sitzung.
- **AC-10:** Given eine Antwort mit mehreren Absätzen, Codeblock und vier Bildverweisen, länger als jede Kürzungsgrenze / When der Hook sie ablegt / Then steht sie zeichengleich in der Datei.
- **AC-11:** Given eine abgelegte Antwortdatei / When die Sitzung eine neue Eingabe bekommt, endet, oder ohne Warten anhält / Then ist die Datei weg.

## Ticketnummer und Thema (Regeln, ohne Netz)
- Ticketnummer: aus dem aktiven Workflow, sonst das erste `#N` in der Antwort, sonst leer.
- Thema: zwischengespeicherter Ticket-Titel, sonst Workflow-Name, sonst leer.
- Leeres Feld in der Antwortdatei ist erlaubt; vor der Frage an den PO muss der Leitstand beides setzen (AC-6).

## Was darf sich nicht ändern
- Format und Kürzung der Statusmeldung (nur ihr Vorrang ändert sich nach AC-1: die „❗ Du:“-Zeile geht vor dem Standardsatz), Meldungen ohne wartende Sitzung, Zustellen von Antworten.
- Fail-open des Hooks: scheitert das Ablegen, wird die Statusmeldung trotzdem gesendet.

## Migration
- `scripts/entscheidung.py ablegen` verlangt `--ticket` und `--thema`; `--ohne-ticket` (#1297) entfällt. Wer ohne Ticket fragen will, legt zuerst ein Issue an. Die Anleitungen und Tests zu #1297 werden angepasst.

## Grenzen
- Weitergegeben wird die letzte Antwort, nicht der Zwischentext davor und nicht der Verlauf (Verlauf je Thema: #1379).
- Bildverweise auf lokale Dateien bleiben Pfade auf dem Rechner der Sitzung; der Leitstand holt sie selbst.
- Automatisches Starten eines fehlenden Leitstands ist nicht Teil dieses Schritts (#1381); ohne Leitstand bleibt alles beim PO, es geht keine Frage verloren.
- `override` und „Test möglich“ bleiben beim PO (AC-3): Der Leitstand kann diese Wörter nicht selbst geben, eine ausgeblendete Karte würde die Arbeit festhalten.
- Keine neuen Ansichten (#1379, #1380).

## Manuelle Test-Schritte
1. Keine für den PO; den echten Lauf (AC-9) führt die Sitzung selbst aus.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] `tests/test_leitstand_fragen_1378.py`: AC-1 bis AC-8, AC-10, AC-11 (AC-9 ist der echte Lauf)
