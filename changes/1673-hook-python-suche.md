bump: patch
### Fixed — Hooks suchen selbst ein passendes Python, ohne Fenster gestartete Sitzungen bekommen vollen PATH (#1673)
- `py_version_guard.py`: unter Python < 3.10 (kurzer PATH, System-Python 3.9) sucht der Guard Homebrew/`/usr/local` und startet den Hook damit neu; findet er keins, sperrt er schreibende Werkzeuge (Edit, Write, Bash; Exit 2) mit klarer Meldung, Lesen bleibt frei.
- Startweg ohne Fenster (`hc run`) setzt `env PATH=/opt/homebrew/bin:/usr/local/bin:…` (Leitstand-Start, Rückfall der Übergabe, Hinweis im SessionStart, Leitstand-Anweisung).
