bump: patch

### Fixed — Test `test_ac1_only_added_lines_count_not_deleted` ist unabhängig vom Ordnerpfad (#1051)

- Ursache: Der Test prüfte `"100" not in blocked`; die Sperrmeldung enthält seit dem config.yaml-Hinweis den Ordnerpfad, in dem „100“ vorkommen kann (z. B. `/tmp/claude-1000/…`).
- Der Test prüft jetzt gezielt `"Produktiv 100/" not in blocked` neben der bestehenden Prüfung `"Produktiv 10/5"`; gelöschte Zeilen mitzuzählen bleibt rot.
