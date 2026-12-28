bump: patch
### Fixed — secret_egress_guard erlaubt Umleitung nach ~/.claude/openspec-kontext (#1720)
- Schreiben per `>`/`>>` in den Ordner `~/.claude/openspec-kontext/` (gesicherter Stand vor `/clear`) wird nicht mehr blockiert; andere Ziele unter `~/.claude/` bleiben gesperrt.
