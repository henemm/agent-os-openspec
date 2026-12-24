bump: patch

### Fixed — Home-Assistant-Modul: Agent-Dateien mit gültigem Frontmatter (#842)

- Die vier Agenten in `modules/home-assistant/agents/` tragen jetzt `name`, `description`, `model` und `tools`, sodass Claude Code sie lädt.
- `implementation-validator` setzt `omitClaudeMd: true` und hat einen Abschnitt „Projektregeln“ wie der Core-Agent.
- Test: `tests/test_ha_modul_agenten_frontmatter_842.py` (inkl. Kopie durch `setup.py`).
