# Adversary Dialog — entscheidungskarte-1297
Spec: docs/specs/fast/entscheidungskarte-1297.md
Datum: 2026-12-20 07:46

## Checkliste
- [x] **AC-1:** `entscheidung.py ablegen` mit allen Pflichtteilen schreibt eine gültige Grundlage-Datei und setzt beide Labels (`openspec.frage.<id>`, `openspec.grundlage.<id>` mit vollem Pfad) am eigenen Terminal.
- [x] **AC-2:** `entscheidung.py ablegen` lehnt ab (Exit ungleich 0, nennt den fehlenden Teil), wenn Frage, Heute, Danach, Was wegfällt, mindestens zwei Möglichkeiten, Empfehlung samt Grund oder Ticket (ohne `--ohne-ticket`) fehlen; es entsteht keine Datei und kein Label.
- [x] **AC-3:** Bei `art` gleich `gestaltung` ist mindestens ein Bild für „Heute“ und je Möglichkeit eines Pflicht; fehlen Bilder, lehnt der Befehl ab.
- [x] **AC-4:** `grundlage.js` leitet aus den Möglichkeiten die Antworten ab: Text ist der Titel (bei Gestaltung „Vorschlag n: Titel“), Beschreibung die Folge, die Empfehlung ist markiert und trägt den Grund.
- [x] **AC-5:** `grundlage.js` meldet fehlende Teile einer unvollständigen oder fehlenden Grundlage als Liste, damit das Cockpit sie benennen kann.
- [x] **AC-6:** `karte.js` bildet aus der Grundlage ein reines Kartenmodell (testbar über node), das die Abschnitte Heute, Danach, Was wegfällt, Möglichkeiten mit Folge und Empfehlung mit Grund enthält; „Heute“ nennt auch, warum die Frage jetzt ansteht. Die Karte zeigt die Abschnitte Heute, Danach, Was wegfällt, Möglichkeiten mit Folge und Empfehlung mit Grund; Bilder stehen nebeneinander mit Titel, ein Klick öffnet die Adresse im Browser.
- [x] **AC-7:** Das Kartenmodell liefert bei fehlender Grundlage den Kasten. Fehlt die Grundlage, zeigt das Cockpit den Kasten „Hier fehlt die Grundlage.“ mit den fehlenden Teilen und den Knöpfen „Grundlage anfordern“ (sendet die Liste an die Sitzung, Karte bleibt) und „Trotzdem antworten“; Sitzungen ohne Grundlage-Label verhalten sich genauso.
- [x] **AC-8:** Das Kartenmodell liefert für die rechte Spalte je Ticket `#nr · repo`, Titel und Ziel aus der Zusammenfassung mit „Ganzes Issue öffnen“; ohne Ticket „Claude hat kein Ticket genannt.“, ohne Zusammenfassung „Claude hat dieses Ticket noch nicht zusammengefasst.“
- [x] **AC-9:** Das Kartenmodell liefert bei nicht erreichbarem Rechner den Text. Ist der Rechner nicht erreichbar, steht „Die Grundlage lässt sich gerade nicht laden. <Rechner> antwortet nicht.“; die Frage bleibt beantwortbar.
- [x] **AC-10:** Eine Entscheidung je Karte: `entscheidung.py ablegen` lehnt eine Frage mit mehr als einem Fragezeichen ab und nennt den Grund; nie zwei Entscheidungen in einer Frage.
- [x] **AC-11:** Eine Antwort über die Karte wird zugestellt und leert beide Labels; bestehende Entscheidungs-, Cockpit- und Issue-Tests bleiben grün.

## Dialog

### Runde 1
**Adversary:** BROKEN. F1 (id-Kollision in derselben Sekunde), F2 (--id ohne Prüfung, Pfad-Ausbruch), F3 (kein Rückbau bei Labelfehler), F4 (Bildprüfung per Teilstring), F5 (doppelte Möglichkeit-ids), F6 (file://-URLs), F8 (ungültiges Ticket, Voll-Breit-Fragezeichen) mit Reproduktionen. AC-1..AC-11 sonst belegt.
**Implementierer:** Alle sieben behoben, je ein Test (16 neue, vorher rot).
Code reference: scripts/entscheidung.py:1
Code reference: core/herdr-app/openspec-cockpit/karte.js:5
Code reference: core/herdr-app/openspec-cockpit/main.js:479

### Runde 2
**Adversary:** VERIFIED. Alle Behebungen mit denselben Reproduktionen bestätigt, keine Regression (id-Format und parseInt in entscheidungen.js, Rollback, Wortgrenzen mit Unicode); 1110 Tests grün. F7 (LOW, Datei fehlt vs. Rechner nicht erreichbar) bewusst offen.
**Implementierer:** Keine weiteren Änderungen.
Code reference: core/herdr-app/openspec-cockpit/entscheidungen.js:154
Code reference: core/herdr-app/openspec-cockpit/grundlage.js:9

## Herkunft der Vorbedingungen

Keine Vorbedingungen aus Fremdquellen; Eingaben stammen aus Befehlsoptionen und der Grundlage-Datei.

## Verdict

VERDICT: VERIFIED

## Geprüfte Dateien

- sha256:c1aede89a312b1ec3d41f7e7c977e23fe57cf53df196a71b350be43c33d3c19c  core/herdr-app/openspec-cockpit/entscheidungen.js
- sha256:6ebdb0235d01941173e6313914fe38b4b25e0dd410aa06437c9ae8e2c97472a8  core/herdr-app/openspec-cockpit/grundlage.js
- sha256:0abcaa6095904a73fffb232e5eccdb31605ce49ea5175267ad1e9dd9f22d7150  core/herdr-app/openspec-cockpit/karte.js
- sha256:cefc1dc4acf8049340edd21bfe97d921efd06ea41c307cf56f312563c61398fc  core/herdr-app/openspec-cockpit/main.js
- sha256:1b7328cada9150917659d72302efc0f77641e0d102f39ab4771eec7158ee4650  scripts/entscheidung.py

## Prüfbasis

- base: 4977bae9d37ba37d5326d0ca927f0e444f531148
- blob:0b54072a3ff8bd0a1fae3f3031db4f23f4cdc503  core/herdr-app/openspec-cockpit/entscheidungen.js
- blob:5fb74e4f3956abcf85f4aaf93c6641d2e9392e89  core/herdr-app/openspec-cockpit/grundlage.js
- blob:68ccda14bbd00c752e5bb21b2fe19a242162bc66  core/herdr-app/openspec-cockpit/karte.js
- blob:ea5250f8e80ba004136b8a386796d6afb36fba19  core/herdr-app/openspec-cockpit/main.js
- blob:427885fc1240e900d6528e1b9947c82c41fc0e1f  scripts/entscheidung.py
- fp:0f909aa115866a708a0764e668328c8ca437569ffb0d99a9670d8ef6216fb6ab  core/herdr-app/openspec-cockpit/entscheidungen.js
- fp:60ea6298f8ccd201d8fb1d86fe6695d816c93877ff2d4a50bf45b00f9c2ce0a1  core/herdr-app/openspec-cockpit/grundlage.js
- fp:22018106ab115d06c6de4cbc09918f9cb9810417830b1af434438aa7f58d2f53  core/herdr-app/openspec-cockpit/karte.js
- fp:0ac13bba7e41dcb5a0c04d43382918e83a7e75231f78b7d369f3084e21087130  core/herdr-app/openspec-cockpit/main.js
- fp:b847d6dd48228769af37bcfa811ac88ca82ed7c9f2e2c4d7ebb08b836d7ada2c  scripts/entscheidung.py
