# Hintergrund zu /00-intake

Seit Epic #1709 ist `/00-intake` ein kurzer Einstieg ohne Phasen: Ticket lesen, eintragen (claim), Arbeitskopie, bauen, testen, benutzen, ausliefern (`scripts/ship.py`). Die früheren Befehle 01, 10–60, 81–83, 90 und 99 sowie die Agenten po-briefer, spec-writer, spec-validator, feature-planner, bug-intake, bug-investigator, user-story-planner, analysis-challenger, fresh-eyes-inspector, docs-updater, external-validator und test-runner sind entfernt. Bleibende Agenten: developer-agent, implementation-validator (Gegenprüfung bei echtem Risiko), leitstand.

**Migration:** Projekte mit älterem Stand räumen die markierten Kurzbefehle der entfernten Befehle mit `python3 <plugin>/setup.py <projekt> --refresh-aliases` weg (`alias_sync.REMOVED_SKILLS`); unmarkierte projekteigene Dateien bleiben unberührt. Zurück zum alten Stand geht mit einer Zeile: Plugin auf eine Version vor dieser Änderung festlegen.
