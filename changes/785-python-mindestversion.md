bump: patch

### Fixed — Mindestversion Python 3.10 mit klarer Meldung (#785)
- Neues Modul `core/hooks/py_version_guard.py`: unter Python < 3.10 (etwa macOS-System-Python 3.9 ohne Homebrew im PATH) brechen `hook_utils`, `config_loader`, `herdr_resume`, `plugin_refresh`, `process_watchdog` und `dirigent_sitzung` mit einer Zeile auf stderr (Mindestversion, gefundene Version, Hinweis PATH/Homebrew) und Exit 1 ab, statt mit einem TypeError beim Import.
- Docstring von `_leader_exited_kqueue` (qa_gate) korrigiert: EV_ERROR/ESRCH heißt Zombie oder bereits abgeholte PID; fremde lebende Prozesse meldet kqueue bis zur Frist nicht.
- README und CLAUDE.md nennen die Mindestversion Python 3.10.
