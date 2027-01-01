bump: patch

### Fixed — Fertige Sitzung schließt sich auch im Hauptordner (#1726)

- `workflow.py close-self` und `workflow.py melden` sind trotz Worktree-Pflicht im Hauptordner erlaubt; bisher sperrte `session_singleton_guard.py` beide, und fertige Sitzungen blieben offen stehen.
- Die erlaubten Verwaltungsbefehle gehen dort auch mit `~` im Pfad, mit `2>&1 | tail -N` am Ende, mit Sonderzeichen im Text in Anführungszeichen und mit einer anderen installierten Fassung des Plugins.
- Scheitert ein solcher Befehl nur an seiner Form (etwa `(sleep 15; …) &`), nennt die Sperre den funktionierenden Befehl.
