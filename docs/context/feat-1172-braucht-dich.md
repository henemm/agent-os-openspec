# Context: #1172 Liste „Braucht dich“ über alle Rechner

## Request Summary
Eine Liste in der neuen Herdr-App mit allem, was vom PO gebraucht wird, über alle Rechner (nur neue App, PO-Vorgabe 2026-12-17: altes herdr entfällt). Umfang jetzt: Analyse und Entwurf. Bau erst nach PO-Wahl und freigegebener Spec.

## Auftrag (Steuerung t1, bei Übergabe weitergeben)
Herdr-first, Regeln vor Modell. Nur erfundene Daten, auch im Bild „Heute“. Ausgelieferte Dateien von Ticket-Spalte, Lagebild und Asks nicht verändern; #1150, henemm-infra#769 und #770 laufen parallel, deren Dateien nicht anfassen. Nach dem Entwurf `hc send t1` mit Bildpfaden, PO per AskUserQuestion wählen lassen, Wahl wörtlich ins Issue. Am Ende Kurzmeldung an t3d (`hc send t3d`, seit 2026-12-17 statt t1) und nur das eigene Fenster (t36) schließen.

## Vorhandenes
| Quelle | Liefert | Lücke |
|---|---|---|
| `terminals()`/`agents()` der App (alle verbundenen Rechner) | Status `blocked` samt Frage und Optionen, Labels `openspec.*` | nichts |
| Label `openspec.turn=du`, `openspec.next` | wer dran ist, welches Freigabewort | kein Wortlaut der Frage |
| Asks (`~/.config/herdr-app/mods/asks`, MIT) | Antwort zustellen, Nachprüfung, Veraltet-Erkennung | Fließtext per Modell und nur mit Fragezeichen, kein Zusammenfassen |
| `lagebild.json` | `wartet_auf` je Ticket | nur Vorhaben des Dirigenten |

## Analysis

### Regeln (ohne Modell)
1. **Eintrag entsteht** bei `blocked` oder `openspec.turn=du`. Ruhende Sitzungen ohne beides zählen nur in der Zeile „ausgeblendet“.
2. **Zusammenfassen:** gleiches Projekt und gleicher Fragetext nach Vereinheitlichung (Leerraum, Groß/Klein, Satzzeichen) mit gleichen Antworten. Sinngleiche, anders formulierte Fragen bleiben getrennt. Freigabewörter werden nie zusammengefasst: Jede gilt nur für ihre Sitzung.
3. **Reihenfolge:** Zahl der aufgehaltenen Arbeiten (wartende Sitzungen des Eintrags plus Tickets, deren `wartet_auf` sie nennt), danach Wartezeit.
4. **Verschwinden:** Dialog weg, Label nicht mehr `du`, neuer Zug oder Sitzung geschlossen. Nicht erreichbarer Rechner: Einträge bleiben ausgegraut mit Alter, nie stillschweigend weg.

### Freigabewörter
- `phase_listener.py` wertet nur Nachrichten, deren erste Zeile mit dem Wort beginnt. Nachrichten einer anderen Sitzung kommen mit `<hc from=…>` davor an und wirken deshalb nicht.
- Befund: Asks nimmt die beste Antwort auch per App-Befehl `asks.accept` entgegen; so ein Befehl ist laut App-Anleitung von außen aufrufbar, also auch aus einer Sitzung. Die neue Liste bekommt **keinen** Befehl zum Antworten, nur Klick und Eingabe im Feld; höchstens „Liste öffnen“.
- Keine Vorauswahl, kein „alles freigeben“. Direkt vor dem Senden wird geprüft, ob die Sitzung noch auf dasselbe wartet.
- Grenze: Wer absichtlich ohne Absender sendet, konnte das schon vorher (Leitlinie: keine Umgehungs-Abwehr).
- Vor dem Bau zu belegen: Nachricht aus einer Erweiterung kommt ohne Absender-Vermerk an (App-Version prüfen).

### Varianten
| | A (Empfehlung): Spalte rechts | B: eigene Seite |
|---|---|---|
| Ort | ersetzt Asks im oberen Teil der rechten Spalte (320 px), Ticket-Karten darunter bleiben | öffnet sich über dem Gespräch, links nur ein Zähler |
| Stärke | immer sichtbar, Antwort neben der Arbeit | voller Wortlaut und Zusammenhang vor der Antwort |
| Schwäche | wenig Platz für Zusammenhang, nur ein Eintrag aufgeklappt; bei vielen Fragen rutschen die Ticket-Karten nach unten | muss geöffnet werden, verdeckt das Gespräch |

Gekippte Entscheidung: keine. Bei A löst die Liste Asks im Layout ab (Asks bleibt installiert). Die Ticket-Spalte bleibt unverändert.

### PO-Wahl 2026-12-17: A, Spalte rechts
Verworfen: B und „beides verbinden“. Wortlaut im Issue.

### Festlegungen für die Spec (gemessen/nachgelesen 2026-12-17)
**Dateien:** neu `core/herdr-app/braucht-dich/{modell.js,main.js,mod.json}`, `scripts/herdr_app_braucht_dich.py`, `tests/test_herdr_app_braucht_dich_1172.py`; Absatz in `docs/bedienung.md`, CHANGELOG, Version. Höchstens 250 Zeilen App-Code (Modell ~115, Zeichnung ~95, Skript ~40). Unverändert: alles unter `core/herdr-app/openspec-tickets/`, `scripts/herdr_app_leiste.py` (nur importieren: `lies`, `app`, `umschalten`, `schreibe`, `gezeigtes_layout`), Asks, Dateien von #1150, henemm-infra#769, #770.

**Quellen je Sitzung**
- `terminals()`: `address` (`rechner/t7`, lokal `t7`), `state`, `turn`, `status` (Wort), `report` (`app`, `kind`, `msg`), `labels["openspec.*"]`, `cwd`. `agents()`: `pane`, `since`, Namen. `machines()`: `layout` = `unavailable` heißt nicht erreichbar.
- Offener Dialog (`blocked`): `report.kind=question`, `msg` = `answer: <Frage> (<Antwort> · <Antwort>)`, „(Recommended)“ markiert die Empfehlung; `report.kind=permission`, `msg` = `approve <Werkzeug>: <Inhalt>`. Nummern und Beschreibungen aus `hc read <address> --json` (Feld `text`).
- Beendeter Zug (`idle`/`done`, nur Claude): Fußzeile der letzten Antwort aus `hc read`, einmal je (Adresse, `turn`): `❗ Du: <Schritt> — <warum>`, `⏳ Läuft noch: …`, `✅ Erledigt: …`. Nur Text nach der letzten vom PO gesendeten Eingabe zählt. Das Format ist durch `footer_gate.py` fest. Ohne Modell.

**Arten**
| Art | Bedingung | Fragetext | Antwort |
|---|---|---|---|
| Freigabe | Schritt `approved`/`go`, ohne lesbare Fußzeile `turn=du` + `next=approved` | `Anforderungen für „<Titel>“ freigeben?` (bei `go`: `Ergebnis für „<Titel>“ freigeben?`) | Knopf „Freigeben“ sendet genau dieses Wort |
| Ausnahme | Schritt `override` | `Einmalig am Prüfschritt vorbei?` | „Freigeben“ sendet `override` |
| Gerätetest | Schritt enthält „Test möglich“ | das Warum der Fußzeile | „Freigeben“ sendet `jetzt ist ein Test möglich` |
| Auswahl | Dialog mit Antworten | Frage aus dem Bericht | je Antwort eine Zeile; „empfohlen“ |
| Erlaubnis | `kind=permission` | `Darf die Sitzung <Werkzeug> benutzen: <Inhalt>?` | Antworten vom Bildschirm |
| Frage | übriges `❗ Du`, `turn=du` ohne Fußzeile, Dialog ohne Antworten | Warum bzw. Frage | „Andere Antwort …“ |

Unter dem Knopf immer `Sendet „<Wort>“ an diese Sitzung`. Aufgeklappt steht das Warum als Zusammenhang.

**hält N auf** = wartende Sitzungen des Eintrags plus offene Lagebild-Zeilen, deren `wartet_auf` (`repo#N`) eines ihrer Tickets nennt; sichtbar ab 2. Reihenfolge: N absteigend, dann längste Wartezeit. Ort der Datei aus `mods/openspec-tickets/installation.json`; fehlt sie, zählen nur Sitzungen.

**Zusammenfassen** nur Auswahl und Frage (gleiches Projekt, Fragetext und Antworten nach Vereinheitlichung). Antwort geht an jede Sitzung einzeln mit eigener Prüfung; scheitert eine, bleibt der Eintrag nur für diese.

**Antworten:** unmittelbar vorher `hc get <address> --json`: Zustand, `turn` und `msg` müssen gleich sein, sonst „Hat sich erledigt“ und nichts wird gesendet. Text: `hc send --json <address> <Text>` ohne `--force` (wartet auf einen angefangenen Entwurf). Auswahl: Nummer per `hc keys`, bei noch offenem Dialog `enter` (Ablauf wie Asks `main.js`). Mehrere Fragen in einem Dialog (Reiterleiste `←  ☐ …  →`): nur „Öffnen“. „Andere Antwort …“ gibt es bei offenem Dialog nicht (Auswahl, Erlaubnis), dort „Öffnen“. Während des Sendens sind die Knöpfe gesperrt, Doppelklick sendet einmal. Misserfolg: „Nicht angekommen“, der Eintrag bleibt.

**Kein Befehl zum Antworten** (kein `nextCommand`, kein geteilter Wert, der eine Antwort auslöst). Nachricht aus der Erweiterung muss ohne `<hc from=…>` ankommen: im Bau als Erstes an einer echten Claude-Sitzung belegen; Probe mit `cat` zeigt keinen Vermerk, sagt aber nichts, weil der Vermerk dort auch mit Kennung fehlt.

**Verschwinden:** beim nächsten Zeichnen, sobald der Zustand nicht mehr gilt. Rechner nicht erreichbar: letzte Einträge ausgegraut mit Alter, ohne Antwortknöpfe, „Rechner nicht erreichbar“.

**Ausgeblendet:** `N ausgeblendet: a pausiert, b fertig, c läuft noch, d unklar`, Nullteile entfallen; pausiert = `turn=wartet`, läuft noch = `working`, `turn=claude` oder `⏳`, fertig = `✅`, unklar = alles andere (neues Wort, sonst hieße Unerledigtes „fertig“). Klick klappt Namen auf, Klick auf Namen springt hin. Nur Sitzungen von Claude ohne Teilagenten.

**Leer:** Kopf ohne Zähler, Zeile „Nichts wartet auf dich“.

**Layout:** Skript `einrichten`/`entfernen`/`status` leitet `layouts/braucht-dich.json` (Titel „Braucht dich“) aus `layouts/openspec.json` ab: Block `openspec-tickets` wird zur Spalte 320 px aus `braucht-dich` und `openspec-tickets`, je halbe Höhe, beide scrollen für sich. Abweichung vom Entwurf: Karten rutschen nicht nach unten, weil die App feste Anteile verteilt. Asks fehlt in diesem Layout, bleibt installiert. Vor dem Kopieren `herdr-app check`; fremde gleichnamige Dateien werden nicht überschrieben; `entfernen` stellt das vorherige Layout wieder her.

**Grenzen:** Fragen im Fließtext ohne Fußzeile, Label oder Dialog erscheinen nicht, stehen aber unter „unklar“. Nur Claude-Sitzungen.

**Nachweis:** Modell über node, Skript gegen Wegwerf-Ordner (`HERDR_APP_HOME`), danach Durchlauf in der laufenden App mit erfundenen Sitzungen: je Rechner eine wartende, Antwort kommt an, Eintrag weg; zwei gleiche Fragen ergeben einen Eintrag. ADR: keine.

**Freigabe:** nur durch den PO (Auftrag t1), kein `auto-approve`.

**Nachtrag #1176 (2026-12-17):** Der Hook `core/hooks/herdr_needs_you.py` (nicht anfassen) meldet Warten auf den PO als `blocked`, `app=openspec`, `kind=question`, `msg` = Text der Fußzeile (max. 100 Zeichen). Das ist kein Dialog; `hc send` braucht dort `--force`. Die Spec ist maßgeblich, wo sie von den Festlegungen oben abweicht.
**Freigabe-Stand:** Am 2026-12-17 kam „approved“ zusammen mit einer Nachricht von t3d an, für den Stand vor diesem Nachtrag; nicht gewertet, neue Freigabe erbeten.
