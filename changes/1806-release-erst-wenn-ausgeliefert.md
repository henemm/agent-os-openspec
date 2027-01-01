bump: patch

### Fixed — Auslieferung meldet Erfolg erst, wenn sie wirklich draußen ist (#1806)

- `ship.py --merge` meldet `RELEASE=yes` erst, wenn Versionsstand, Release und `plugin-dist` auf der neuen Version stehen, und verteilt die Plugin-Stände erst danach. Projekte ohne `plugin-dist` verhalten sich wie bisher.
- `release.yml` wiederholt das Anlegen des Releases bei einem GitHub-Fehler (bis zu vier Versuche). Jeder Lauf trägt ein fehlendes Release oder einen veralteten `plugin-dist` von selbst nach; ein erneuter Lauf ist gefahrlos.
