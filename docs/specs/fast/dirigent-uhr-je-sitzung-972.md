# Mini-Spec: Dirigent führt die Hänger-Uhr je Sitzung (#972)

Befund F005 aus der Prüfung von #902, gehört zu #894. `dirigent._seit` speichert je Issue, vergleicht aber auch den
Wartevermerk. Haben zwei Sitzungen zum selben Issue verschiedene Vermerke (z. B. eine nicht geschlossene
Vorgängerin), startet eine in jedem Lauf ihre Uhr neu und wird nie als Hänger gemeldet oder angestoßen.

## Scope
- `core/hooks/dirigent.py` (`_seit`), neue Testdatei, CHANGELOG, Version.
- Umfang: rund 10 Zeilen Code.
- Nicht im Scope: `plan`, `anstoss_key`, Platzrechnung, Meldungstexte.

## Verhalten
1. Der Eintrag in `.claude/auftrag/dirigent-seit.state` steht unter `anstoss_key(s)` (`rechner|pane`); ohne Pane weiter unter `str(issue)`.
2. Der Eintrag führt das Issue als zusätzliches letztes Feld. Gehört der gelesene Eintrag zu einem anderen Issue (Pane wiederverwendet), beginnen beide Uhren neu.
3. Fehlt der neue Schlüssel, wird der Alt-Schlüssel `str(issue)` gelesen; Alt-Einträge ohne Issue-Feld oder ohne Vermerk setzen die Uhr nicht zurück.

## Test Plan
- Unit-Tests mit Attrappen über `_ist`: zwei Sitzungen, gleiches Issue, verschiedene Vermerke, beide Reihenfolgen; Pane mit neuem Issue; Alt-Datei; Sitzung ohne Pane.
- Tests zu #881–#970 bleiben grün, darunter `test_f001_alteintrag_ohne_vermerk_setzt_uhr_nicht_zurueck`.

## Acceptance Criteria
- **AC-1:** Given zwei Sitzungen zum selben Issue mit verschiedenen Wartevermerken / When zwei Läufe folgen, gleich in welcher Reihenfolge / Then behalten beide ihr `seit` aus dem ersten Lauf.
- **AC-2:** Given zwei stehende Sitzungen zum selben Issue mit verschiedenen Wartevermerken / When zwei Läufe folgen / Then behalten beide ihr `steht_seit` aus dem ersten Lauf.
- **AC-3:** Given in einem Pane läuft jetzt ein anderes Issue bei gleichem Zustand und gleicher Phase / When der Lauf folgt / Then beginnen `seit` und `steht_seit` neu.
- **AC-4:** Given eine State-Datei nur mit Alt-Schlüssel `str(issue)` / When der erste Lauf der neuen Version folgt / Then werden `seit` und `steht_seit` aus dem Alt-Eintrag übernommen.
- **AC-5:** Given eine Sitzung ohne Pane / When zwei Läufe folgen / Then steht ihr Eintrag unter `str(issue)` und ihre Uhr läuft weiter.

## Manuelle Test-Schritte
1. Test mit Attrappen: zwei Sitzungen zu einem Issue, zwei Läufe, beide Uhren laufen weiter.

## Definition of Done
- Tests grün, Version und CHANGELOG aktualisiert, ausgeliefert und Version veröffentlicht, Issue geschlossen.
