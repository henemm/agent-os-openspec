bump: patch

### Fixed — settings.local.json behält Modus und ACL (#1575)

- `hook_utils.atomic_write_text/json` kennt `keep_perms`; die Schreiber von `.claude/settings.local.json` (`workflow.py`, `herdr_bridge.py`) übernehmen damit Modus und POSIX-ACL der bestehenden Datei. Zustandsdateien des Plugins bleiben 0600.
