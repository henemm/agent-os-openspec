bump: patch

### Fixed — Token-Bericht zählt lange Sitzungen ohne Platzhalter (#1582)

- `scripts/token_tag.py` zählt für „lang (>=150)“ nur echte Modellaufrufe der Hauptsitzung; `<synthetic>`-Einträge ohne Token (Werkzeugaufrufe im REPL, in henemm-buchfuhrung, buha und unified-inbox-app zwei Drittel aller Einträge) zählen nicht mehr. MacBook Pro 19.–24.12.: 1 statt 18 lange Sitzungen; die Kontext-Leerung selbst lief dort korrekt.
