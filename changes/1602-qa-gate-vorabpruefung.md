bump: patch

### Fixed — qa_gate --run prüft Protokoll und Screenshot vor dem Testlauf (#1602)
- `qa_gate.py --run --checklist/--screenshot` bricht bei offenem Punkt, fehlendem Verdict oder fehlendem Screenshot sofort ab, ohne den langen Testlauf zu starten; die Prüfung nach dem Lauf bleibt.
- `/50-implement` Step 8c nennt `adversary_dialog.py validate` nach `stamp`.
