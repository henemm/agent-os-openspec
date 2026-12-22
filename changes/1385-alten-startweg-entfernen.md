bump: patch
### Removed — Alter Startweg (Arbeitsbereich, Tab, Split) des abgeschalteten herdr (#1385)
- `herdr_bridge._start_session` startet Sitzungen nur noch über die neue Herdr-App; ohne App-Ziel klarer Fehlschlag („keine Herdr-App“).
- Entfernt: `_ss_verified`, `_env_args`, `_ss_workspace`, `_ss_run_workspace`, `_ss_tab`, `_ss_split`. `_ss_field`, `_ss_done` und der Fernstart des Dirigenten bleiben bis #1155.
- Tests des alten Wegs entfernt oder auf die App-Attrappe umgestellt.
