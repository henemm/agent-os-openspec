bump: patch

### Fixed — Testläufe hinterlassen keine stundenlang laufenden Aufraeumer-Prozesse (#1052)

- Ursache: Übergabe-Tests starten `herdr_bridge.py handoff-cleanup[-self]` abgekoppelt (`start_new_session`); mit simuliertem herdr ruht die Vorgängerin nie, der Prozess beobachtet bis zu 12 h. Beendet wurde er nur im Teardown am Lauf-Ende (#1000); wird der Lauf per SIGTERM/SIGHUP (Zeitlimit, geschlossenes Fenster) oder SIGKILL abgebrochen, fehlt der Teardown und der Prozess bleibt als Waise (PPID 1) stehen.
- `tests/conftest.py`: Signalbehandlung beendet die eigenen Aufraeumer auch bei SIGTERM/SIGHUP; beim Start eines Laufs werden Aufraeumer aus abgebrochenen früheren Läufen beendet (Skript im Temp-Ordner der Läufe, älter als 2 h; jüngere gehören womöglich einem laufenden Lauf einer anderen Sitzung).
- Neuer Test `tests/test_aufraeumer_haengen_1052.py`.
