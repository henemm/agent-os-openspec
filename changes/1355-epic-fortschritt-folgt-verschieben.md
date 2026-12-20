bump: patch

### Fixed — Backlog: Fortschrittszahl der Epic-Zeile folgt Verschieben, Herausnehmen und Rückgängig (#1355)

- Nach Verschieben, Herausnehmen oder Rückgängig zeigte die Epic-Zeile im Backlog kurz die alte Zahl („0 von 2 fertig“ bei 3 Teilen), weil die sofortige Anzeige (`anwenden()` in `reihenfolge.js`) nur das Issue umhängte, die GitHub-Summe des Epics aber stehen ließ. Jetzt zählt `bewegen()` bei Epic-Wechsel das alte Epic um eins herunter und das neue um eins herauf; Umordnen im selben Epic ändert nichts. Nach dem nächsten Laden gilt wieder GitHubs Summe. Test: `test_fortschritt_folgt_verschieben_1355`.
