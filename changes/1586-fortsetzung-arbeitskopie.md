bump: patch

### Fixed — Fortsetzung nach dem Leeren startet in der Arbeitskopie (#1586)
- `handoff_clear_prompt` nennt als Schritt 1 den Wechsel per `EnterWorktree` mit dem Pfad der Arbeitskopie, vor `workflow.py resume`; im Hauptordner bleibt der Auftrag unverändert (neues optionales Argument `worktree` in `handoff_same_prompt`).
