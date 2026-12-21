# Mini-Spec: Ticket-Leiste in „Klassisch“ (#1367)

PO-Wahl 21.12.2026: B („zuerst was wartet“). Entwurf: docs/artifacts/ticket-leiste-1367/entwurf.png

## Acceptance Criteria
- **AC-1:** Given eine Arbeitskopie, deren `.git` eine Datei mit `gitdir:`-Verweis ist, oder eine Sitzung in einem Unterordner / When Leiste und Cockpit das Projekt bestimmen / Then gilt das GitHub-Ziel aus `origin`, auf jedem Rechner.
- **AC-2:** Given weder ein GitHub-Ziel noch eine Einstellung in rechner.json noch ein bekanntes Repo passt / When ein Ticket nachgeschlagen würde / Then geht keine Abfrage auf einen aus dem Ordnernamen geratenen Namen hinaus.
- **AC-3:** Given eine Sitzung ohne Label `openspec.ticket` / When Sitzungsname (`#N`, `issue-N…`, `…-N`), Zweig oder Workflow eine Nummer nennt und das Issue im Repo existiert / Then zeigt die Leiste dieses Ticket; das Label hat Vorrang.
- **AC-4:** Given eine Sitzung, deren Ticket schon erkannt war / When der Workflow abgeschlossen ist und das Label fehlt / Then bleibt das zuletzt bearbeitete Ticket dieser Sitzung stehen.
- **AC-5:** Given eine Leitstand-Sitzung (`openspec.rolle=leitstand`) / When sie gewählt ist / Then heißt der Kopf „Stand des Projekts“ und zeigt „Wartet auf dich · n“ (Ticket, Wartedauer), dann „Läuft · n“ (Ticket, Schritt), darunter die Epics nur mit Balken und „x von y fertig“.
- **AC-6:** Given eine Sitzung ohne Ticket (oder die Nummer gibt es nirgends) / When sie gewählt ist / Then klappt die Spalte weg, ohne Meldung und ohne Knopf „Ticket zeigen“; bei der nächsten Sitzung mit Ticket ist sie wieder da.
- **AC-7:** Given alle laufenden Sitzungen aller Rechner / When dieselbe Zählung wie im Ticket wiederholt wird / Then gibt es keine Fehlermeldung bei vorhandenem Issue und keine leere Spalte; Beleg im echten Fenster (nicht MacBook Pro).

## Was darf sich nicht ändern
- Vom PO ausgeblendet bleibt ausgeblendet; „Ausblenden“, schmales Fenster und Verlauf-Pfeile (#1278, #1310) wirken wie bisher.
- GitHub nicht erreichbar: Meldung samt letztem Stand bleibt sichtbar, die Spalte klappt dabei nicht weg.
- Die Leiste nimmt der Sitzung nie die Tastatur.

## Manuelle Test-Schritte
1. Keine für den PO.

## Inline-Test (wird während Implementierung geschrieben)
- [ ] Node-Tests für gitdir-Verweis, Ticket-Erkennung, Projektstand, Sichtbarkeit (Muster tests/test_herdr_app_ticketleiste_1278.py)

## Scope
- Ticket-Leiste und Projekt-Erkennung der Herdr-App: openspec-cockpit (issue.js, modell.js, main.js), openspec-projekte/modell.js, Tests, Notizdatei.
- Nicht dabei: Rechnerleiste (#1370), neue Knöpfe oder Klicks in der Projektansicht.

## Test Plan
- Node-Tests je AC-1 bis AC-6 mit erfundenen Daten, zuerst rot, dann grün; bestehende Leisten-Tests bleiben grün.
- AC-7: Zählung über alle Sitzungen und Bild aus einem echten Fenster.

## Definition of Done
- Alle Tests grün, AC-7 belegt, Notizdatei unter changes/, veröffentlicht und eingeschaltet.
