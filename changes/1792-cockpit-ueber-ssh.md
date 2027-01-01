bump: patch

### Fixed — Cockpit wird auch über SSH neu eingerichtet (#1792)
- Startet die Plugin-Aktualisierung über SSH, finden die Einrichter von Cockpit und Leitstand-Vorlage jetzt `herdr-app`; bisher fehlte `~/.local/bin` im `PATH`, und das Cockpit blieb auf altem Stand.
- Scheitert das Einrichten, steht der Grund im Protokoll.
