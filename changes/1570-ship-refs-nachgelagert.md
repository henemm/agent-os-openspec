bump: patch

### Fixed — ship.py schließt kein Issue mit offenem nachgelagertem AC (#1570)
- `scripts/ship.py --merge` schreibt `Refs #<N>` statt `Closes #<N>` in den PR-Text, solange ein `(nachgelagert)`-AC der Spec ohne Beleg ist; ein vorhandenes `Closes #<N>` wird zu `Refs`. Der Merge läuft, das Issue bleibt offen.
- `workflow.py nachweis AC-<n>` gibt `ISSUE_SCHLIESSEN=#<N>` aus, sobald das letzte nachgelagerte AC belegt ist.
