bump: patch

### Fixed — sync-main zieht auch bei geänderten Dateien ohne Überschneidung nach (#1815)

- Geänderte versionierte Dateien im Hauptordner halten `sync-main` nur noch auf, wenn der eingehende Stand dieselben Dateien ändert; sonst zieht es nach und lässt sie unverändert liegen.
- Das automatische Nachziehen (Sitzungsstart, nach Übernahme) verlangt weiter einen sauberen Ordner.
