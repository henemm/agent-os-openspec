bump: patch

### Fixed — Lokale Zustandsdateien nicht mehr versioniert (#1515)

- `.claude/active_workflow`, `gate-events.jsonl`, `herdr_plan_pane.log`, `scheduled_tasks.lock` und `settings.local.json` waren versehentlich im Repo. Neue Worktrees erbten so einen fremden Workflow, und der Hauptordner ließ sich nicht nachziehen.
