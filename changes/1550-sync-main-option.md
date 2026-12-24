bump: patch

### Added — `sync-main --abweichende-sichern` (#1550)
- Neue ausdrückliche Option: sichert beim Zurückholen eines Hauptordners von einem schon übernommenen Zweig zusätzlich abweichende versionierte Dateien nach `<git-dir>/agentos-reste/<Zeit>/` (nie löschen); die Meldung nennt jede Datei einzeln. Wirkt nur, wenn der Zweig in den Standardzweig übernommen ist. Ohne Option unverändert.
