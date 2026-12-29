bump: minor
### Removed — Phasenbefehle und Phasen-Agenten, /00-intake schlank (#1711)
- Befehle 01, 10–60, 81–83, 90, 99 samt Skills und Dokuseiten entfernt; bleiben: `/00-intake`, `/70-deploy`, `/80-workflow`.
- Agenten po-briefer, spec-writer, spec-validator, feature-planner, bug-intake, bug-investigator, user-story-planner, analysis-challenger, fresh-eyes-inspector, docs-updater, external-validator, test-runner entfernt; bleiben developer-agent, implementation-validator, leitstand.
- `/00-intake` ohne Track und Freigabewörter: Ticket lesen, eintragen, Arbeitskopie, bauen, testen, benutzen, ausliefern.
- Migration: `setup.py --refresh-aliases` löscht die markierten Kurzbefehle der entfernten Befehle (`REMOVED_SKILLS`).
