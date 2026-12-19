---
entity_id: feat-1264-cockpit-projektgruppen
type: feature
created: 2026-12-19
updated: 2026-12-19
status: draft
workflow: cockpit-projektgruppen
---

# Cockpit: eine Zeile je Projekt, auch bei mehreren Namen (#1264)

## Approval

- [ ] Approved

## Purpose

Das Cockpit der Herdr-App zeigt ein Projekt doppelt, wenn Sitzungen nach Arbeitsordner (`flash-u_ontologie`) und Vorhaben nach GitHub-Repo (`playground-wild-poc`) heißen. Künftig steht je Projekt eine Zeile mit Sitzungen, Vorhaben und Fortschritt, zugeordnet über das tatsächliche GitHub-Ziel der Arbeitskopie.

## Source

- **File:** `core/herdr-app/openspec-cockpit/modell.js`
- **Identifier:** `cockpit()`, `gefiltert()`, Sitzungsaufbau mit `projektname`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| core/herdr-app/openspec-cockpit/projekte.js | module | vorhandene Zuordnung (zweite Stufe) |
| core/herdr-app/openspec-cockpit/issue.js | module | `repoVon` bekommt das echte Repo der Gruppe |
| core/herdr-app/openspec-cockpit/gespraech.js | module | Empfänger im Eingabefeld (#1257) nutzt dieselbe Gruppe |
| core/herdr-app/openspec-cockpit/main.js | module | liest `.git/config` auf dem Rechner der Sitzung, Zwischenspeicher, Aufschlagen |
| scripts/herdr_app_cockpit.py | script | Einrichtung und Veröffentlichung |
| tests/test_herdr_app_ansichten_1261.py | test | Vorbild für Node-Modelltests |

## Scope

### Affected Files
| File | Change Type | Description |
|------|-------------|-------------|
| core/herdr-app/openspec-cockpit/projekte.js | MODIFY | Funktion `repoAusConfig` und `gruppe`, eine gemeinsame Zuordnung |
| core/herdr-app/openspec-cockpit/modell.js | MODIFY | Sitzung trägt `repo`; Gruppenschlüssel und Anzeigename in `cockpit()` |
| core/herdr-app/openspec-cockpit/main.js | MODIFY | Git-Konfiguration je Wurzel lesen und zwischenspeichern; `issueVon`, `aufschlagen`, Ziel-Merker |
| core/herdr-app/openspec-cockpit/issue.js | MODIFY | `repoVon` nimmt `p.repo` vor dem Namensvergleich |
| core/herdr-app/openspec-cockpit/gespraech.js | MODIFY | `empfaenger` ordnet über dieselbe Gruppe zu |
| tests/test_herdr_app_projektgruppen_1264.py | CREATE | Node-Modelltests, TDD zuerst rot |
| docs/bedienung.md | MODIFY | eine Zeile je Projekt |
| CHANGELOG.md | MODIFY | Eintrag unter Unreleased, Versions-Bump im selben PR |

### Estimated Changes
- Files: 8 (davon 5 App-Code)
- LoC: +230/-20

## Implementation Details

1. **Repo je Sitzung.** Jede Sitzung bekommt zusätzlich `repo` (GitHub-Repo-Name, `null` wenn unbekannt). Die Repo-Wurzel ist der Arbeitsordner (`cwd`) bis vor `/.claude/worktrees/`. Dort wird `<Wurzel>/.git/config` auf dem Rechner der Sitzung gelesen (`readTextFile(pfad, {on: rechner})`, wie `rechner.json` in `rechnerLaden`). Aus der URL von `origin` (https oder ssh) wird Besitzer und Repo gelesen; nur Besitzer `henemm` zählt (die Abfrage ist `user:henemm`).
2. **Stufen der Zuordnung, in dieser Reihenfolge:** (a) Repo aus der Git-Konfiguration, (b) vorhandene Zuordnung (`rechner.json` `ordner`/`arbeitsordner`, `projekte.js`), (c) `gleichnamig` (nur `-`/`_`, Groß/Klein). Keine fest eingebaute Ausnahme für einzelne Projekte.
3. **Gruppe.** Gruppenschlüssel in `cockpit()` ist `repo`, sonst `gleichnamig(projekt)`. Anzeigename ist der häufigste Ordnername der Sitzungen; der zuletzt gesehene Ordnername je Repo wird in der App-Ablage (`merke`/`stand`) gemerkt und gilt, wenn gerade keine Sitzung läuft. Nur für ein Repo, das nie eine Sitzung hatte, steht der Repo-Name da. Die Gruppe trägt `repo` mit, damit `issueVon`/`repoVon` das echte Repo für Issue-Abfragen nehmen und nicht den Anzeigenamen.
4. **Eine Funktion.** Filter (`gefiltert`), Klick und Aufschlagen (`aufschlagen`, `this.projekt`), Empfänger im Eingabefeld (`empfaenger`, `gleich(e.projekt, p.repo)`) und Ziel-Merker nutzen dieselbe Gruppenzuordnung, nicht zwei Kopien.
5. **Fehler.** Rechner nicht erreichbar, Datei fehlt, kein `origin`, fremder Besitzer: lautlos auf die nächste Stufe, nie ein Absturz. Das Ergebnis wird je Wurzel (Rechner plus Pfad) zwischengespeichert, auch der Fehlschlag, und beim Wechsel des Rechnerstands nicht in jedem Zeichenzyklus neu gelesen.
6. **Geprüfte Paare:** `Loose_Ends`/`loose-ends`, `gregor-zwanzig`/`gregor_zwanzig`, `Meditationstimer`/`Meditationstimer` sowie `flash-u_ontologie` mit `playground-wild-poc`.

## Test Plan

### Automated Tests (TDD RED)
- [ ] Test 1: GIVEN Sitzung im Ordner `flash-u_ontologie` mit origin `playground-wild-poc` und ein Vorhaben in `playground-wild-poc` WHEN `cockpit()` rechnet THEN gibt es genau einen Projekt-Eintrag mit Sitzung, Vorhaben und Fortschritt.
- [ ] Test 2: GIVEN Git-Konfiguration, Zuordnung aus `rechner.json` und gleicher Name widersprechen sich WHEN die Gruppe bestimmt wird THEN gewinnt Git, danach die Zuordnung, danach `gleichnamig`.
- [ ] Test 3: GIVEN die Paare Loose_Ends/loose-ends, gregor-zwanzig/gregor_zwanzig, Meditationstimer WHEN `cockpit()` rechnet THEN je Paar eine Zeile.
- [ ] Test 4: GIVEN Sitzung ohne bekanntes `repo` WHEN `cockpit()` rechnet THEN gilt `gleichnamig(projekt)` und nichts bricht.
- [ ] Test 5: GIVEN Sitzungen unter `flash-u_ontologie` (zwei) und `foo` (eine), gleiches Repo WHEN der Name gebildet wird THEN steht der häufigste Ordnername da; ohne laufende Sitzung der gemerkte Ordnername, ohne je eine Sitzung der Repo-Name.
- [ ] Test 6: GIVEN eine Gruppe mit `repo` WHEN `gefiltert` und `empfaenger` laufen THEN treffen beide dieselbe Gruppe, und `repoVon` liefert das echte Repo.
- [ ] Test 7: GIVEN Lesefehler, fehlender `origin`, fremder Besitzer WHEN die Git-Konfiguration gelesen wird THEN `null` ohne Ausnahme, und das Ergebnis je Wurzel wird nur einmal gelesen.
- [ ] Test 9: GIVEN ein Repo, dessen Sitzung eben endete, aber der Ordnername gemerkt ist WHEN `cockpit()` rechnet THEN steht weiter der Ordnername da, nicht der Repo-Name.
- [ ] Test 10: GIVEN eine Gruppe mit Anzeigename und `repo` WHEN das Ziel für Aufschlagen und Ziel-Merker gebildet wird (gemeinsame Funktion, kein Anzeigename-Vergleich in `main.js`) THEN zeigt es auf dieselbe Gruppe wie Filter und Empfänger.
- [ ] Test 8: GIVEN der Quelltext der App WHEN er durchsucht wird THEN kommt „playground“ nicht vor.

### Manuell
- Prüfung im echten Cockpit (Simulator bzw. Herdr-App-Abnahme wie bei #1261, Artefakt unter `docs/artifacts/`), Veröffentlichung mit `scripts/herdr_app_cockpit.py einrichten`, danach Prüfung auf dem MacBook Pro durch Claude selbst nach Freigabe.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Im echten Cockpit steht jedes Projekt genau einmal, mit Sitzungen und Fortschritt in derselben Zeile
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given Sitzungen im Ordner flash-u_ontologie und Vorhaben im Repo playground-wild-poc / When das Cockpit zeichnet / Then steht eine Zeile namens flash-u_ontologie mit Sitzungen, Vorhaben und Fortschritt, und der Name playground-… erscheint nirgends.
- **AC-2:** Given Git-Konfiguration, vorhandene Zuordnung und Namensgleichheit liefern verschiedene Ergebnisse / When die Gruppe bestimmt wird / Then gilt die Reihenfolge Git-Ziel, vorhandene Zuordnung, Namensgleichheit.
- **AC-3:** Given die Paare Loose_Ends/loose-ends, gregor-zwanzig/gregor_zwanzig und Meditationstimer / When das Cockpit zeichnet / Then steht je Projekt genau eine Zeile.
- **AC-8:** Given die Sitzungen eines Projekts sind beendet / When das Cockpit zeichnet / Then bleibt der zuletzt gesehene Ordnername als Zeilenname stehen und der Repo-Name erscheint nur bei einem Repo, das nie eine Sitzung hatte.
- **AC-4:** Given eine Gruppe aus Ordner- und Repo-Name / When Issues abgefragt werden / Then wird das echte Repo verwendet und nicht der Anzeigename.
- **AC-5:** Given eine Projektgruppe / When gefiltert, aufgeschlagen oder im Eingabefeld ein Empfänger gewählt wird / Then wird dieselbe Gruppe getroffen, und der Ziel-Merker bleibt bei dieser Gruppe.
- **AC-6:** Given Rechner nicht erreichbar, Datei fehlt, kein origin oder fremder Besitzer / When die Zuordnung gelesen wird / Then fällt sie lautlos auf die nächste Stufe zurück, ohne Absturz, und je Wurzel wird nur einmal gelesen.
- **AC-7:** Given der Quelltext der App / When er nach dem Projektnamen playground durchsucht wird / Then gibt es keinen Treffer, es existiert keine Sonderregel für einzelne Projekte.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Erweiterung der bestehenden Zuordnung im Cockpit ohne neue Architekturgrenze; die Reihenfolge der Stufen ist hier in der Spec festgelegt.

## Changelog

- 2026-12-19: Initial spec created
