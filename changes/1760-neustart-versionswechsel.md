bump: patch
### Fixed — Neustart mit Versionswechsel zählt als Erfolg (#1760)
- `workflow.py neustarten` meldet keinen Fehler mehr, wenn Claude Code nach `/restart` statt „Session resumed“ einen Versionswechsel anzeigt („Successfully updated from …“ bzw. „… downgraded from …“).
- Anleitung und Leitstand nennen die Einschränkung: Ein neues Modell bekommen nur Sitzungen, die mit einem Kurznamen gestartet wurden.
