bump: minor

### Added — Plugin-Aufräumer für die Macs (#1664)

- Neuer stündlicher launchd-Dienst `com.henemm.plugin-cleanup` (`core/hooks/plugin_cleanup.py`, Installer `scripts/install_plugin_cleanup_service.sh`): löscht abgelöste Plugin-Fassungen, die seit mindestens 24 h verwaist, von keinem lebenden Prozess gehalten und nicht in `installed_plugins.json` eingetragen sind; die neuesten drei bleiben immer. Ohne lesbare Installationsliste wird keine Fassung gelöscht.
- `~/.claude/plugins/.trash`: Einträge ab 24 h werden gelöscht; Git-Repos mit ungepushten Commits, uncommitteten Änderungen oder nicht prüfbarem Stand bleiben und werden gemeldet. Protokoll in `~/Library/Logs/plugin-cleanup.log`.
