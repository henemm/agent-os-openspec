bump: patch

### Tests — Leitstand leert trotz Hintergrundbefehlen, nie mitten im Zug (#1705)

- Ursache behoben mit #1723: Ein zu Ende gegangener Zug mit laufendem Hintergrundbefehl
  (`working`, „1 shell still running“) zählt als ruhend.
- Neuer Test: Ein Leitstand, dessen Zug noch arbeitet, wird beim Leeren nie unterbrochen.
