# Mini-Spec: Cockpit lädt nach dem Einrichten nicht neu, Übersicht weiter unbrauchbar (#1490, Wiederaufnahme)

Problem: Nach der Auslieferung 4.112.19/4.112.20 und `herdr_app_cockpit.py einrichten` zeigte das Cockpit auf dem MacBook Pro weiter den alten Fehler (Leerfläche unter „Für dich entschieden“, keine Projektzeilen). Nachgestellt in einer zweiten herdr-app-Instanz mit eigenem `HERDR_APP_HOME`: `einrichten` schreibt jede Datei per Temp-Datei und `os.replace` (`scripts/herdr_app_leiste.py:49-54`); dabei lädt die Herdr-App die Mod nicht neu. Eine Änderung nur an Hilfsdateien (`themen.js`, `modell.js`) lädt ebenfalls nicht neu. Wird `main.js` an Ort und Stelle geschrieben (auch mit gleichem Inhalt), lädt die App neu und importiert alle Module frisch. Mit frisch geladenem Code sind Projektzeilen da und die drei alten Einträge verschwinden.

Mit neuem Code bleiben vier Mängel aus dem Befund des Leitstands (Kommentar 23.12. ~09:05 MEZ), im Testfenster bestätigt:
- Die aufgeklappte „Auslastung der Rechner“ (und ebenso ein hoher Themenblock) drückt die Projektliste auf gut eine Zeile zusammen; die Liste hat keine Mindesthöhe.
- Kopfzeile „1 Epic beauftragt, an keinem wird gearbeitet“ liest sich neben „Läuft gerade 17“ wie ein Widerspruch (gemeint ist: am beauftragten Epic arbeitet keine Sitzung).
- „Jetzt gerade“ nimmt den Titel aus dem Namen der Sitzung: abgeschnittene Namen („Grüne Ampe“) und Namen von Arbeitskopien („drifting-questing-bumblebee“, „feat-1491-go-abschaffen“); Leitstand-Sitzungen stehen als Arbeit in der Liste.
- Die Fußzeile „Es arbeiten:“ hat eine feste Höhe von einer Zeile und schneidet rechts ab („wild-serv…“).

## Acceptance Criteria
- **AC-1:** Given `scripts/herdr_app_cockpit.py einrichten` (und `scripts/herdr_app_projekte.py einrichten`) / When alle Dateien geschrieben sind / Then wird als letzter Schritt `main.js` der Mod an Ort und Stelle mit seinem Inhalt neu geschrieben (gleiche Datei, kein Ersetzen), damit die laufende App neu lädt. Ein Test belegt: nach `einrichten` (mit `HERDR_APP_HOME` im Temp-Ordner und Attrappe für `herdr-app check`) ist `main.js` die zuletzt geschriebene Datei des Mod-Ordners, und die Hilfsfunktion behält die Datei (gleiche inode, gleicher Inhalt). Rot mit dem bisherigen Stand.
- **AC-2:** Given die Übersicht „Alle Projekte“ (`leiste.js landkarte`) / When Themenblock und aufgeklappte Rechner-Auslastung mehr Platz wollen als da ist / Then behält die Projektliste (`lw-zeilen`) eine Mindesthöhe von 180 Punkt; Themenblock (`lw-themen`) und Auslastungstabelle (`lw-ra`) geben Höhe ab (schrumpfen bis 0, rollen innerhalb ihrer Fläche). Ein Test am Quelltext prüft `min_h(180)` an `lw-zeilen` und schrumpfbare, rollende `lw-themen`/`lw-ra`; rot mit dem bisherigen Stand.
- **AC-3:** Given beauftragte Epics, an denen keine Sitzung arbeitet / When die Kopfzeile berechnet wird (`modell.js landkartenKopf`) / Then heißt sie „1 Epic beauftragt, noch ohne Sitzung“ bzw. „N Epics beauftragt, noch ohne Sitzung“; arbeiten an einigen: „N Epics beauftragt, an A wird gearbeitet“ (unverändert), an dem einen: „1 Epic beauftragt, daran wird gearbeitet“ (unverändert). Der Satz „an keinem wird gearbeitet“ kommt nicht mehr vor.
- **AC-4:** Given eine laufende Sitzung mit Ticketnummer, deren Ticket als Teil eines Epics bekannt ist / When „Jetzt gerade“ gezeichnet wird (`jetztGerade`) / Then steht der Ticket-Titel aus GitHub statt des Sitzungsnamens. Ist kein Titel bekannt und sieht der Name wie eine Arbeitskopie aus (nur Kleinbuchstaben, Ziffern, Bindestriche/Unterstriche, mindestens ein Bindestrich, kein Leerzeichen), steht „#<Ticket>“, ohne Ticket „einer Sitzung“ (z. B. „Lässt „#3936“ gegenprüfen“). Sitzungen mit Label `openspec.rolle=leitstand` zählen weder in „Läuft gerade“ noch in „Es arbeiten:“.
- **AC-5:** Given die Fußzeile „Es arbeiten:“ / Then hat sie keine feste Höhe mehr und bricht um (`flex_wrap`), statt rechts abzuschneiden.
- **AC-6:** Given die echte App auf dem MacBook Pro nach Auslieferung und `herdr_app_cockpit.py einrichten` / When `herdr-app shot` in der Ansicht „Cockpit“ / Then sind Projektzeilen zu sehen, keine Leerfläche; das Bild steht im Issue. Vorher im Testfenster (zweite Instanz, eigenes `HERDR_APP_HOME`, erfundene Themen über `OPENSPEC_THEMEN_DIR`) drei Zustände: nur Entschiedenes, nur Offenes, gar nichts, jeweils mit aufgeklappter Auslastung und sichtbaren Projektzeilen.

## Nicht dabei: iMac
Das ursprüngliche Ticket nannte „MacBook Pro und iMac“. Auf dem iMac gibt es kein Leitstand-Layout (`einrichten` meldet dort „weder layouts/openspec.json noch layouts/main.json gefunden“, Kommentar des Leitstands 23.12. ~09:05 MEZ); der Auftrag des Leitstands an diese Sitzung (23.12.) legt die Abnahme ausdrücklich auf das MacBook Pro. Das Einrichten auf dem iMac ist damit keine Abweichung, sondern dort heute nicht möglich; ob der iMac ein Leitstand-Layout bekommen soll, entscheidet der Leitstand getrennt.

## Nicht dabei: Wortlaut der Sätze unter „Für dich entschieden“
Dass die Sätze nicht sagen, was entschieden wurde (Befund Punkt 2, zweiter Teil), gehört zu #1502 (Entscheidungskarten aus dem Live-Zustand, parallel in Arbeit); hier verschwinden nur die fremden alten Einträge durch das Neuladen (AC-1).

## Was darf sich nicht ändern
- Filter „Für dich entschieden“ (nur Leitstand, 24 Stunden) und `themen.js` bleiben unverändert (parallel ändert #1502 die Entscheidungskarten).
- Einrichten bleibt „alles oder nichts“ für den Inhalt; die gezeigte Ansicht wird nie umgeschaltet (#1238).
- „Braucht dich“, „Als Nächstes“, „Heute fertig“ und die Projekt- und Epic-Stufen bleiben unverändert.

## Manuelle Test-Schritte
1. Keine (Nachweis per `herdr-app shot`, AC-6).

## Scope
- **Affected Files:** `scripts/herdr_app_leiste.py` (Hilfsfunktion `neu_laden`), `scripts/herdr_app_cockpit.py`, `scripts/herdr_app_projekte.py`, `core/herdr-app/openspec-cockpit/leiste.js`, `core/herdr-app/openspec-cockpit/modell.js`, `core/herdr-app/openspec-cockpit/main.js` (nur `themenBloecke`, `auslastungTabelle`), `tests/test_cockpit_neuladen_1490.py` (neu), betroffene bestehende Tests (Kopfzeilen-Text), `docs/bedienung.md` (Kopfzeile, Einrichten lädt neu), `changes/1490-cockpit-neuladen.md`
- **Estimated Changes:** ~40 Zeilen App-Code in 6 Dateien (je 1–12 Zeilen); über der Dateigrenze von 5, aber ein zusammenhängender Fehlerbefund, kleine Änderungen je Datei.
- Abstimmung mit #1502 (t163, ändert `themen.js`/`main.js`): nur zwei Zeilen in `main.js`, angesagt per `hc send`.

## Definition of Done
- [ ] AC 1–5 je durch automatischen Test belegt, zuerst rot
- [ ] Testfenster-Bilder (AC-6, drei Zustände) und Bild der echten App auf dem MacBook Pro im Issue
- [ ] Bestehende Cockpit-Tests grün

## Test Plan
- `pytest tests/test_cockpit_neuladen_1490.py` (neu; `modell.js` per `node`, Layout am Quelltext, Einrichten mit Temp-`HERDR_APP_HOME`)
- `pytest tests/ -k "cockpit or herdr_app or leitstand or 1490 or 1380"` (Regression)
