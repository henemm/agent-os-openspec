# Abnahmekriterien Rueckbau #1711 (core/hooks/alias_sync.py)

## Acceptance Criteria

- **AC-1:** REMOVED_SKILLS enthaelt die 12 entfernten Phasenbefehle (01-feature, 10-context, 20-analyse, 30-write-spec, 40-tdd-red, 50-implement, 60-validate, 81-add-artifact, 82-test, 83-user-story, 90-retro, 99-reset) und behaelt die frueheren Eintraege.
- **AC-2:** find_removed_aliases meldet nur markierte Alias-Dateien; unmarkierte Dateien gleichen Namens und fehlende Ordner bleiben unberuehrt.
- **AC-3:** Nach dem Rueckbau ist der Komplettlauf der Tests gruen.
