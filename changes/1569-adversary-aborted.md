bump: patch

### Fixed — Zeitüberschreitung und Umgebungsfehler verbrauchen das Adversary-Limit nicht mehr (#1569)

- Ergebnisse `ABORTED:…` und `ENV:…` zählen nicht als BROKEN und nicht als letztes Urteil; `agent_spawn_gate`, `_broken_count` und `_second_broken` überspringen sie.
- `qa_gate.py --run` meldet eine Zeitüberschreitung als `ABORTED` statt `BROKEN`.
- `workflow.py set-verdict` nimmt zusätzlich `ABORTED[:Grund]` und `ENV[:Grund]` an (hebt nie eine Sperre auf).
