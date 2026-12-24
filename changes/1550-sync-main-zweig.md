bump: patch

### Fixed — sync-main holt einen Hauptordner von einem ausgelieferten Zweig zurück (#1550)
- `sync-main` (aus einem Worktree getippt) wechselt einen Hauptordner, der auf einem bereits in den Standardzweig übernommenen Zweig steht, selbst auf den Standardzweig zurück. Reste (inhaltsgleiche versionierte und unversionierte Dateien, geänderte `__pycache__/*.pyc`) werden vorher nach `<git-dir>/agentos-reste/<Zeit>/` gesichert, nie gelöscht.
- Bei abweichenden Dateien, eigenen Commits oder unklarem Zustand bleibt alles unverändert, die Meldung nennt Grund und Pfade. Das automatische Nachziehen nach Push ändert sich nicht.
