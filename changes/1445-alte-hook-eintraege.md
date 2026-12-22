bump: patch

### Fixed — `setup.py --plugin-mode` entfernt alte Hook-Einträge (#1445)

- Ein erneuter Lauf von `setup.py --plugin-mode` entfernt aus `.claude/settings.json` die wirkungslosen `${CLAUDE_PLUGIN_ROOT}/core/hooks/…`-Einträge früherer Einrichtungen (vor 4.108.3); leere Gruppen, Ereignisse und ein leerer `hooks`-Schlüssel fallen weg, eigene Hooks des Projekts und alle anderen Schlüssel bleiben (#1444).
- Die Datei wird nur noch geschrieben, wenn sich etwas ändert; ein zweiter Lauf lässt sie unverändert.
