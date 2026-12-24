bump: patch

### Fixed — Plugin-Refresh räumt verwaiste Einträge im selben Lauf wie ein Update auf (#751)

- `plugin_refresh.py update` liest `installed_plugins.json` nach den `claude plugin update`-Aufrufen frisch und räumt auf dieser Grundlage auf. Bisher entfiel das Aufräumen, sobald ein Update die Datei neu geschrieben hatte, und geschah erst in einem späteren Lauf ohne Versionswechsel.
- Der Schutz vor fremden Änderungen gilt weiter für das Fenster zwischen frischem Lesen und Schreiben; eine ungültige Datei nach dem Update bleibt unangetastet.
