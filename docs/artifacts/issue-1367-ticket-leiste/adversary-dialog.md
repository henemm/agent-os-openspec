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
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
