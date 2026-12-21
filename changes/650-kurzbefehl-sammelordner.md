bump: patch

### Fixed — Kurzbefehl findet den Befehlstext auch im Sammelordner (#650)

- Startet eine Sitzung ohne geladenes Plugin in einem Sammelordner mehrerer Repos, durchsucht der Kurzbefehl nach der bisherigen Suche auch die direkten Unterordner (ohne versteckte Ordner und Symlinks): genau ein Framework-Checkout gewinnt, sonst der gültige Pin-Cache der Konsumenten-Repos, wenn alle auf denselben Stand zeigen.
- Bei mehreren Fundstellen stoppt er mit `BEFEHLSTEXT FEHLT` und nennt die Kandidaten.
- Der Hinweis „Cache noch nicht bereit“ erscheint nur noch, wenn `.claude/cloud_bootstrap.py` tatsächlich vorliegt, und nennt deren Pfad.
- Die Kurzbefehle in `.claude/commands/` sind neu erzeugt.
