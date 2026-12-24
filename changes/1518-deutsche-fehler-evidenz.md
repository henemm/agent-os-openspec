bump: patch
### Fixed — Deutsche Fehlerzeilen gelten als rote Evidenz im TDD-Gate (#1518)
- `tdd_enforcement.py`: `FEHLER <Fall>` am Zeilenanfang und `N Fehler` (N ≥ 1) zählen als Fehler-Evidenz; `0 Fehler` nicht.
