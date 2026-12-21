# Adversary Dialog — issue-1367-ticket-leiste
Spec: docs/specs/fast/ticket-leiste-1367.md
Datum: 2026-12-21 19:00

## Checkliste
- [ ] **AC-1:** Given eine Arbeitskopie, deren `.git` eine Datei mit `gitdir:`-Verweis ist, oder eine Sitzung in einem Unterordner / When Leiste und Cockpit das Projekt bestimmen / Then gilt das GitHub-Ziel aus `origin`, auf jedem Rechner.
- [ ] **AC-2:** Given weder ein GitHub-Ziel noch eine Einstellung in rechner.json noch ein bekanntes Repo passt / When ein Ticket nachgeschlagen würde / Then geht keine Abfrage auf einen aus dem Ordnernamen geratenen Namen hinaus.
- [ ] **AC-3:** Given eine Sitzung ohne Label `openspec.ticket` / When Sitzungsname (`#N`, `issue-N…`, `…-N`), Zweig oder Workflow eine Nummer nennt und das Issue im Repo existiert / Then zeigt die Leiste dieses Ticket; das Label hat Vorrang.
- [ ] **AC-4:** Given eine Sitzung, deren Ticket schon erkannt war / When der Workflow abgeschlossen ist und das Label fehlt / Then bleibt das zuletzt bearbeitete Ticket dieser Sitzung stehen.
- [ ] **AC-5:** Given eine Leitstand-Sitzung (`openspec.rolle=leitstand`) / When sie gewählt ist / Then heißt der Kopf „Stand des Projekts“ und zeigt „Wartet auf dich · n“ (Ticket, Wartedauer), dann „Läuft · n“ (Ticket, Schritt), darunter die Epics nur mit Balken und „x von y fertig“.
- [ ] **AC-6:** Given eine Sitzung ohne Ticket (oder die Nummer gibt es nirgends) / When sie gewählt ist / Then klappt die Spalte weg, ohne Meldung und ohne Knopf „Ticket zeigen“; bei der nächsten Sitzung mit Ticket ist sie wieder da.
- [ ] **AC-7:** Given alle laufenden Sitzungen aller Rechner / When dieselbe Zählung wie im Ticket wiederholt wird / Then gibt es keine Fehlermeldung bei vorhandenem Issue und keine leere Spalte; Beleg im echten Fenster (nicht MacBook Pro).

## Dialog

### Runde 1
**Adversary:** BROKEN mit F001–F008 (veralteter Projektstand, Knopf bei unbekannter Nummer, Verlauf, nie neu gefragt, nur Label gemerkt, Datum als Nummer, geteilter Workflow vor Name, keine Meldung ohne GitHub).
**Implementierer:** Alle acht behoben.

### Runde 2
**Adversary:** F001–F008 bestätigt; neu F009 bis F013.
**Implementierer:** Siehe unten; nach Runde 2 nicht mehr unabhängig geprüft.


F001–F008 behoben, 564 Herdr-App-Tests grün. AC-7 offen (echtes Fenster).

Offen:
- F009 (hoch) issue.js:54/64: gemerktes Ticket verdeckt den Zweig dauerhaft. Abhilfe: Zweig mitspeichern, nur bei gleichem Zweig gelten; nichts merken, solange der Ort nicht geladen ist.
- F010 (mittel) issue.js:54: geteilter Workflow-Zeiger im Haupt-Ordner kippt AC-4. Abhilfe: Zeiger nur in Arbeitskopien (`.git` als Datei) vor dem gemerkten Ticket werten.
- F011 (klein) main.js:824: Spalte klappt beim Wechsel zwischen zwei Sitzungen ohne Ticket kurz auf.
- F012 (klein) main.js:197: Zurück-Pfeil während eines ladenden Tickets.
- F013 (klein) main.js:204: veraltete Kommentare.

Im echten Fenster zu prüfen: laufen die Takte der Leiste nach `layout.hide` weiter (ausblenden, Sitzung mit Ticket wählen, Knopf muss erscheinen; auch unter 1200 px)?

## Nachbesserung nach Runde 2 (PO 21.12.: beheben, dann ausliefern)
F009, F010, F013 behoben (nicht erneut geprüft). F011 zurückgenommen: hinge an unbelegtem Weiterlaufen versteckter Blöcke. F012 bleibt. 964 gezielte Tests grün. Als Nächstes: PO tippt override, Auslieferung, AC-7 am iMac-Fenster.

## Verdict

VERDICT: BROKEN (PO 21.12.2026: beheben und ohne dritte Prüfung ausliefern)
