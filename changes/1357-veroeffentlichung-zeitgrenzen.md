bump: patch
### Fixed — Veröffentlichung und Testlauf hängen nicht mehr ohne Zeitgrenze (#1357)
- `release_notes.py wait-checks`: jeder `gh`-Aufruf endet spätestens mit der Restzeit der Frist; abgelaufene Frist meldet `CHECKS=timeout` mit Klartext auf stderr.
- CI-Job `tests`: `timeout-minutes: 25` und `pytest-timeout` (`--timeout=300` je Test), ein hängender Test macht den Lauf rot statt endlos.
