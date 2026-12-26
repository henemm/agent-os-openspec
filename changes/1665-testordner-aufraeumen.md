bump: patch

### Fixed — Testordner abgebrochener Läufe zeitnah löschen (#1665)

- Beim Start eines Testlaufs (nur Hauptprozess, nie in xdist-Workern) werden Ordner `pytest-<N>` hart beendeter Läufe gelöscht, deren Sperre eine tote oder wiederverwendete PID trägt; bisher blieben sie drei Tage liegen. Ordner ohne oder mit ungültiger Sperre, laufende Läufe, Symlinks und der eigene Basisordner bleiben unberührt.
- `test_previously_leaky_suites_do_not_touch_the_real_log` löscht seinen Repo-Klon (rund 190 MB) selbst nach dem Lauf.
