bump: patch

### Changed — Rückbau Teil 4d: `ship-status`, `ship-sweep` und der Workflow-Abgleich in `ship.py` entfernt (#1712)

- `workflow.py`: Befehle `ship-status` und `ship-sweep` samt aller Hilfsfunktionen entfernt; der Sitzungsstart startet `ship-sweep` nicht mehr.
- `scripts/ship.py`: schreibt keinen Auslieferungsstand mehr und liest keinen Workflow-Stand. Basis ist `--base`, sonst der Default-Branch. Der Merge prüft den Schließ-Vermerk nur noch im PR-Text (`Closes #<N>` oder `Refs #<N>`).
- `hook_utils`: `auftrag_mark_done` entfernt. Zugehörige Tests entfernt.
