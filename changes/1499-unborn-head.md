bump: patch

### Fixed — Arbeiten in neuen Repos ohne ersten Commit möglich (#1499)

- In einem Repo mit `git init`, aber ohne Commit, sperrte die Worktree-Pflicht alle schreibenden Werkzeuge, obwohl dort keine Arbeitskopie (Worktree) angelegt werden kann. Der erste Commit konnte so nie entstehen. `session_singleton_guard.py` gibt solche Repos jetzt frei; mit dem ersten Commit gilt die Pflicht wie gewohnt.
