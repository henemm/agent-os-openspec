# Mini-Spec: Herdr-App: Ansicht „Produkte“ direkt aus GitHub (#1137, Umbau auf 4.80.0)

PO-Entscheidung 2026-12-18 (Variante A mit rotem Indikator): Die Ansicht „Produkte“ in der rechten Spalte
(`core/herdr-app/openspec-tickets`) zeigt **alle Produkte (Repos) mit allen offenen Epics**, auch ohne
laufende Sitzung. Jede Epic-Zeile trägt „N von M“ und einen Fortschrittsbalken. Was auf den PO wartet
(Epic oder Produkt), trägt einen roten Indikator. Datenquelle ist GitHub direkt, nicht mehr `lagebild.json`
(der alte Dirigent ist angehalten, die Datei veraltet). Der Umschalter „Tickets“ | „Produkte“ und die
Ansicht „Tickets“ (inkl. Lagebild #1118) bleiben unverändert.

Entscheidung Tech Lead: Ein einziger Aufruf `gh api graphql` über die `exec`-Funktion der App
(Suche `user:henemm label:epic state:open is:issue`, Felder `number`, `title`, `repository.name`,
`subIssuesSummary{total completed}`, `subIssues{nodes{number}}`), alle 60 s bei sichtbarem Fenster, nie im
Check-Lauf. Keine Rechenarbeit im Modell, reine Regeln. Alternative (verworfen): `lagebild.json` weiter
nutzen, scheitert am angehaltenen Dirigenten. Alternative (nicht gebaut): Aufruf je Repo, mehr Anfragen.

## Acceptance Criteria
- **AC-1:** Given eine GitHub-Antwort mit offenen Epics aus zwei Repos / When die Ansicht berechnet wird /
  Then liefert sie je Produkt (Repo-Name) einen Block, darin je offenem Epic eine Zeile mit Nummer, Titel,
  „N von M“ (N = `completed`, M = `total` der Teilaufgaben) und einem Fortschritt in Prozent für den Balken
  (0 bei M = 0); auch Produkte ohne jede Sitzung erscheinen.
- **AC-2:** Given Sitzungskarten / When die Ansicht berechnet wird / Then steht eine Karte unter dem Epic,
  dessen Nummer oder dessen Teilaufgabe ihre Aufgabennummer ist (gleiches Produkt); sonst direkt unter ihrem
  Produkt (Ordnername), ohne erkennbares Produkt unter „Ohne Produkt“.
- **AC-3:** Given eine Sitzung im Zustand „Du bist dran“ (`id == "du"`) / When die Ansicht berechnet wird /
  Then ist ihr Epic als wartend markiert und mit ihm das Produkt; dasselbe gilt für eine solche Karte direkt
  unter dem Produkt. Wartend trägt den roten Indikator (Epic-Nummer und Produktname rot).
- **AC-4:** Given mehrere Produkte und Epics / When sortiert wird / Then stehen Wartende zuerst, danach
  Produkte nach Name, Epics nach Nummer; stabil und deterministisch.
- **AC-5:** Given der Abruf ist noch nicht erfolgt, schlägt fehl oder liefert unlesbaren Text / When die
  Ansicht „Produkte“ gewählt ist / Then zeigt sie „Epics werden geladen …“ bzw. „GitHub nicht erreichbar“
  und weiterhin alle Sitzungen nach Produkt ohne Epic-Ebene; nie ein Absturz. Ein früherer guter Stand bleibt
  bei einem Fehler sichtbar, abgeblasst und mit dem Hinweis.
- **AC-6:** Given die Spalte / When „Produkte“ gewählt ist / Then zeichnet sie je Epic den Balken (Breite =
  Prozent) und den roten Indikator; ein Klick auf eine Sitzungskarte fokussiert wie bisher; „Tickets“ bleibt
  Zeichen für Zeichen gleich.

## Was darf sich nicht aendern
- Ansicht „Tickets“, Lagebild des fokussierten Epics (#1117, #1118), ihre bestehenden Tests.
- Nur Lesen: die Abfrage ist reine Suche, schreibt nichts, startet nichts, schlägt nie Knäuel oder Perle vor.
- Keine neue Abhängigkeit, kein Modell, kein neues Label; die Auswahl der Leiste (#1210) ändert die
  Sitzungskarten wie bisher.

## Test Plan
- Unit (node, reine Funktionen in `produkte.js`): AC-1 bis AC-5 mit erfundenen GitHub-Antworten (zwei
  Repos, Epic ohne Sitzung, M = 0, Einzelsitzung, wartende Karte, Fehler und unlesbarer Text).
- Zeichnung (Testgerüst aus #1117): AC-6; bestehende Tests #1117/#1118/#1126 bleiben grün.
- Rot vor grün: Tests zuerst gegen den Stand 4.80.0 (liest `lagebild.json`).

## Manuelle Test-Schritte
1. Automatisierte Tests in `tests/test_herdr_app_produkte_1137.py`.
2. Echtlauf der GraphQL-Abfrage gegen GitHub und Ansicht im Simulator-Ersatz (`herdr-app check`, `shot`).

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] AC-1: Produkt → Epic mit „N von M“ und Prozent, Produkt ohne Sitzung sichtbar
- [ ] AC-2: Karten-Zuordnung über Epic- und Teilaufgabennummer, Einzelsitzung unter Produkt, „Ohne Produkt“
- [ ] AC-3/AC-4: roter Indikator, Wartendes zuerst, stabile Reihenfolge
- [ ] AC-5: Laden, Fehler, unlesbar, alter Stand abgeblasst
- [ ] AC-6: Balken und Indikator gezeichnet, „Tickets“ unverändert

## Scope
- `core/herdr-app/openspec-tickets/produkte.js` (Umbau: Eingabe GitHub-Daten statt Lagebild)
- `core/herdr-app/openspec-tickets/main.js` (Abruf per `exec`, Balken, Indikator)
- `tests/test_herdr_app_produkte_1137.py`
- `docs/bedienung.md` (Absatz), CHANGELOG, Version

## Definition of Done
- [ ] Tests grün (Unit und Zeichnung, rot vor grün)
- [ ] `herdr-app check` grün, Ansicht im Fenster per `shot` mit echten GitHub-Daten gesehen
- [ ] Doku, CHANGELOG und Version aktualisiert
