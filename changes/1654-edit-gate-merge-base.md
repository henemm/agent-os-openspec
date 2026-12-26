bump: patch

### Fixed — LoC-Gate zählt im Merge-Zustand nicht mehr hereingeholte Änderungen (#1654)
- `edit_gate._check_loc_delta` misst während eines laufenden `git merge` gegen `MERGE_HEAD` statt gegen `HEAD`; von main hereingeholte Zeilen zählen nicht mehr als eigenes Delta, Konfliktauflösung wird nicht mehr zu Unrecht blockiert. Rebase und Normalfall unverändert (bei `HEAD`).
