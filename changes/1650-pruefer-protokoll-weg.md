bump: minor

### Added — Prüfer-Protokoll über eigene Schreibbefehle (#1650)

- `adversary_dialog.py` hat vier neue Befehle, die das Prüfprotokoll nur anlegen oder ergänzen, nie bestehenden Text ändern: `anlegen` (Gerüst ohne leere Runden), `runde` (nummeriert die Runde selbst, Text per stdin), `herkunft` und `verdict` (ein zweites Urteil wird angehängt, das letzte gilt).
- Der Prüfer (`implementation-validator`) legt sein Protokoll selbst an und schreibt es nur noch über diese Befehle; danach hakt er mit `tick` ab und stempelt mit `stamp`, jeweils als eigener Aufruf. Freies Schreiben per Python, `open()` oder Umleitung ist untersagt. Bisher sperrte der Auto-Modus von Claude Code diesen Schritt als vermeintliche Fälschung des Prüfnachweises.
- `/50-implement` Step 8a legt das Protokoll nicht mehr per `scaffold`-Umleitung an; der alte Befehl `scaffold` bleibt für Bestandsaufrufe erhalten.
