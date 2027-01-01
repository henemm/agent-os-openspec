bump: patch

### Fixed — Sitzung hängt nicht mehr, wenn ihre Arbeitskopie schon gelöscht ist (#1749)

- `EnterWorktree` mit dem Pfad einer gelöschten Arbeitskopie löst in Claude Code die Rückfrage „permission-root relocation … outside .claude/worktrees/“ aus und scheitert danach ohnehin. Das traf Sitzungen, die ihr Ticket fertig hatten, den Ordner entfernten und sich dann leerten: Der gesicherte Stand nannte den Ordner noch. `session_singleton_guard.py` beendet den Aufruf jetzt sofort mit dem Hinweis, am Issue zu prüfen, ob noch etwas offen ist, und sonst `name` statt `path` zu nehmen. Vorhandene Arbeitskopien bleiben ohne Rückfrage betretbar.
