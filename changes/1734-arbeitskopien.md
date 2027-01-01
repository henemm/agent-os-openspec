bump: minor

### Added — Arbeitskopien fertiger Sitzungen werden entfernt (#1734)

- Nach `close-self` und dem automatischen Schließen entfernt das Plugin die Arbeitskopie der Sitzung samt lokalem Zweig, höchstens stündlich auch verwaiste Kopien desselben Projekts.
- Eine Kopie bleibt, wenn ihr Stand nicht ausgeliefert ist, etwas Ungesichertes darin liegt, sie gesperrt ist oder benutzt wird, oder wenn der Server nicht erreichbar ist.
- Neu: `workflow.py aufraeumen [--dry-run]`; abschaltbar mit `worktree: aufraeumen: false`.
- `workflow.py aufraeumen` und `hc send <Terminal> '<Text>'` sind im Hauptordner erlaubt, damit eine Sitzung nach dem Entfernen ihrer Kopie noch melden kann.
