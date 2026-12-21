bump: patch

### Fixed — Abbruch entfernt die Übergabe-Datei (#752)

- `workflow.py abandon` und `workflow.py closed-elsewhere` entfernen jetzt wie `complete` die Übergabe-Datei `.claude/workflows/_handoff/<workflow>.md` des eigenen Workflows; sie bleibt nicht mehr als Waise liegen. Übergabe-Dateien anderer Workflows bleiben liegen, ein Fehler beim Entfernen hält den Abbruch nicht an.
- Doku zu `autonomy.handoff_each_phase`: jeder YAML-Wahrheitswert falsch (`false`, `no`, `off`) schaltet ab, nicht nur das Literal `false`.
