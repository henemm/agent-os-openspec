# Adversary Dialog — cockpit-projektgruppen
Spec: docs/specs/feat-1264-cockpit-projektgruppen.md
Datum: 2026-12-19 11:19

## Checkliste
- [ ] **AC-1:** Given Sitzungen im Ordner flash-u_ontologie und Vorhaben im Repo playground-wild-poc / When das Cockpit zeichnet / Then steht eine Zeile namens flash-u_ontologie mit Sitzungen, Vorhaben und Fortschritt, und der Name playground-… erscheint nirgends.
- [ ] **AC-2:** Given Git-Konfiguration, vorhandene Zuordnung und Namensgleichheit liefern verschiedene Ergebnisse / When die Gruppe bestimmt wird / Then gilt die Reihenfolge Git-Ziel, vorhandene Zuordnung, Namensgleichheit.
- [ ] **AC-3:** Given die Paare Loose_Ends/loose-ends, gregor-zwanzig/gregor_zwanzig und Meditationstimer / When das Cockpit zeichnet / Then steht je Projekt genau eine Zeile.
- [ ] **AC-8:** Given die Sitzungen eines Projekts sind beendet / When das Cockpit zeichnet / Then bleibt der zuletzt gesehene Ordnername als Zeilenname stehen und der Repo-Name erscheint nur bei einem Repo, das nie eine Sitzung hatte.
- [ ] **AC-4:** Given eine Gruppe aus Ordner- und Repo-Name / When Issues abgefragt werden / Then wird das echte Repo verwendet und nicht der Anzeigename.
- [ ] **AC-5:** Given eine Projektgruppe / When gefiltert, aufgeschlagen oder im Eingabefeld ein Empfänger gewählt wird / Then wird dieselbe Gruppe getroffen, und der Ziel-Merker bleibt bei dieser Gruppe.
- [ ] **AC-6:** Given Rechner nicht erreichbar, Datei fehlt, kein origin oder fremder Besitzer / When die Zuordnung gelesen wird / Then fällt sie lautlos auf die nächste Stufe zurück, ohne Absturz, und je Wurzel wird nur einmal gelesen.
- [ ] **AC-7:** Given der Quelltext der App / When er nach dem Projektnamen playground durchsucht wird / Then gibt es keinen Treffer, es existiert keine Sonderregel für einzelne Projekte.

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
