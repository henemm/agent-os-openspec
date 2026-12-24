bump: patch

### Fixed — Fortsetzen im Hauptordner hält versionierte settings.local.json sauber (#1576)

- Beim Fortsetzen im Hauptordner wird eine von git versionierte `settings.local.json` nicht mehr umgeschrieben, wenn der Sitzungszeiger bereits geschrieben wurde.
- Beim Schreiben bleiben Zeilenende am Dateiende und Dateimodus erhalten.
