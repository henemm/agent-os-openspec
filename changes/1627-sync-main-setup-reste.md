bump: patch
### Fixed — sync-main sichert versionierte Setup-Reste unter .claude/ als Patch (#1627)
- `sync-main` sichert ungespeicherte Änderungen (auch gelöschte Dateien) an versionierten Dateien, die nur unter `.claude/` liegen, als `setup-reste.patch` in `<git-dir>/agentos-reste/<Zeit>/` (nie gelöscht), setzt nur diese Dateien zurück und zieht dann nach. Scheitert der Merge, wird der Patch zurückgespielt.
- Änderungen an versionierten Dateien außerhalb von `.claude/` brechen weiter ab; das automatische Nachziehen ändert sich nicht.
