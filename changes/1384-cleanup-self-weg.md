bump: patch

### Removed — Altes Selbst-Schließen `handoff-cleanup-self` entfernt (#1384)

- `herdr_bridge.py handoff-cleanup-self`, `start_self_cleanup` und die Ausgabe `CLEANUP=` von `workflow.py handoff --start` sind weg.
- Fernstart per altem herdr (`--machine`) entfällt; `handoff` startet nur noch lokal oder auf dem MacBook per ssh.
