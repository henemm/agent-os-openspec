# Mini-Spec: Entscheidungskarten sind abgeleitet, nicht gespeichert (#1502)

## Problem

Eine Entscheidungskarte ist heute gespeicherter Zustand: `entscheidung.py ablegen` schreibt ein Thema
`zustand: offen`, und die Karte bleibt sichtbar, bis jemand sie ausdrücklich schließt (`schliessen`,
Freigabe-Beleg, `pruefen` bei geschlossenem Ticket) oder die 4-Stunden-Regel (#1489) greift. Jede Antwort
auf einem anderen Weg (Arbeitssitzung, Gespräch, „keine davon“), jeder verpasste Schritt und jeder hängende
Leitstand lässt eine Karte stehen, die nicht mehr offen ist (PO 23.12.2026: „Es ist ein Fehler in deinem
Konzept“).

## Prinzip

Die Karte erscheint nur, solange ihre Grundlage jetzt wirklich auf den PO wartet; das wird bei jedem Lesen
aus dem Live-Zustand der Sitzungen abgeleitet. Im Zweifel ist die Karte weg. Das Thema (`thema.json`) bleibt
als Archiv mit Verlauf erhalten; Schließen am Ticket ist Protokoll, nicht Voraussetzung fürs Verschwinden.

## Änderung

### 1. Ablegen (`scripts/entscheidung.py`)

- **Wartestelle:** `ablegen --fuer <adresse>` liest `hc get <adresse> --json` (Adresse wie angegeben, auch
  `<rechner>/<adresse>`). Lebt die Sitzung (`state` ≠ `gone`) und wartet sie (`status.state` ist `idle`,
  `done` oder `blocked`), speichert das Thema `wartestelle: {"adresse": <fuer>, "turn": <turn>}`. Sonst
  (arbeitet, beendet, `hc` scheitert) kein Feld `wartestelle` und auf STDERR
  `WARNUNG=Sitzung <fuer> wartet nicht (<Grund>): keine Karte; erneut ablegen, sobald sie wartet`;
  Grundlage, Labels und Thema entstehen trotzdem, Exit 0.
- **Ablegender Leitstand:** Jedes Thema speichert `leitstand: <HC_TERMINAL_ID>`.
- **Vorschlag:** Jedes `ablegen` setzt `vorschlag: "offen"` und entfernt `gewaehlt`, `verworfen` und
  `po_eingetragen` eines früheren Vorschlags. `geprueft`, `gemahnt` und `genannt` schreibt `ablegen` nicht mehr.
- **`verwerfen <schlüssel> --grund "<ein Satz>"`** (neu): nur bei offenem Thema, Grund Pflicht und ohne
  Zeilenumbruch. Setzt `vorschlag: "verworfen"`, `verworfen: {"grund", "zeit"}`, hängt den Eintrag
  `{"von": "Leitstand", "text": "Vorschlag verworfen: <grund>"}` an den Verlauf, entfernt die Labels der
  Grundlage am eigenen Terminal, Ausgabe `VERWORFEN=<schlüssel>`. Das Thema bleibt `offen` (Archiv) ohne
  Karte, bis neu abgelegt wird. Fehler: `FEHLER=…`, Exit 1.
- **Marke auswerten (deterministisch, neue Funktion):** Eine Eingabe `[Thema <k>] Ich wähle: <Titel>`, deren
  Titel exakt (nach `strip`) dem Titel einer Möglichkeit des offenen Themas gleicht, setzt
  `vorschlag: "gewaehlt"`, `gewaehlt: <id>`; eine Eingabe `[Thema <k>] Keine davon` (Groß-/Kleinschreibung
  egal, nach `strip`) setzt `vorschlag: "verworfen"` mit Grund „Der PO hat keine der Möglichkeiten gewählt“.
  Beides entfernt die Labels der Grundlage am Terminal, an dem die Eingabe ankam. Jede andere Eingabe mit
  Marke (Nachfragen) ändert den Vorschlag nicht. Nur bei `vorschlag: "offen"`.
- **`schliessen … --wahl <id>`** (neu, optional): `id` muss eine Möglichkeit des Themas sein, sonst
  `FEHLER=`; ohne `--wahl` gilt `gewaehlt`, falls gesetzt. Das entschiedene Thema speichert `wahl: <id>`.
- **Weg:** `PRUEFFRIST`. `geprueft <schlüssel>` bleibt als Befehl ohne Wirkung (gibt weiter
  `GEPRUEFT=<schlüssel>` aus, schreibt nichts), damit ältere Leitstand-Aufträge nicht brechen.
  `pruefen` (Ticket zu → `erledigt`) und der Freigabe-Beleg bleiben als Protokoll.

### 2. Antwort in der Arbeitssitzung (`core/hooks/herdr_needs_you.py`, `thema_zug`)

- Bei `UserPromptSubmit` mit Marke ruft der Hook nach dem Eintrag die Marken-Auswertung aus 1. auf.
- Bei `UserPromptSubmit` ohne Marke in **jeder** Sitzung (nicht nur Leitstand): Ist die Eingabe nicht fremd
  (`FREMD`) und nicht leer und gibt es im lokalen Themenordner ein offenes Thema mit
  `wartestelle.adresse == HC_TERMINAL_ID` (Adresse ohne Rechner-Teil) und `po_eingetragen` ≠
  `wartestelle.turn`, kommt die Eingabe als Eintrag „PO“ in dessen Verlauf und `po_eingetragen` wird auf
  `wartestelle.turn` gesetzt (je Wartestelle einmal). Fail-open wie bisher.

### 3. Cockpit leitet ab (`core/herdr-app/openspec-cockpit/`)

- **Lesen (`main.js`, `THEMEN_LESEN`):** Das Skript läuft wie bisher auf dem Rechner des Leitstands. Für
  jedes Thema mit `zustand: offen` und `vorschlag` `offen` (oder fehlend) holt es dort per
  `hc get <adresse> --json` (Programm: `$HC`, sonst `hc` im Pfad, sonst `~/.local/bin/hc`; höchstens 5 s je
  Aufruf) den Live-Zustand und liefert ihn als `live` mit: bei Wartestelle `{state, turn, status}` der
  Arbeitssitzung, sonst `{state, rolle}` des Terminals `leitstand` (`rolle` = Label `openspec.rolle`).
  Scheitert der Aufruf: `live: null`.
- **Regel (`themen.js`, rein, neue exportierte Funktion `wartetAufPO(d, live)`):** wahr genau dann, wenn
  `zustand == "offen"`, `vorschlag` fehlt oder `"offen"` ist, und
  - mit `fuer`: `wartestelle.turn` ist eine Zahl, `live` vorhanden, `live.state` ≠ `gone`, `live.status` in
    `idle`/`done`/`blocked` und `live.turn == wartestelle.turn`;
  - ohne `fuer`: `live` vorhanden, `live.state` ≠ `gone` und `live.rolle == "leitstand"`.
  Alles andere (auch alte Themen ohne `wartestelle`/`leitstand`, unlesbares `live`) ist falsch.
- **„Mit dir zu klären“ (`zeilen`):** offen sind nur noch Themen mit `wartetAufPO`; der Filter `geprueft`
  und `PRUEFFRIST` entfallen. Jede offene Zeile trägt zusätzlich `grundlage`. Neu: optionaler Parameter
  `weg` (Set aus `"<rechner>/<schlüssel>/<grundlage>"`) blendet Zeilen aus. Die Themenansicht (`thema.js
  ansicht`) folgt `zeilen` unverändert.
- **Sofort weg nach Klick:** Nach „Ich wähle: …“ oder „Keine davon“ (Übersicht und Themenansicht) merkt das
  Cockpit die Zeile in `weg`; sie verschwindet, ohne den nächsten Lesetakt abzuwarten. „Nachfragen“ ändert
  nichts.
- **Knopf „Keine davon“:** In jeder Themenzeile neben „Nachfragen“ und in der Themenansicht unter den
  Möglichkeiten; ein Klick schickt sofort `[Thema <schlüssel>] Keine davon` an den Leitstand des Themas
  (`keineText(schluessel)` in `themen.js`, Weg wie „Ich wähle“).
- **Stapel-Karten (`entscheidungen.js`, `stapel`):** neue Option `lebend` (Set der Grundlage-Kennungen aller
  offenen Zeilen aus `zeilen`). Eine Karte aus einem Label `openspec.frage.<id>` erscheint nur, wenn `lebend`
  die `<id>` enthält; fehlt `lebend`, erscheint keine. Dialoge und Fußzeilen-Karten (`eintrag`) bleiben
  unverändert.
- **„Für dich entschieden“ (#1490-Zusatz):** Hat das Thema `wahl` und gibt es die Möglichkeit, heißt die
  Zeile „<Thema>: <Titel der gewählten Möglichkeit>“, der Satz steht klein darunter; ohne `wahl` ist das
  Thema der Titel, der Satz klein darunter. Ticket und „Anders machen“ bleiben.

### 4. Aufräumwege, die das Prinzip überflüssig macht (`core/hooks/leitstand_warten.py`)

- **Weg:** `_mahnen` (4-Stunden-Meldung) und die Meldung „… wartet nicht mehr darauf: bitte nachsehen und
  selbst schliessen“ samt Feld `genannt`. Die Zusatz-Abnahme „Meldung an den Leitstand des Projekts“
  erledigt sich damit, weil es die Meldung nicht mehr gibt.
- **Bleibt als Protokoll:** Ticketabgleich (`tickets_pruefen`) und Freigabe-Beleg → `erledigt` mit der
  Zeile „Thema … erledigt: der PO hat dort freigegeben“. Diese Zeile und der Abgleich gelten nur noch für
  Themen, deren Ticket-Repo (letzter Teil, normalisiert) zu den Projektnamen des laufenden Leitstands gehört
  (`themen_erledigen` bekommt `projekt`).

### 5. Leitstand-Auftrag und Anleitung

- `core/agents/leitstand.md`: 4-Stunden-, `geprueft`- und „selbst schliessen“-Texte raus (Startschritt 5,
  Absatz nach der Wartemeldung, „Abgleich (#1489)“, „Wartet die Sitzung ohne Freigabe nicht mehr …“). Neu:
  „Nach `ablegen --fuer` schickst du der wartenden Sitzung nichts: jede Eingabe dort beendet die Karte.
  Meldet `ablegen` `WARNUNG=Sitzung … wartet nicht`, legst du erneut ab, sobald sie wartet.“ — „Verwirft
  der PO alle Möglichkeiten im Gespräch, rufst du sofort
  `python3 scripts/entscheidung.py verwerfen <schlüssel> --grund "<ein Satz>"` auf; neue Möglichkeiten legst
  du danach mit `ablegen` neu ab.“ — „Wahl und ‚Keine davon‘ aus dem Cockpit wirken von selbst; du
  schließt danach wie bisher mit `schliessen`, bei einer Wahl mit `--wahl <id>`.“ Der Absatz zum Leeren von
  Labels bei Antwort im Gespräch verweist auf `verwerfen` bzw. `schliessen`.
- `docs/bedienung.md`: Satz „Ein Thema verschwindet aus dem Block, sobald …“ ersetzt durch: „Ein Thema steht
  im Block nur, solange es wirklich auf dich wartet: bei einer Frage einer Arbeitssitzung, solange diese
  Sitzung wartet und noch keine Eingabe bekommen hat; bei einer eigenen Frage des Leitstands, solange dieser
  Leitstand läuft. Wählst du eine Möglichkeit oder „Keine davon“, verschwindet es sofort. Der Verlauf bleibt
  im Archiv.“ Dazu der Knopf „Keine davon“ und die neue Form von „Für dich entschieden“.

## Sichtbare Änderung (Wortlaut)

- Neuer Knopf „Keine davon“ in jeder Zeile unter „Mit dir zu klären“ (rechts neben „Nachfragen“, gleiche
  Form) und in der Themenansicht unter den Möglichkeiten. Er schickt „[Thema <schlüssel>] Keine davon“.
- „Für dich entschieden“: Titelzeile „<Thema>: <gewählte Möglichkeit>“ bzw. „<Thema>“, darunter klein der Satz.
- Karten verschwinden ohne Zutun, sobald die fragende Sitzung eine Eingabe bekommt, wieder arbeitet oder
  endet, bzw. sobald der fragende Leitstand endet.
- Gestaltung beider Punkte hat der Leitstand am 23.12.2026 im Issue festgelegt (Kommentare „Entscheidung
  Leitstand“ und „Zusatz aus #1490“); kein eigener Entwurf.

## Acceptance Criteria

- **AC-1:** Given eine Arbeitssitzung wartet mit `turn` 7 und der Leitstand legt mit `--fuer` dieser Sitzung ab / When das Cockpit liest / Then steht die Karte unter „Mit dir zu klären“ und im Stapel.
- **AC-2:** Given eine gebundene Karte steht / When der PO in der Arbeitssitzung antwortet (`turn` wird 8) / Then ist die Karte ohne Zutun eines Leitstands weg und die Eingabe des PO steht als Eintrag „PO“ im Verlauf des Themas (gleicher Rechner).
- **AC-3:** Given eine gebundene Karte steht / When die Arbeitssitzung wieder arbeitet, beendet ist oder `hc get` scheitert / Then erscheint die Karte weder in der Übersicht noch im Stapel.
- **AC-4:** Given die fragende Sitzung arbeitet beim Ablegen / When `ablegen --fuer` läuft / Then entsteht keine Wartestelle, STDERR nennt `WARNUNG=Sitzung … wartet nicht`, und das Cockpit zeigt keine Karte.
- **AC-5:** Given eine eigene Frage des Leitstands (ohne `--fuer`) / When der Leitstand weiterarbeitet oder der PO nachfragt / Then bleibt die Karte stehen; endet der Leitstand oder verliert er `openspec.rolle=leitstand`, ist sie weg.
- **AC-6:** Given eine offene Karte / When der PO im Cockpit „Ich wähle: <Titel>“ klickt / Then ist die Karte sofort weg, das Thema trägt `vorschlag: gewaehlt` mit der `id` der Möglichkeit, die Labels der Grundlage sind leer.
- **AC-7:** Given eine offene Karte / When der PO „Keine davon“ klickt / Then geht `[Thema <k>] Keine davon` an den Leitstand, die Karte ist sofort weg und das Thema trägt `vorschlag: verworfen`; ein neues `ablegen` zum Thema zeigt wieder eine Karte.
- **AC-8:** Given ein offenes Thema / When der Leitstand `entscheidung.py verwerfen <k> --grund "…"` aufruft / Then ist die Karte weg, der Verlauf hat „Vorschlag verworfen: …“, das Thema bleibt im Archiv offen; ohne Grund oder bei unbekanntem Thema `FEHLER=` und Exit 1.
- **AC-9:** Given eine Eingabe mit Marke, die keine Wahl und kein „Keine davon“ ist (Nachfragen, „Ich wähle:“ mit unbekanntem Titel) / When der Hook sie verarbeitet / Then bleibt der Vorschlag offen und die Karte stehen.
- **AC-10:** Given ein offenes Thema älter als 4 Stunden, dessen Grundlage noch wartet / When der Leitstand-Hook läuft und das Cockpit liest / Then gibt es keine 4-Stunden-Meldung, keine „selbst schliessen“-Meldung und die Karte bleibt sichtbar; `geprueft <k>` gibt `GEPRUEFT=<k>` aus und ändert nichts.
- **AC-11:** Given ein Thema eines fremden Projekts liegt im Themenordner / When der Leitstand-Hook eines anderen Projekts läuft / Then meldet und ändert er dieses Thema nicht; Freigabe-Beleg und Ticketabgleich wirken nur für Themen des eigenen Projekts.
- **AC-12:** Given ein vor dieser Änderung abgelegtes offenes Thema ohne `wartestelle` und ohne `leitstand` / When das Cockpit liest / Then erscheint keine Karte (im Zweifel weg).
- **AC-13:** Given `schliessen --wahl b` bzw. ein Thema mit `gewaehlt: b` und `schliessen` ohne `--wahl` / When der Leitstand schließt / Then trägt das entschiedene Thema `wahl: b`; „Für dich entschieden“ zeigt „<Thema>: <Titel von b>“ mit dem Satz klein darunter, ohne `wahl` das Thema als Titel; `--wahl` mit unbekannter id gibt `FEHLER=`.

## Was darf sich nicht ändern

- Verlauf, Bilder, Marke `[Thema <k>]`, `zuordnen`, `zeigen`, `themen`, `pruefen`, `schliessen` ohne `--wahl`.
- Dialog- und Fußzeilen-Karten im Stapel, Zustellung (`zustellen`) und Löschen der Grundlage-Datei.
- `ablegen` lehnt weiter unvollständige Grundlagen ab; Labels werden weiter gesetzt.
- Der Lesetakt der Themen (höchstens alle 15 s je Rechner, nie bei getrenntem Rechner).

## Known Limitations

- Den Verlaufseintrag aus der Arbeitssitzung (AC-2) gibt es nur, wenn Arbeitssitzung und Leitstand auf
  demselben Rechner laufen (gleicher Themenordner, Adresse ohne Rechner-Teil). Auf einem anderen Rechner
  verschwindet die Karte trotzdem; die Antwort steht dann nur in der Arbeitssitzung.
- Alte offene Themen verschwinden mit der Auslieferung aus dem Cockpit; was noch offen ist, legt der
  Leitstand neu ab.

## Scope

App-Code: `scripts/entscheidung.py`, `core/hooks/herdr_needs_you.py`, `core/hooks/leitstand_warten.py`,
`core/herdr-app/openspec-cockpit/themen.js`, `entscheidungen.js`, `main.js`; Text: `core/agents/leitstand.md`,
`docs/bedienung.md`, Notizdatei `changes/1502-entscheidungskarten-live.md`. Schätzung App-Code etwa +170/−70
Zeilen (über der Dateigrenze von 4–5 Dateien, ein Ticket nach Fast-Track-Entscheid im Intake, weil es ein
zusammenhängendes Konzept ist). Bestehende Tests zu #1489 (4-Stunden-Regel) und #1379 (`genannt`) werden an
das neue Prinzip angepasst.

## Test Plan

- Python (`tests/test_entscheidungskarten_live_1502.py`): `ablegen --fuer` mit gefälschtem `hc` (wartet /
  arbeitet / Fehler), `verwerfen`, Marken-Auswertung (Wahl, „Keine davon“, Nachfrage, unbekannter Titel),
  Verlaufseintrag aus der Arbeitssitzung über `thema_zug`, `schliessen --wahl`, `geprueft` ohne Wirkung,
  `leitstand_warten.themen_erledigen` ohne 4-Stunden-/„selbst schliessen“-Zeile und mit Projektfilter.
- Node (`node --test`): `wartetAufPO` für alle Fälle aus AC-1/3/5/12, `zeilen` mit `live` und `weg`,
  `stapel` mit `lebend`, „Für dich entschieden“ mit und ohne `wahl`, `keineText`.
- Durchlauf: echtes `ablegen --fuer` gegen eine wartende Testsitzung auf diesem Rechner, `THEMEN_LESEN`
  ausführen, Eingabe an die Sitzung, erneut lesen: Karte weg, Verlauf mit Eintrag „PO“.

## Definition of Done

- Alle AC durch Python- und Node-Tests belegt, zuerst rot, dann grün; betroffene Bestandstests (#1379, #1489, #1490, #1297) angepasst und grün.
- Durchlauf aus dem Test Plan auf diesem Rechner mit echtem `hc` belegt (Ausgabe als Artefakt).
- `leitstand.md` und `docs/bedienung.md` nachgeführt, Notizdatei `changes/1502-entscheidungskarten-live.md` vorhanden.
- Ausgeliefert und veröffentlicht; laufende Leitstände bekommen den neuen Auftrag.
