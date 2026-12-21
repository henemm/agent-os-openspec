bump: patch
### Fixed — qa_gate zählt Wartezeit auf Rechnersperren nicht mehr als BROKEN (#879)
- Neu, optional: `qa_gate.start_signal: true`. Der Testbefehl legt `$QA_GATE_START_FILE` an, sobald seine Tests beginnen; davor zählt nur `qa_gate.wait_timeout` (Standard 21600 s), nicht `run_timeout`.
- Endet der Lauf vor dem Start (Exit != 0) oder läuft die Wartegrenze ab, meldet `qa_gate.py --run` „NICHT GELAUFEN“ (Exit 3) ohne BROKEN-Verdict und ohne Stempel. Echte Fehler und Hänger nach dem Start bleiben BROKEN.
- Ohne Opt-in unverändert.
