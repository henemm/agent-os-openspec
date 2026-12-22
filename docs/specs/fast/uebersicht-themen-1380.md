# Mini-Spec: Übersicht mit offenen Themen und „Für dich entschieden“, Ansicht „Entscheidungen“ entfällt (#1380)

Teil von #1374 (Schritt 3 von 3). Gestaltung: Entwurf C, Entscheidung des PO am 21.12.2026 in #1374 (Übersicht oben eine Zeile je Thema). Aufbauend auf dem Hauptstand; die große Gesprächsansicht (Thema über die ganze Fläche, Bild groß neben dem Dialog) ist #1394 und wird hier **nicht** gebaut (Vorgabe des Leitstands imac/t80, 22.12.2026).

## Acceptance Criteria
- **AC-1:** Given das Cockpit startet / When der Umschalter oben gezeichnet wird / Then enthält er nur „Cockpit“, „Klassisch“ und „Backlog“ (⌘1 bis ⌘3, ohne Zähler); eine gemerkte Ansicht „entscheidungen“ landet in der Übersicht („Cockpit“), nie in einer leeren Ansicht.
- **AC-2:** Given kein offenes Thema liegt vor / When die Übersicht gezeichnet wird / Then steht oben kein Block und keine Überschrift „Mit dir zu klären“; die Übersicht sieht aus wie bisher.
- **AC-3:** Given der Leitstand eines Projekts hat offene Themen (`~/.openspec/themen/<schlüssel>/thema.json`, Zustand `offen`, #1379) / When die Übersicht gezeichnet wird / Then steht über den Projekten der Block „Mit dir zu klären“ mit je Thema einer Zeile: Thema als Überschrift, Ticketnummer, Wartezeit, die Möglichkeiten mit ihrer Folge (alle gleich gezeichnet, die empfohlene nur mit dem Wort „Empfehlung“ und dem Grund, nie dunkel gefüllt) und der Knopf „Nachfragen“. Ältestes Thema zuerst, bei mehr als einem steht „Thema x von y“ passend zur Zeile.
- **AC-4:** Given ein offenes Thema / When der PO „Nachfragen“ anklickt / Then ist das Eingabefeld des Leitstands (#1257) auf diesen Leitstand gestellt, mit `[Thema <schlüssel>] ` vorbelegt und fokussiert; die Eingabetaste schickt nur den getippten Text, eine Möglichkeit wird nur durch Klick gewählt und schickt `[Thema <schlüssel>] Ich wähle: <Titel der Möglichkeit>` an den Leitstand (die Entscheidung selbst setzt der Leitstand mit `schliessen`, #1379).
- **AC-5:** Given Themen im Zustand `entschieden` (höchstens 7 Tage alt, neueste zuerst, höchstens 5) / When die Übersicht gezeichnet wird / Then steht unter dem Themenblock und über den Projekten „Für dich entschieden“ mit je Eintrag dem Satz der Entscheidung (`satz`) samt Ticketnummer und dem Knopf „Anders machen“; gibt es keinen, entfällt der Abschnitt ganz. „Anders machen“ stellt das Eingabefeld auf den Leitstand des Themas, vorbelegt mit `Zu „<Thema>“ (<Ticket>) möchte ich es anders: ` (ohne Marke, weil ein entschiedenes Thema keine annimmt) und fokussiert es.
- **AC-6:** Given Leitstände auf mehreren Rechnern / When die Themen gelesen werden / Then liest die Übersicht je Rechner mit laufendem Leitstand (lokal oder per `hc exec --on <rechner>`) alle `thema.json` höchstens alle 15 Sekunden und nie für einen nicht erreichbaren Rechner; schlägt das Lesen fehl oder ist eine Datei unlesbar, bleibt der letzte gute Stand stehen und die übrigen Themen erscheinen trotzdem. Ein Thema ohne Thema-Text, Ticket oder Möglichkeiten wird nie angezeigt.
- **AC-7:** Given eine Sitzung wartet (Karte in „Jetzt gerade“) / When der PO „Antworten“ anklickt / Then führt es in die Übersicht zum Block „Mit dir zu klären“ (gibt es dort ein offenes Thema zu ihrem Ticket, wird dieses zuerst gezeigt); gibt es keines, öffnet es die Sitzung in „Klassisch“, nie eine leere Stelle.
- **AC-8:** Given die alte Ansicht war Ziel von Tasten und Befehlen / When ⌘1 bis ⌘3 oder die Palette benutzt werden / Then schalten sie auf die drei verbliebenen Ansichten; kein Befehl führt noch auf „entscheidungen“.

## Scope
- Neu `core/herdr-app/openspec-cockpit/themen.js` (rein, ohne Import): Zeilen aus gelesenen `thema.json` bilden, offene und entschiedene trennen, sortieren, Vorbelegungstexte (geschätzt +70 Zeilen).
- `core/herdr-app/openspec-cockpit/main.js`: Umschalter ohne „Entscheidungen“, Lesen der Themen, Block „Mit dir zu klären“ und „Für dich entschieden“ in `landkarte`, „Nachfragen“/„Anders machen“ stellen das Eingabefeld, `zurFrage` führt in die Übersicht; `stapelSeite`, `kontext` und ihre Aufrufe entfallen (geschätzt +110 Zeilen, deutlich mehr entfallen).
- `docs/bedienung.md`, `changes/1380-uebersicht-themen.md`, vorhandene Tests, die die Ansicht „Entscheidungen“ fordern (u. a. `tests/test_herdr_app_ansichten_1261.py`, `test_herdr_app_cockpit_1229.py`), werden auf das neue Verhalten angepasst.
- Zusammen rund 180 Zeilen App-Code in 2 Dateien.

## Was darf sich nicht ändern
- Themenablage, Marken und Verlauf aus #1379 (`scripts/entscheidung.py`, Hooks); Karten und Antwortwege der Leiste „Jetzt gerade“ (#1334) außer dem Ziel von „Antworten“; Cockpit-Ansichten „Klassisch“ und „Backlog“; das Eingabefeld des Leitstands (#1257) samt Zustellung.

## Grenzen
- Gesprächsansicht über die ganze Fläche, Verlauf je Thema, Bilder im Dialog und groß, Themenüberschrift mit der ganzen Antwort des Leitstands: #1394, danach auf denselben Dateien.
- Aufräumen alter Themen: #1396. Ohne Leitstand eines Projekts gibt es dort keine Themen; Fragen solcher Projekte erreichen den PO weiter über „Jetzt gerade“.

## Migration
- Gemerkte Ansicht „entscheidungen“ fällt auf „cockpit“ (vorhandene Prüfung in `stand()`); keine neuen gemerkten Schlüssel außer dem Zwischenspeicher der Themen im Speicher der Ansicht.

## Test Plan
- Neu `tests/test_herdr_app_uebersicht_1380.py`, zuerst rot, erfundene Daten (Ticket `beispiel#812`, Themen „Beetplan teilen“ und „Link gültig“): Node-Läufe der reinen Funktionen aus `themen.js` (AC-2, AC-3 Reihenfolge und „Thema x von y“, AC-4 Vorbelegungen, AC-5 Auswahl, Alter, Obergrenze, AC-6 unlesbare und unvollständige Einträge) sowie Textprüfungen von `main.js` (AC-1 `ANSICHTEN`, AC-7, AC-8).
- Eigene Tests: AC-3 „Empfehlung nie dunkel gefüllt“ (Node-Lauf: alle Möglichkeiten erhalten dieselben Darstellungsmerkmale, die empfohlene nur zusätzlich das Wort „Empfehlung“ samt Grund); AC-6 (Node-Lauf mit Attrappe für `hc exec`: Lesen frühestens nach 15 Sekunden erneut, kein Lesen für nicht erreichbare Rechner, bei Fehler bleibt der letzte gute Stand).
- Messung über alle laufenden Sitzungen (Kriterium des Issues): Lauf der Zeilenbildung gegen die echten `thema.json` der erreichbaren Leitstände; jedes Thema zeigt Thema, Ticket, Möglichkeiten mit Folge und Empfehlung mit Grund, sonst wird es nicht angezeigt; Zahlen im Issue.
- Betroffene vorhandene Cockpit-Tests laufen mit und werden angepasst.

## Definition of Done
- Tests grün, vorher rot belegt; angepasste Alt-Tests begründet im Commit.
- `docs/bedienung.md` nachgezogen; Notizdatei `changes/1380-uebersicht-themen.md`.
- Beleg im echten Fenster nur bei ohnehin entsperrtem iMac (Hennings Geräte nur auf sein Wort); sonst als offen im Issue vermerkt.
