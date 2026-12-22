bump: patch

### Fixed — `setup.py --plugin-mode` überschreibt keine Projektdateien mehr (#1435)

- Plugin-Modus trägt in `.claude/settings.json` nur noch `enabledPlugins` ein (bestehende Datei bleibt sonst unberührt); die wirkungslosen `${CLAUDE_PLUGIN_ROOT}`-Hooks, die bei jedem Start einen Fehler meldeten, entfallen.
- Vorhandene `openspec.yaml`, `CLAUDE.md` und `docs/specs/_template.md` werden nicht mehr mit der Vorlage überschrieben. **Migration:** Projekte mit den alten Hooks in `.claude/settings.json` den `hooks`-Block von Hand entfernen (ein neuer Lauf lässt vorhandene Einstellungen stehen). Tests: `tests/test_setup_plugin_mode_schont_projektdateien_1435.py`.
