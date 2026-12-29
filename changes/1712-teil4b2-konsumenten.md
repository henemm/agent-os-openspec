bump: minor

### Changed — Rückbau Teil 4b-2: Hooks lesen keinen Workflow-Zustand mehr (#1712)

- Seit Teil 4a entsteht kein neuer Workflow-Zustand mehr; die Hooks, die ihn noch lasen, sind davon befreit.
- `edit_verify`: Spec-Spur (#439) entfernt, prüft nur noch, ob die Änderung auf der Platte gelandet ist.
- `bash_gate`: Prüfungen auf laufenden bzw. übergebenen Workflow entfernt.
- `session_singleton_guard`: Aktivitätsvermerk am Workflow entfernt.
- `session_banner`: Übergabe-Kontext aus dem Workflow und Zurücksetzen der Statusnotiz entfernt.
- `herdr_selbst_schliessen`: Selbst-Schließen hängt nicht mehr an „Workflow fertig“, nur an geschlossenen Issues.
- `herdr_kontext`, `herdr_needs_you`: „Wartet auf dich“ und Fortsetzungsauftrag ohne Workflow-Angaben; Ticketnummer nur noch aus der Antwort.
- `herdr_bridge.report_active`: räumt beim Sitzungsstart nur die Labels, das Ticket bleibt.
