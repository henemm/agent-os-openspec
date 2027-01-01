bump: patch

### Fixed — jq-Feld `.key` gilt nicht mehr als Schlüsseldatei (#1687)
- Ein Befehl mit dem jq-Feld `.key` (auch `gh … --jq`) zusammen mit `bash -c`, `ssh` oder einem Skripttext wurde seit 4.150.8 zu Unrecht gesperrt. Felder im jq-Programm und Attribute wie `e.key` in Python und JavaScript zählen nicht mehr als Datei.
- Schlüsseldateien wie `server.key` oder `.key` bleiben gesperrt, auch als Argument von jq, in `bash -c`, Heredocs und Programmtext.
