bump: patch
### Changed — Alte herdr-Zweige in Brücke, Workflow und Vorschlag entfernt (#1386)
- `herdr_bridge.py`: Aufrufe des abgeschalteten alten herdr (`run_herdr`, Sitzungs-Epic, Workspace/Tab-Schliessen) entfernt; Anzeige, Eigenkennung und Schliessen laufen nur noch über die neue App (`hc`).
- `workflow.py`, `next_suggestion.py`, `hook_utils.py`: kein Sitzungs-Epic und kein Workspace-Cache mehr; der Auftrags-Schlüssel hängt nur noch an `CLAUDE_CODE_SESSION_ID`.
- Dirigent-Code bleibt bis #1155 unverändert.
