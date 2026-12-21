bump: patch

### Fixed — `ship-status` ohne Angabe beschreibt nur eigene Abläufe (#1133)

- Ohne aktiven Workflow und ohne Issue-Nummer oder Name nimmt `workflow.py ship-status` nicht mehr blind den jüngsten offenen Archiv-Ablauf, sondern nur einen eigenen: einen, der zum aktuellen Git-Zweig passt (Name oder vermerkte Issue-Nummer, auch wenn ihn eine andere Sitzung begonnen hat), sonst einen mit dem Besitzer-Vermerk der laufenden Sitzung (gleiche Sitzungskennung oder gleicher Claude-Prozess samt Boot-Kennung). Der Zweig geht dem Vermerk vor; auf `main`/`master`, losgelöst oder ohne Git zählt nur der Vermerk. Fremde Abläufe bleiben unberührt; dann Exit 1 mit dem Hinweis, Nummer oder Name anzugeben.
- Der Vermerk (`ship_owner`) entsteht beim Offen-Markieren der Auslieferung und bei jedem `ship-status`.
- `ship-status`, `deploy-status`, `waiting` und `endstate` mit Issue-Nummer finden einen Ablauf auch über die im Zustand vermerkte Nummer (`issue_number`, `issue`, `issue_claim.issue`); widerspricht sie der Nummer im Namen, gilt die vermerkte. Alte Zustände ohne vermerkte Nummer werden weiter über den Namen gefunden.
