bump: patch

### Fixed — Test hinterlässt keinen override_token-Zustand mehr (#840)
- `tests/test_selfexplaining_gates.py` importiert `override_token` vor den Patches; vorher blieb ein gepatchtes `find_project_root` im Modul-Cache und ließ `test_state_files_source_422`/`test_state_followups_425` im seriellen Lauf scheitern.
