bump: patch
### Fixed — Backlog: Epic-Zahl bleibt nach dem Neuladen richtig (#1355)
- Der Fensterbeleg zeigte: Direkt nach dem Speichern lädt das Cockpit neu, und GitHubs Summe je Epic hinkt dann einige Zeit hinterher, die Zahl sprang auf den alten Wert zurück („0 von 2 fertig“ bei 3 Teilen). `mitTeilen()` in `reihenfolge.js` setzt die Gesamtzahl deshalb aus den Erledigten und den frisch geladenen offenen Teilen zusammen. Test: `test_zahl_folgt_frischen_teilen_1355`.
