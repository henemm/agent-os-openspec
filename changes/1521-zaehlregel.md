bump: patch

### Fixed — Cockpit zählt arbeitende Sitzungen wie `sitzung-starten.sh` (#1521)

- Das Messskript zählt auf jedem Rechner selbst (`hc ls --json`, `hc get`): Sitzungen, die nur noch auf eine Hintergrund-Shell oder einen Teilagenten warten („… still running“), ruhen.
- Die Rechnerleiste zeigt „belegt“ = arbeitende Sitzungen; „voll“ erst, wenn arbeitende die Plätze füllen, mit Hinweis „N ruhen zusätzlich“.
- Ohne gemessene Zählung zählt das Cockpit wie bisher aus dem Fenster, mit derselben „still running“-Regel.
