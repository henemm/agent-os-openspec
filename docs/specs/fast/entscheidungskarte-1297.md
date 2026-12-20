# Mini-Spec: entscheidungskarte-1297 (Issue #1297)

Das Cockpit zeigt bei einer Frage von Claude bisher nur die Frage und die Antwortknöpfe.
Der PO muss raten, worum es geht. Dieses Issue baut die „Entscheidungskarte mit Grundlage“
nach Entwurf A (Issue-Kommentar vom 19.12.): Claude legt zur Frage eine Grundlage ab, das
Cockpit zeigt sie als Karte im Aufbau von `docs/entscheidung-aufbau.md` (Heute, Danach mit
Beispiel, Was wegfällt, Möglichkeiten mit Folge, Empfehlung mit Grund).

## Scope

- In: Datei-Format der Grundlage, Befehl zum Ablegen, Karte im Cockpit (eigene Datei),
  Kasten bei fehlender Grundlage, rechte Spalte „Betroffene Tickets“, Antworten aus den
  Möglichkeiten.
- Out: Freigabe-Karte aus dem Briefing, Vergrößern der Bilder, Aufräumen nach der Antwort
  (eigenes Folge-Issue, Teil von #1291); #1262, #1310, #1317; nur die nötigste Einbindung in
  `main.js`.

## Was ändert sich

- **Grundlage-Datei** `~/.openspec/entscheidungen/<id>.json`: `version`, `id`, `art`
  (`frage` oder `gestaltung`), `frage`, `heute`, `danach`, `wegfall`, `moeglichkeiten`
  (mindestens 2, je `id`, `titel`, `folge`), `empfehlung` (`id`, `grund`), `tickets`
  (`repo`, `nr`), `bilder` (`titel`, `url`).
- **Befehl** `scripts/entscheidung.py ablegen`: prüft die Pflichtteile, lehnt mit Nennung des
  fehlenden Teils ab, schreibt die Datei, setzt die Labels `openspec.frage.<id>` und
  `openspec.grundlage.<id>` am eigenen Terminal, räumt Dateien älter als 30 Tage weg.
  `core/agents/leitstand.md` und `docs/entscheidung-aufbau.md` verweisen auf ihn.
- **Cockpit** `grundlage.js` (rein: lesen, prüfen, Antworten ableiten) und `karte.js`
  (Zeichnung); `entscheidungen.js` hängt die Grundlage an den Stapel; `main.js` lädt sie
  und ruft die Karte auf.

## Acceptance Criteria

- **AC-1:** `entscheidung.py ablegen` mit allen Pflichtteilen schreibt eine gültige
  Grundlage-Datei und setzt beide Labels (`openspec.frage.<id>`, `openspec.grundlage.<id>`
  mit vollem Pfad) am eigenen Terminal.
- **AC-2:** `entscheidung.py ablegen` lehnt ab (Exit ungleich 0, nennt den fehlenden Teil),
  wenn Frage, Heute, Danach, Was wegfällt, mindestens zwei Möglichkeiten, Empfehlung samt
  Grund oder Ticket (ohne `--ohne-ticket`) fehlen; es entsteht keine Datei und kein Label.
- **AC-3:** Bei `art` gleich `gestaltung` ist mindestens ein Bild für „Heute“ und je
  Möglichkeit eines Pflicht; fehlen Bilder, lehnt der Befehl ab.
- **AC-4:** `grundlage.js` leitet aus den Möglichkeiten die Antworten ab: Text ist der Titel
  (bei Gestaltung „Vorschlag n: Titel“), Beschreibung die Folge, die Empfehlung ist
  markiert und trägt den Grund.
- **AC-5:** `grundlage.js` meldet fehlende Teile einer unvollständigen oder fehlenden
  Grundlage als Liste, damit das Cockpit sie benennen kann.
- **AC-6:** `karte.js` bildet aus der Grundlage ein reines Kartenmodell (testbar über node), das die Abschnitte Heute, Danach, Was wegfällt, Möglichkeiten mit Folge und Empfehlung mit Grund enthält; „Heute“ nennt auch, warum die Frage jetzt ansteht. Die Karte zeigt die Abschnitte Heute, Danach, Was wegfällt, Möglichkeiten mit
  Folge und Empfehlung mit Grund; Bilder stehen nebeneinander mit Titel, ein Klick öffnet
  die Adresse im Browser.
- **AC-7:** Das Kartenmodell liefert bei fehlender Grundlage den Kasten. Fehlt die Grundlage, zeigt das Cockpit den Kasten „Hier fehlt die Grundlage.“
  mit den fehlenden Teilen und den Knöpfen „Grundlage anfordern“ (sendet die Liste an die
  Sitzung, Karte bleibt) und „Trotzdem antworten“; Sitzungen ohne Grundlage-Label verhalten
  sich genauso.
- **AC-8:** Das Kartenmodell liefert für die rechte Spalte je Ticket `#nr · repo`, Titel und Ziel aus der
  Zusammenfassung mit „Ganzes Issue öffnen“; ohne Ticket „Claude hat kein Ticket genannt.“,
  ohne Zusammenfassung „Claude hat dieses Ticket noch nicht zusammengefasst.“
- **AC-9:** Das Kartenmodell liefert bei nicht erreichbarem Rechner den Text. Ist der Rechner nicht erreichbar, steht „Die Grundlage lässt sich gerade nicht
  laden. <Rechner> antwortet nicht.“; die Frage bleibt beantwortbar.
- **AC-10:** Eine Entscheidung je Karte: `entscheidung.py ablegen` lehnt eine Frage mit mehr
  als einem Fragezeichen ab und nennt den Grund; nie zwei Entscheidungen in einer Frage.
- **AC-11:** Eine Antwort über die Karte wird zugestellt und leert beide Labels; bestehende
  Entscheidungs-, Cockpit- und Issue-Tests bleiben grün.

## Test Plan

- `tests/test_entscheidungskarte_1297.py`: Kartenmodell aus `karte.js` (AC-6 bis AC-9) über node;
  Befehl (Pflichtteile, Ablehnung, Labels über
  ersetztes `hc`, Aufräumen) und `grundlage.js` über node (Antworten, fehlende Teile), zuerst rot.
- Bestehende Cockpit-Tests (1229, 1282, 1264, 1278) mit ergänzten Modul-Kopien grün.
- Nachweis „App benutzt“: Fenster-Beleg über den Leitstand (auf diesem Rechner kein Fenster).

## Definition of Done

- Alle Acceptance Criteria durch Tests belegt, Gesamtsuite grün.
- Anleitung `docs/bedienung.md` bzw. `docs/entscheidung-aufbau.md` angepasst, CHANGELOG
  unter `[Unreleased]`, Versions-Bump im PR.
- Rebase auf neuesten `origin/main` vor dem Ausliefern; Fenster-Beleg im Issue.
