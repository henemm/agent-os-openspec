bump: minor
### Changed — Entscheidungskarten sind abgeleitet, nicht gespeichert (#1502)
- Eine Karte steht nur, solange ihre Grundlage jetzt wirklich auf den PO wartet (Live-Zustand der Sitzung bzw. des Leitstands); im Zweifel ist sie weg.
- `entscheidung.py ablegen --fuer`, neu `verwerfen`, `schliessen --wahl`; Wahl und „Keine davon“ im Cockpit wirken sofort, neuer Knopf „Keine davon“.
- Entfallen: 4-Stunden-Regel und `geprueft`-Stempel (`geprueft` bleibt als Befehl ohne Wirkung).
