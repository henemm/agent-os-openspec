bump: patch

### Fixed — sync-main holt den Hauptordner auch von einem Zweig zurück, dessen Inhalt über andere Commits ankam (#1815)

- `sync-main --abweichende-sichern` verlässt einen Zweig mit anderem Verlauf, wenn sein Stand vollständig auf dem Server liegt; geänderte Dateien werden vorher gesichert, der Zweig bleibt erhalten.
- Ohne die Option bleibt alles unverändert, die Meldung nennt den Weg.
- Beim Zurückholen werden ignorierte Dateien nie überschrieben; scheitert das Nachziehen nach dem Wechsel, steht der Ordner wieder auf dem alten Zweig, samt geänderter und gelöschter Dateien.
