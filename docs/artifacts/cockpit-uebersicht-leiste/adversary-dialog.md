# Adversary Dialog — cockpit-uebersicht-leiste
Spec: docs/specs/fast/cockpit-uebersicht-1334.md
Datum: 2026-12-20 16:22

## Checkliste
- [ ] **AC-1:** `beauftragt(terminals)` liefert aus lebenden Terminals mit `openspec.rolle` und `openspec.stand` (Zahl oder Liste) bzw. `openspec.dirigent=<Repo>#<Epic>` die beauftragten Nummern samt Projekt/Repo; Terminals mit `state` ungleich `live` und solche mit leerer Rolle zählen nicht.
- [ ] **AC-2:** `cockpit()` setzt je Epic-Zeile `beauftragt` (Epic selbst oder offenes Teil führend) und `sitzungenAnzahl` (laufende Sitzungen des Epics samt Unter-Epics); beauftragte Epics stehen im Projekt zuerst, Projekte mit beauftragtem Epic vor den übrigen.
- [ ] **AC-3:** Die Kopfzeile der Landkarte zählt „N Epics beauftragt, an N wird gearbeitet“ aus denselben Daten wie die Zeilen (Varianten für 0 und 1 wörtlich).
- [ ] **AC-4:** Das Modell liefert die Leiste „Jetzt gerade“ je Auswahl (alle / Projekt / Epic): Fragen, laufende Sitzungen, Nächstes, Heute fertig und die „Anderswo“-Zählung außerhalb der Auswahl; Summe innerhalb plus außerhalb ist die Gesamtzahl, keine Frage und keine Sitzung geht verloren (auch Sitzungen ohne Epic).
- [ ] **AC-5:** `main.js` zeichnet Landkarte und Leiste mit den wörtlichen Texten oben; die Leiste ist auch bei offener Auswahl und schmalem Fenster da; Zahlenkacheln und Schublade entfallen; Esc und „‹ Zurück · esc“ gehen eine Stufe zurück.
- [ ] **AC-6:** Nachweis ohne Fenster (der iMac-Bildschirm wird nicht entsperrt, keine Maus- oder Tastensteuerung, ein Fensternachweis durch den Leitstand ist nicht zugesagt): Der Zeichenweg von `main.js` läuft mit nachgebildetem `cx` und erfundenen Daten wirklich durch und wird geprüft für die Zustände alle, Projekt, Epic, schmal und leer (Texte, Zahlen, Reihenfolge, Hell und Dunkel von der Sitzung selbst). Was nur im echten Fenster prüfbar bleibt (Aussehen, Abstände, Klicks), steht im Issue als offen. Nach der Auslieferung Plugin und Cockpit auf dem MacBook Pro einrichten, alle neuen Dateien kopiert und per Vergleich geprüft; auf dem MacBook Pro wird kein Fenster geöffnet.

## Dialog

### Runde 1
**Adversary:**
**Implementierer:**

### Runde 2
**Adversary:**
**Implementierer:**

## Herkunft der Vorbedingungen

<!-- vom Prüfer auszufüllen, siehe `precondition_origins.py` -->

## Verdict
