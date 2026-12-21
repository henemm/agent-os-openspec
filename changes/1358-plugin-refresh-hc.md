bump: patch
### Fixed — Plugin-Aktualisierung aller Sitzungen läuft über die neue Herdr-App (#1358)
- `plugin_refresh.py` nutzt `hc` statt des abgeschalteten alten `herdr`: Sitzungen und Rechner kommen aus `hc ls`/`hc machine ls`, `/reload-plugins --force` geht per `hc keys` nur an ruhende Sitzungen mit leerer Eingabezeile, nie ins eigene Terminal.
- Rechner ohne installiertes Plugin werden übersprungen.
