bump: patch

### Changed — Start-Hinweis: nur das eigene Projekt (#1104)

- Der Start-Hinweis der neuen Herdr-App enthält die Anweisung, Sitzungen anderer Projekte weder aufzulisten noch zu lesen oder anzuschreiben, außer der PO nennt sie, samt einem auf den Repo-Ordner gefilterten `hc ls --json | jq …`.
- Der Repo-Ordner kommt aus `CLAUDE_PROJECT_DIR`, sonst aus dem Arbeitsordner; der Teil ab `/.claude/worktrees/` entfällt. Eine Anweisung, keine Sperre.
- Die Zeichengrenze des Start-Hinweises steigt von 600 auf 800.
