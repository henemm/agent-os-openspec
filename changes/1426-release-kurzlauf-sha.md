bump: patch

### Fixed — Veröffentlichung staut sich nicht mehr bei dichter Merge-Folge (#1426)

- `release_notes.py scope` löst `--parent`/`HEAD~1` zur Commit-SHA auf, bevor es den Tested-Nachweis fragt. Bisher fand der Nachweis für den Text `HEAD~1` nie einen PR, der Hilfszweig `release/v*` fuhr deshalb immer die volle Suite (~14 min) statt des Kurzlaufs, und jeder Merge in dieser Zeit brach die Veröffentlichung ab.
