bump: patch

### Fixed — Auslastungsprüfung zählt arbeitende Sitzungen nicht mehr als frei (#1623)
- Der Prompt-Hook setzt bei jedem neuen Zug `openspec.turn=claude`; ein altes `wartet` aus dem vorigen Zug lässt eine wieder arbeitende Sitzung nicht mehr als frei zählen.
