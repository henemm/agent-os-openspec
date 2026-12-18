# Mini-Spec: Herdr-App: Ansicht nach Produkt, darunter Epic, darunter Agenten (#1137)

PO-Wunsch (18.12.2026): Er arbeitet an mehreren Produkten (Repository), je Produkt meist ein bis zwei
Epics, darunter die Agenten. Heute zeigt die rechte Spalte (`core/herdr-app/openspec-tickets`) die Sitzungen
nach Zustand (Du bist dran, Claude arbeitet, …) und darunter das Lagebild genau eines Epics (#1118).
Es fehlt der Blick auf alle Produkte und Epics zugleich. Entschieden (AskUserQuestion, 18.12.2026):
Ort ist die rechte Spalte (die linke App-Liste bleibt unverändert); die Epic-Zeile zeigt den Fortschritt
(„3 von 6 fertig“); Sitzungen ohne Epic stehen direkt unter dem Produkt, ohne Epic-Ebene.

Entscheidung Tech Lead: Die Ansicht ist ein Umschalter am Kopf der Spalte („Tickets“ | „Produkte“).
„Tickets“ bleibt Standard und unverändert. Keine neue Datenquelle: Produkt und Epic werden aus
`lagebild.json` (Dienst-Datei) und den bestehenden Karten abgeleitet, kein neues Label, keine Abfrage.
Alternative (verworfen): Abschnitt „Produkte“ unter dem Lagebild; würde die ohnehin lange Spalte weiter
strecken. Alternative (nicht gebaut): Terminalprogramm über `dirigent.py lage`, schlichter und ohne Klick
zur Sitzung.

## Acceptance Criteria
- **AC-1:** Given Lagebild-Daten mit Epics aus zwei Repos und Sitzungskarten / When die Ansicht „Produkte“
  berechnet wird / Then liefert sie je Produkt (Repo-Name) einen Block, darin je Epic eine Zeile mit
  Epic-Nummer, Titel und Fortschritt „N von M fertig“ (N = Zeilen im Zustand `fertig`, M = alle Zeilen
  des Epics), darunter die Sitzungen, die zu einer Zeile dieses Epics gehören.
- **AC-2:** Given eine Sitzung, die zu keinem Epic gehört (Einzelaufgabe, Gespräch, Epic fehlt in der Datei)
  / When die Ansicht berechnet wird / Then steht ihre Karte direkt unter ihrem Produkt (Ordnername der
  Sitzung) ohne Epic-Ebene; ohne erkennbares Produkt unter „Ohne Produkt“.
- **AC-3:** Given ein Epic ohne laufende Sitzung / When die Ansicht berechnet wird / Then erscheint es
  trotzdem mit Fortschritt und dem Hinweis, wie viele Aufgaben auf den PO warten (`wartet_auf_po`);
  Epics mit `ausfall` tragen den Hinweis „Ausfall“.
- **AC-4:** Given mehrere Produkte und Epics / When sortiert wird / Then stehen Produkte und Epics mit
  Wartendem auf den PO zuerst (Sitzung mit Rückfrage/Freigabe oder `wartet_auf_po`), danach nach Name
  bzw. Epic-Nummer; die Sortierung ist stabil und deterministisch.
- **AC-5:** Given die Lagebild-Datei fehlt, ist unlesbar oder veraltet / When die Ansicht „Produkte“
  gewählt ist / Then zeigt sie dieselben Hinweise wie das Lagebild („Kein Lagebild vorhanden“, „Lagebild
  nicht lesbar“, „VERALTET, Stand vor N Min“, „Dienst steht, …“) und weiterhin alle Sitzungen nach
  Produkt, nur ohne Epic-Ebene; die Ansicht stürzt nie ab.
- **AC-6:** Given die Spalte / When der Umschalter „Produkte“ geklickt wird / Then wechselt die Anzeige
  ohne Neustart, ein Klick auf eine Sitzungskarte fokussiert wie bisher die Sitzung; „Tickets“ zeigt
  unverändert Gruppen, „N weitere Sitzungen“ und Lagebild.

## Was darf sich nicht aendern
- Die Ansicht „Tickets“ (Gruppen, Karten, Lagebild des fokussierten Epics, #1117 und #1118) bleibt
  Zeichen für Zeichen gleich, auch ihre bestehenden Tests.
- Die Ansicht liest nur; sie schreibt nichts, startet nichts und schlägt nie eine Aufgabe als
  Knäuel oder Perle vor.
- Kein neues Label an Sitzungen, keine neue Abhängigkeit, kein Modell (Zuordnung rein nach Regeln:
  Repo aus `schluessel`, Ordner aus `cwd`).

## Test Plan
- Unit (node, reine Funktionen): AC-1 bis AC-5 mit erfundenen Lagebild-Daten (zwei Repos, Epic mit und
  ohne Sitzung, Einzelsitzung, fehlende/unlesbare/veraltete Datei), Reihenfolge und Randfälle.
- Zeichnung (Testgerüst aus #1117): AC-6, beide Ansichten rendern, Umschalter wechselt, „Tickets“
  unverändert; bestehende Tests #1117/#1118/#1126 bleiben grün.
- Rot vor grün: Tests zuerst gegen den Stand ohne `produkte.js`.

## Manuelle Test-Schritte
1. Automatisierte Tests in `tests/test_herdr_app_produkte_1137.py` (reine Funktionen über node,
   Zeichnung über das Testgerüst aus `test_herdr_app_ticketspalte_1117.py`).
2. Nachspielen mit der echten `lagebild.json` vom Server: Produkte Meditationstimer, gregor_zwanzig,
   agent-os-openspec erscheinen mit Fortschritt.

## Inline-Test (wird waehrend Implementierung geschrieben)
- [ ] AC-1/AC-2: Gruppierung Produkt → Epic → Karten, Einzelsitzung direkt unter Produkt, „Ohne Produkt“
- [ ] AC-3: Epic ohne Sitzung mit Fortschritt, Wartezahl und Ausfall-Hinweis
- [ ] AC-4: Reihenfolge mit Wartendem zuerst, stabil
- [ ] AC-5: Datei fehlt/unlesbar/veraltet, Meldungen wie Lagebild, keine Epic-Ebene, kein Absturz
- [ ] AC-6: Umschalter zeichnet beide Ansichten; „Tickets“ unverändert (bestehende Tests grün)

## Scope
- `core/herdr-app/openspec-tickets/produkte.js` (neu, reine Funktionen: `produkte(stand, karten, jetzt)`)
- `core/herdr-app/openspec-tickets/main.js` (Umschalter, Zeichnung der Produkt-Ansicht)
- `core/herdr-app/openspec-tickets/lagebild.js` (nur Export von `alter` und `zeilenVon` für Wiederverwendung)
- `tests/test_herdr_app_produkte_1137.py`
- `docs/bedienung.md` (ein Absatz zur Ansicht), CHANGELOG, Version

## Definition of Done
- [ ] Tests grün (Unit und Zeichnung, rot vor grün)
- [ ] Ansicht in der Herdr-App im Simulator-Ersatz (Testgerüst/Vorschau-Lauf) mit echter `lagebild.json` durchgespielt
- [ ] Doku, CHANGELOG und Version aktualisiert
