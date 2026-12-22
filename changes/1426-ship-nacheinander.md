bump: patch

### Fixed — Auslieferungen nacheinander (#1426)

- `scripts/ship.py --merge` bringt den PR-Zweig vor dem Merge auf den Stand der Basis
  (`gh pr update-branch`), wartet die CI erneut ab und mergt erst dann; höchstens 3 Runden,
  Ausgabe `UPDATED=<Runden>`. Wird der Merge abgelehnt, weil die Basis inzwischen weiterzog,
  folgt genau eine weitere Runde. Ist der Abstand zur Basis nicht abfragbar, wird wie bisher
  gemergt. So prüft der Release-Hilfszweig wieder genau den getesteten Stand (`SCOPE=short`).
