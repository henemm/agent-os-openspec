# Mini-Spec: cockpit-uebersicht-1334 (Issue #1334, Variante A: rechte Leiste immer da)

Der PO hat am 20.12.2026 **Variante A** gewählt (Kommentar 7885310500 in #1334, dort Bilder, Verhalten bei Auswahl und alle sichtbaren Texte wörtlich). Dieser Schritt baut auf #1317 (4.97.2, Hineinzoomen) und #1343 (Entscheidungskarte mit Bildern, gleiche Datei `main.js`) auf. Der Entwurf (`docs/artifacts/cockpit-leiste-1334/entwurf.html`, Aufruf `?v=leiste&s=1|2|3`) ist die Vorlage für Aufbau und Wortlaut; es gibt keinen neuen Entwurf.

## Analyse (Stand 4.97.2)

- Heute: `cockpitSeite()` zeigt Zahlenkacheln, je Epic eine Zeile (Titel, „<f> von <g> fertig“, Balken) und die Spalten „Braucht dich“, „Läuft gerade“, „Als Nächstes“. Bei offener Schublade oder unter 700 Punkten entfällt „Läuft gerade“ (`spalten()`); „beauftragt“ kennt das Cockpit nicht. Die rechte Leiste (`schublade()`/`details()`) erscheint nur bei gewähltem Projekt. Sitzungen ohne Epic stehen nur in „Ohne Epic“ des Projekts.
- **Quelle für „beauftragt“:** Terminal-Labels, nur lebende Terminals (ein Absturz hinterlässt die Labels, `state` ist dann nicht `live`): `openspec.rolle=leitstand` (Rolle gesetzt) mit `openspec.stand=<N>` und `openspec.projekt=<Projekt>`; Dirigent: `openspec.dirigent=<Repo>#<Epic>` (Label-Vertrag in `docs/dirigent.md`). Dirigent-Terminals laufen nicht als Claude-Sitzung, deshalb liest das Modell die rohe Terminal-Liste (`terminals()`), nicht `sitzungen()`.
- **Wächter henemm-infra#798 (geprüft, `scripts/leitstand-waechter.py` Zeilen 126–143):** Er ersetzt einen abgestürzten Leitstand mit denselben Labels `openspec.rolle`, `openspec.projekt`, `openspec.stand` und reicht den Wert von `openspec.stand` **unverändert als Text** durch. Eine Liste mehrerer Nummern („1334,1297“) übersteht den Ersatz also; nur der Fortsetzungstext des Wächters würde „Issue #1334,1297“ sagen (kosmetisch, kein Fehler). Deshalb liest das Cockpit `openspec.stand` bereits tolerant als Liste (Komma oder Leerzeichen); der Leitstand schreibt vorerst weiter eine Nummer. Folge-Issue in henemm-infra nur, falls die Liste später wirklich verwendet wird.
- Ein Epic gilt als beauftragt, wenn die Nummer im Label das Epic selbst ist oder ein offenes Teil von ihm (führendes Issue kann ein Teil-Issue sein). Das Projekt ordnet `openspec.projekt` (Leitstand) bzw. das Repo (Dirigent) zu; fehlt es, gilt die erste Gruppe mit dieser Epic-Nummer.

## Scope

- In: `modell.js` (`beauftragt()`, je Epic-Zeile `beauftragt` und `sitzungenAnzahl`, Sortierung beauftragte zuerst, Daten der Leiste „Jetzt gerade“ je Auswahl samt „Anderswo“), `main.js` (linke Landkarte, immer sichtbare rechte Leiste, Auswahl Projekt/Epic, Schmal-Ansichten, Zahlenkacheln und alte Schublade entfallen), neuer Test `tests/test_herdr_app_cockpit_1334.py`, `docs/bedienung.md`, CHANGELOG, Version (erst vor dem Ausliefern).
- Out: Entscheidungs-, Klassisch- und Backlog-Ansicht, Auslastungstabelle bleibt unverändert unten (#1262, Klick filtert weiter auf die Sitzungen des Rechners), Beauftragen aus dem Cockpit heraus, Schreiben des Labels durch Leitstände.
- Reihenfolge: **Baustein 1** `modell.js` samt Tests (unabhängig von #1343); **Baustein 2** `main.js` erst nach Auslieferung von #1343 und nach Nachziehen des Hauptstands (kein gleichzeitiger Umbau derselben Datei).

## Was ändert sich

- **Links (Landkarte):** Kopf „Übersicht“ · „Alle Projekte“ · „N Epics beauftragt, an N wird gearbeitet“ (Varianten: „… an keinem wird gearbeitet“, „1 Epic beauftragt, daran wird gearbeitet“) · „N offene Epics“ · „N von N Issues fertig“. Spalten „Projekt und Epics“ / „Epic“ / „Issue“, „Fortschritt“, „Sitzungen“. Je Epic: Titel, Marke „beauftragt“ (nur beauftragte), „1 Frage“, „Epic #N“ bzw. „Unter-Epic #N“, Balken, „N fertig · N in Arbeit · N offen“ (ohne Issues „noch keine Issues“), „1 Sitzung arbeitet“ / „N Sitzungen arbeiten“ / „keine Sitzung arbeitet“. Beauftragte Epics stehen im Projekt oben, beauftragte Projekte oben in der Liste; Epics ohne Arbeit stehen als kleine Zeile, ruhende Projekte auf einer Zeile („ruht · …“, „Ruhen · kein Issue in Arbeit“). Schmal: „1 arbeitet“, „N arbeiten“, „keine“. Weitere Epics: „+ 1 weiteres Epic“, „+ N weitere Epics“. Die Zählung „in Arbeit“ kommt nur aus laufenden Sitzungen (Regel aus #1282 bleibt).
- **Rechts („Jetzt gerade“), immer da:** Breite wie die Schublade (`max(300, min(420, 0,28 · Breite))`), unter 760 Punkten gestapelt. Abschnitte „Braucht dich“ (Frage mit „Antworten“, „wartet N Minuten“), „Läuft gerade“ (ein Satz je Sitzung mit „öffnen ›“, „seit N Minuten“), „Als Nächstes“, „Heute fertig“. Leer: „Nichts. Keine Frage ist offen.“ bzw. „Keine Sitzung arbeitet, obwohl N Epics beauftragt sind.“ Unten „Anderswo: …“ mit „alle zeigen ›“ und „Es arbeiten:“ mit „Server N“, „iMac N“ (Rechner, auf denen gearbeitet wird).
- **Auswahl:** Aufteilung und Breite bleiben. Projekt gewählt: links alle seine Epics, rechts nur dessen Fragen, Sitzungen, Nächstes und Fertiges („in <Projekt>“). Epic gewählt: links seine Issues mit Arbeitsschritt, rechts nur das Epic („in <Projekt> › <Epic>“). „‹ Zurück · esc“ und Esc gehen eine Stufe zurück; die Fußzeile erklärt „Klick auf ein Projekt zeigt alle seine Epics“, „Klick auf ein Epic zeigt seine Issues“, „Zurück zeigt wieder das ganze Projekt“. „alle zeigen ›“ hebt die Einschränkung der rechten Seite auf.
- **Entfällt:** Zahlenkacheln oben samt Kennzahlen-Filter (und damit „Gefiltert / Filter aufheben“, #1331 geht hier auf), die Schublade mit `details()`, die Kachel-Logik `gefiltert()` für Kennzahlen. Der Rechner-Filter aus der Auslastung bleibt und wirkt auf die Liste links.

## Was darf sich nicht ändern

Zahlen und Balken je Epic (gleiche Berechnung wie Backlog und Zoom), Antworten aus dem Cockpit, Tastenkürzel 1–9, Entscheidungs-/Klassisch-/Backlog-Ansicht, Auslastungstabelle, Hineinzoomen-Verhalten (Brotkrume, Esc).

## Acceptance Criteria

- **AC-1:** `beauftragt(terminals)` liefert aus lebenden Terminals mit `openspec.rolle` und `openspec.stand` (Zahl oder Liste) bzw. `openspec.dirigent=<Repo>#<Epic>` die beauftragten Nummern samt Projekt/Repo; Terminals mit `state` ungleich `live` und solche mit leerer Rolle zählen nicht.
- **AC-2:** `cockpit()` setzt je Epic-Zeile `beauftragt` (Epic selbst oder offenes Teil führend) und `sitzungenAnzahl` (laufende Sitzungen des Epics samt Unter-Epics); beauftragte Epics stehen im Projekt zuerst, Projekte mit beauftragtem Epic vor den übrigen.
- **AC-3:** Die Kopfzeile der Landkarte zählt „N Epics beauftragt, an N wird gearbeitet“ aus denselben Daten wie die Zeilen (Varianten für 0 und 1 wörtlich).
- **AC-4:** Das Modell liefert die Leiste „Jetzt gerade“ je Auswahl (alle / Projekt / Epic): Fragen, laufende Sitzungen, Nächstes, Heute fertig und die „Anderswo“-Zählung außerhalb der Auswahl; Summe innerhalb plus außerhalb ist die Gesamtzahl, keine Frage und keine Sitzung geht verloren (auch Sitzungen ohne Epic).
- **AC-5:** `main.js` zeichnet Landkarte und Leiste mit den wörtlichen Texten oben; die Leiste ist auch bei offener Auswahl und schmalem Fenster da; Zahlenkacheln und Schublade entfallen; Esc und „‹ Zurück · esc“ gehen eine Stufe zurück.
- **AC-6:** Nachweis ohne Fenster (der iMac-Bildschirm wird nicht entsperrt, keine Maus- oder Tastensteuerung, ein Fensternachweis durch den Leitstand ist nicht zugesagt): Der Zeichenweg von `main.js` läuft mit nachgebildetem `cx` und erfundenen Daten wirklich durch und wird geprüft für die Zustände alle, Projekt, Epic, schmal und leer (Texte, Zahlen, Reihenfolge, Hell und Dunkel von der Sitzung selbst). Was nur im echten Fenster prüfbar bleibt (Aussehen, Abstände, Klicks), steht im Issue als offen. Nach der Auslieferung Plugin und Cockpit auf dem MacBook Pro einrichten, alle neuen Dateien kopiert und per Vergleich geprüft; auf dem MacBook Pro wird kein Fenster geöffnet.

## Test Plan

`tests/test_herdr_app_cockpit_1334.py` nach dem Muster von `_1317` (node-Läufe mit erfundenen Daten: Labels, Zuordnung, Zählungen, „Anderswo“, Texte; Textprüfungen der Quellen für `main.js`), zuerst rot. Dazu Läufe von `_1229`, `_1262`, `_1282`, `_1300`, `_1314`, `_1317`, `_1335` und `test_cockpit_dateiliste_1297.py` (neue Dateien müssen beim Einrichten mitkopiert werden, falls `main.js` aufgeteilt wird).

## Aufwand und Schnitt

Schätzung App-Code: `modell.js` ca. +110 Zeilen, `main.js` ca. +220/−120 (Schublade und Kacheln entfallen) — netto im Rahmen, brutto an der Grenze von ±250 Zeilen. Deshalb zwei Bausteine (siehe Scope); eine Aufteilung der Leiste in eine eigene Datei (`leiste.js`, dann in der Dateiliste von `herdr_app_cockpit.py` ergänzen) ist der Plan, falls `main.js` über 250 Zeilen wächst.

## Definition of Done

Alle AC erfüllt, Tests grün, `docs/bedienung.md` ergänzt, CHANGELOG und nächste freie Version auf dem neuesten Hauptstand, Auslieferung erst nach Einreihung durch den Leitstand imac/t6s, Ergebnis ins Issue, Leitstand informiert.
