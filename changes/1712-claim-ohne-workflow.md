bump: minor

### Added — Am Issue eintragen ohne Workflow (#1712)

- `workflow.py claim <N> [--uebernehmen]` trägt die Sitzung am Issue ein, ohne dass ein Workflow angelegt wird; bei fremdem gültigem Eintrag Abbruch mit Exit 1 und Hinweis auf `claim <N> --uebernehmen`, ohne Netz Warnung und Exit 0.
- `workflow.py claim status [<N>]` und `claim freigeben [<N>]` zeigen bzw. geben den eigenen Eintrag frei; ohne Nummer gilt die Issue-Nummer aus dem Sitzungsregister.
- Der eigene Stand liegt in `.claude/claims/<N>.json` (neu in `.gitignore` und den Laufzeit-Einträgen von `setup.py`). Die alten Formen `claim status <name>` und `claim nachholen` bleiben bis zum Rückbau von `workflow.py`.
- `scripts/ship.py --merge` ohne Workflow nimmt neben `Closes #<N>` auch `Refs #<N>` im PR-Text an (Teil-Auslieferung, das Issue bleibt offen).
