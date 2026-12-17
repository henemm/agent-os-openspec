# Context: #1172 Liste „Braucht dich“ über alle Rechner

## Request Summary
Eine Liste in der neuen Herdr-App mit allem, was vom PO gebraucht wird, über alle Rechner, bis zum Ende des Umzugs auch aus dem alten herdr. Umfang jetzt: Analyse und Entwurf. Bau erst nach PO-Wahl und freigegebener Spec.

## Auftrag (Steuerung t1, bei Übergabe weitergeben)
Herdr-first, Regeln vor Modell. Nur erfundene Daten, auch im Bild „Heute“. Ausgelieferte Dateien von Ticket-Spalte, Lagebild und Asks nicht verändern; #1150, henemm-infra#769 und #770 laufen parallel, deren Dateien nicht anfassen. Nach dem Entwurf `hc send t1` mit Bildpfaden, PO per AskUserQuestion wählen lassen, Wahl wörtlich ins Issue. Am Ende nur das eigene Fenster (t34) schließen.

## Vorhandenes
| Quelle | Liefert | Lücke |
|---|---|---|
| `terminals()`/`agents()` der App (alle verbundenen Rechner) | Status `blocked` samt Frage und Optionen, Labels `openspec.*` | altes herdr fehlt |
| Label `openspec.turn=du`, `openspec.next` | wer dran ist, welches Freigabewort | kein Wortlaut der Frage |
| Asks (`~/.config/herdr-app/mods/asks`, MIT) | Antwort zustellen, Nachprüfung, Veraltet-Erkennung | nur neue App, Fließtext per Modell und nur mit Fragezeichen, kein Zusammenfassen |
| `lagebild.json` | `wartet_auf` je Ticket | nur Vorhaben des Dirigenten |
| altes herdr: `herdr [--machine X] agent list/read/prompt` | Status und Plugin-Tokens (`state=du`, `next`), lesen, antworten | Tokens nur bei Workflow-Sitzungen |

## Analysis

### Regeln (ohne Modell)
1. **Eintrag entsteht** bei `blocked` oder `openspec.turn=du` (altes herdr: Token `state=du`). Ruhende Sitzungen ohne beides zählen nur in der Zeile „ausgeblendet“.
2. **Zusammenfassen:** gleiches Projekt und gleicher Fragetext nach Vereinheitlichung (Leerraum, Groß/Klein, Satzzeichen) mit gleichen Antworten. Sinngleiche, anders formulierte Fragen bleiben getrennt. Freigabewörter werden nie zusammengefasst: Jede gilt nur für ihre Sitzung.
3. **Reihenfolge:** Zahl der aufgehaltenen Arbeiten (wartende Sitzungen des Eintrags plus Tickets, deren `wartet_auf` sie nennt), danach Wartezeit.
4. **Verschwinden:** Dialog weg, Label nicht mehr `du`, neuer Zug oder Sitzung geschlossen. Nicht erreichbarer Rechner: Einträge bleiben ausgegraut mit Alter, nie stillschweigend weg.

### Freigabewörter
- `phase_listener.py` wertet nur Nachrichten, deren erste Zeile mit dem Wort beginnt. Nachrichten einer anderen Sitzung kommen mit `<hc from=…>` davor an und wirken deshalb nicht.
- Befund: Asks nimmt die beste Antwort auch per App-Befehl `asks.accept` entgegen; so ein Befehl ist laut App-Anleitung von außen aufrufbar, also auch aus einer Sitzung. Die neue Liste bekommt **keinen** Befehl zum Antworten, nur Klick und Eingabe im Feld; höchstens „Liste öffnen“.
- Keine Vorauswahl, kein „alles freigeben“. Direkt vor dem Senden wird geprüft, ob die Sitzung noch auf dasselbe wartet.
- Grenze: Wer absichtlich ohne Absender sendet, konnte das schon vorher (Leitlinie: keine Umgehungs-Abwehr).
- Vor dem Bau zu belegen: Nachricht aus einer Erweiterung kommt ohne Absender-Vermerk an (App-Version prüfen).

### Altes herdr
Wort- und Textantworten über `herdr agent prompt`: technisch vorhanden. „herdr tippt nie“ meint selbsttätiges Tippen; hier handelt der PO per Klick. Auswahldialoge dort nur hinspringen, weil ein Tastendruck ohne sichere Nachprüfung danebengehen kann. Fällt nach dem Umzug weg.

### Varianten
| | A (Empfehlung): Spalte rechts | B: eigene Seite |
|---|---|---|
| Ort | ersetzt Asks im oberen Teil der rechten Spalte (320 px), Ticket-Karten darunter bleiben | öffnet sich über dem Gespräch, links nur ein Zähler |
| Stärke | immer sichtbar, Antwort neben der Arbeit | voller Wortlaut und Zusammenhang vor der Antwort |
| Schwäche | wenig Platz für Zusammenhang, nur ein Eintrag aufgeklappt; bei vielen Fragen rutschen die Ticket-Karten nach unten | muss geöffnet werden, verdeckt das Gespräch |

Gekippte Entscheidung: keine. Bei A löst die Liste Asks im Layout ab (Asks bleibt installiert). Die Ticket-Spalte bleibt unverändert.

### Umfang des Baus (Schätzung)
Eigene Erweiterung unter `core/herdr-app/`, Regelmodell als reine Funktionen plus Zeichnung plus Abruf des alten herdr: 350 bis 450 Zeilen App-Code, über der Grenze von 250. Vorschlag: zwei Schritte, erst neue App, dann altes herdr. Modell ist für die Regeln oben nicht nötig; Fließtextfragen ohne Label erscheinen nicht, das ist die benannte Lücke.

### PO-Wahl 2026-12-17: A, Spalte rechts
Verworfen: B und „beides verbinden“. Wortlaut im Issue. Nächster Schritt: Spec (`/30-write-spec #1172`), zugeschnitten auf zwei Schritte mit je einem eigenen Issue (erst neue App, dann altes herdr); Bau erst nach Freigabe durch den PO. Die Asks-Dateien ändern sich gerade durch andere, nur lesen.
