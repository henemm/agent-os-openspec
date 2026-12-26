bump: patch

### Fixed — bash_gate sperrt .claude fremder Heimverzeichnisse und ssh-Fern-Befehle nicht mehr (#1660)

- Die Zustandsprüfung (Abschnitt 3b) blockt keine Schreibbefehle mehr, die `.claude` unter dem Heimverzeichnis eines anderen Benutzers nennen (`/home/<u>/.claude`, `/Users/<u>/.claude`); das eigene Heimverzeichnis und der Projektordner bleiben geschützt.
- Der Fern-Teil eines `ssh`-Aufrufs (alles nach dem Hostnamen) gilt nicht mehr als Projekt-Zustand. Lokale Befehle hinter dem ssh-Aufruf werden weiter geprüft.
- Freigabe-Marker bleiben per Bash gesperrt, egal unter welchem Pfad (Abschnitt 3a unverändert).
