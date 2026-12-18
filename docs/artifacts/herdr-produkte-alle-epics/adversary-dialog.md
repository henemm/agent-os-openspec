# Adversary Dialog — herdr-produkte-alle-epics
Spec: docs/specs/fast/herdr-produkt-epic-ansicht-1137.md
Datum: 2026-12-18 22:03

## Checkliste
- [x] **AC-1:** Given eine GitHub-Antwort mit offenen Epics aus zwei Repos / When die Ansicht berechnet wird / Then liefert sie je Produkt (Repo-Name) einen Block, darin je offenem Epic eine Zeile mit Nummer, Titel, „N von M“ (N = `completed`, M = `total` der Teilaufgaben) und einem Fortschritt in Prozent für den Balken (0 bei M = 0); auch Produkte ohne jede Sitzung erscheinen.
- [x] **AC-2:** Given Sitzungskarten / When die Ansicht berechnet wird / Then steht eine Karte unter dem Epic, dessen Nummer oder dessen Teilaufgabe ihre Aufgabennummer ist (gleiches Produkt); sonst direkt unter ihrem Produkt (Ordnername), ohne erkennbares Produkt unter „Ohne Produkt“.
- [x] **AC-3:** Given eine Sitzung im Zustand „Du bist dran“ (`id == "du"`) / When die Ansicht berechnet wird / Then ist ihr Epic als wartend markiert und mit ihm das Produkt; dasselbe gilt für eine solche Karte direkt unter dem Produkt. Wartend trägt den roten Indikator (Epic-Nummer und Produktname rot).
- [x] **AC-4:** Given mehrere Produkte und Epics / When sortiert wird / Then stehen Wartende zuerst, danach Produkte nach Name, Epics nach Nummer; stabil und deterministisch.
- [x] **AC-5:** Given der Abruf ist noch nicht erfolgt, schlägt fehl oder liefert unlesbaren Text / When die Ansicht „Produkte“ gewählt ist / Then zeigt sie „Epics werden geladen …“ bzw. „GitHub nicht erreichbar“ und weiterhin alle Sitzungen nach Produkt ohne Epic-Ebene; nie ein Absturz. Ein früherer guter Stand bleibt bei einem Fehler sichtbar, abgeblasst und mit dem Hinweis.
- [x] **AC-6:** Given die Spalte / When „Produkte“ gewählt ist / Then zeichnet sie je Epic den Balken (Breite = Prozent) und den roten Indikator; ein Klick auf eine Sitzungskarte fokussiert wie bisher; „Tickets“ bleibt Zeichen für Zeichen gleich.

## Dialog

### Runde 1
**Adversary (Agent implementation-validator, Verdict dieser Runde: AMBIGUOUS):** AC-1 bis AC-6 per node-Probe und 255 Herdr-Tests belegt. F001 (MEDIUM, edge_case): `prozent` nicht auf 100 begrenzt bei completed > total. F002 (MEDIUM, edge_case): `first: 100` ohne Seitenabfrage. F003 (LOW): Namenssortierung mit `<`, numerische `nr`.
Code reference: core/herdr-app/openspec-tickets/produkte.js:25
Code reference: core/herdr-app/openspec-tickets/github.js:13
Code reference: core/herdr-app/openspec-tickets/main.js:24
**Implementierer:** F001 behoben (Klemmung 0..100, Test test_prozent_ist_auf_100_begrenzt erst rot, dann grün, 256 Herdr-Tests grün). F002: PO-Entscheidung 2026-12-18 „Balken begrenzen, Rest dokumentieren“, bekannte Grenze (heute 27 offene Epics), Vermerk im Ticket. F003 unverändert, Spec verlangt nur Name/Nummer-Ordnung.
Code reference: core/herdr-app/openspec-tickets/produkte.js:25

### Runde 2
**Adversary (Agent implementation-validator, Verdict: VERIFIED):** F001 behoben, node-Probe mit 13 Kombinationen (completed > total, negativ, 0, NaN, Strings, Infinity, null): `prozent` immer 0..100. Keine Regression in AC-1..AC-6 (256 passed). Neu F004 (LOW): Text „5 von 3“ bei completed > total unbegrenzt, nur Anzeige, Spec regelt das nicht. F002/F003 unverändert.
Code reference: core/herdr-app/openspec-tickets/produkte.js:25
Code reference: core/herdr-app/openspec-tickets/produkte.js:7
Code reference: core/herdr-app/openspec-tickets/github.js:13
Code reference: core/herdr-app/openspec-tickets/main.js:24
**Implementierer:** F004 bleibt: der Text zeigt die echten GitHub-Zahlen, bewusst nicht verändert.

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict

VERDICT: VERIFIED

Quelle: Bericht des implementation-validator, Runde 2 (Runde 1: AMBIGUOUS). Offen bleiben nur F002 (PO-Entscheidung 2026-12-18, dokumentierte Grenze), F003 und F004 (beide LOW, nur Anzeige).

## Geprüfte Dateien

- sha256:c0782f109bb86096f4a824f7e02f8fce234d312465d1165743e7e4335224dec6  core/herdr-app/openspec-tickets/github.js
- sha256:0f8d6d97d140a51a830328844f2d1f0fdba57ac723659cf9b827851056cfbca4  core/herdr-app/openspec-tickets/main.js
- sha256:61725ea83fb6f884e0658c780aa74b6a6882075eea271a76de664f6ea26c2e9c  core/herdr-app/openspec-tickets/produkte.js

## Prüfbasis

- base: 0c9733b6b1fca87e5a9387532e0f700088a3248d
- blob:6b729cb54919008bc5286c1fd6cb47e0ccb6087e  core/herdr-app/openspec-tickets/github.js
- blob:dc57d508fbc72f2f270d94bdf483a1afcb0b8aec  core/herdr-app/openspec-tickets/main.js
- blob:ea0979d3397a6a34d147b7aed734ab725f2e8008  core/herdr-app/openspec-tickets/produkte.js
- fp:da4c518df471b9926d34ab3bdc0f6a6da323953c66a96b231f8b4764312fca7d  core/herdr-app/openspec-tickets/github.js
- fp:466cde59ba22c7ba3bb0b54b2fabf608e863c611e5a53367c8ed94a6328401d5  core/herdr-app/openspec-tickets/main.js
- fp:1fa1fccaf3cade9baf90d1666fabdfa9c3dc3449341578eaa189813b7863e262  core/herdr-app/openspec-tickets/produkte.js

## Geprüfte Dateien

- sha256:c0782f109bb86096f4a824f7e02f8fce234d312465d1165743e7e4335224dec6  core/herdr-app/openspec-tickets/github.js
- sha256:0f8d6d97d140a51a830328844f2d1f0fdba57ac723659cf9b827851056cfbca4  core/herdr-app/openspec-tickets/main.js
- sha256:61725ea83fb6f884e0658c780aa74b6a6882075eea271a76de664f6ea26c2e9c  core/herdr-app/openspec-tickets/produkte.js

## Prüfbasis

- base: 0c9733b6b1fca87e5a9387532e0f700088a3248d
- blob:6b729cb54919008bc5286c1fd6cb47e0ccb6087e  core/herdr-app/openspec-tickets/github.js
- blob:dc57d508fbc72f2f270d94bdf483a1afcb0b8aec  core/herdr-app/openspec-tickets/main.js
- blob:ea0979d3397a6a34d147b7aed734ab725f2e8008  core/herdr-app/openspec-tickets/produkte.js
- fp:da4c518df471b9926d34ab3bdc0f6a6da323953c66a96b231f8b4764312fca7d  core/herdr-app/openspec-tickets/github.js
- fp:466cde59ba22c7ba3bb0b54b2fabf608e863c611e5a53367c8ed94a6328401d5  core/herdr-app/openspec-tickets/main.js
- fp:1fa1fccaf3cade9baf90d1666fabdfa9c3dc3449341578eaa189813b7863e262  core/herdr-app/openspec-tickets/produkte.js
