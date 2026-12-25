bump: minor
### Added — `workflow.py melden`: Meldung an Sitzungen auf anderen Rechnern (#1593)
- Neuer Befehl `workflow.py melden <rechner>/<terminal> "<Text>"` wählt den Weg selbst: lokal, `hc send` für Rechner, die `hc` kennt, sonst SSH mit selbst geschriebenem Umschlag (iMac → MacBook Pro).
- `leitstand.md`, `bedienung.md` und `80-workflow.md` nennen den Befehl für Meldungen an einen Leitstand auf anderem Rechner.
