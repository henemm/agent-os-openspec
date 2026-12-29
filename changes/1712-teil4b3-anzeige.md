bump: minor

### Changed — Rückbau Teil 4b-3: Workflow-Anzeige und Endzustand entfernt (#1712)

- `herdr_bridge`: Meldung des Workflow-Stands an die Herdr-App (`build_report`, `report_workflow`, Schrittnamen, Spur-, Warte- und Briefing-Angaben) entfernt; `clear` und `report_active` räumen nur noch die Labels.
- `workflow.py`: Endzustand (`end_state` samt Teilfunktionen), Wartevermerk, Aktivitätszeit, Titel-Cache, Deploy-Modus-Abfragen und Übergabe-Halt entfernt (53 Namen, rund 680 Zeilen), da kein Workflow-Zustand mehr entsteht.
- Tests für das entfernte Verhalten gelöscht.
