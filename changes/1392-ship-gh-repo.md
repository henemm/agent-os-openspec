bump: patch

### Fixed — ship.py nennt gh das Zielprojekt, qa_gate schützt die Belegdatei (#1392)

- `scripts/ship.py` gibt jedem `gh`-Aufruf (auch `gh api`) `GH_REPO=<owner>/<repo>` aus der Push-Adresse von `origin` mit, wenn diese auf github.com oder ssh.github.com zeigt; ein zusätzliches Remote wie `upstream` lenkt `gh` nicht mehr ab. Andere Hosts, lokale Pfade und fehlendes `origin` bleiben wie bisher.
- Scheitert `gh pr create`, nennt die Meldung den eigentlichen Fehler ohne die irreführende Zeile `Warning: N uncommitted change(s)`.
- `qa_gate.py --run` bricht ab, wenn stdout oder stderr auf die Belegdatei `test-run-output.txt` umgeleitet ist, ohne den Testbefehl auszuführen oder einen Stempel zu schreiben; `/50-implement` Schritt 8d sagt das.
