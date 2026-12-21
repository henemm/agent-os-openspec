bump: minor

### Added — Gespräch zum Thema beim Leitstand (#1379)

- `scripts/entscheidung.py ablegen` legt je Ticket und Thema eine Ablage an (`~/.openspec/themen/<schlüssel>/thema.json`, nur für den eigenen Benutzer lesbar) mit Möglichkeiten, Empfehlung und Verlauf; die Grundlage nennt den Themenordner (`thema_pfad`). Erneutes `ablegen` zum selben Thema ersetzt den Vorschlag, der Verlauf bleibt („Vorschlag geändert“), die Labels der vorigen Grundlage verschwinden. `--fuer <rechner>/<adresse>` bindet das Thema an die Wartestelle einer Arbeitssitzung.
- Neue Befehle `themen`, `zeigen <schlüssel>`, `schliessen --ticket … --thema … --satz …` (Satz als Kommentar am Ticket, Thema entschieden) und `zuordnen <schlüssel>` (Eingabe des PO ohne Marke und Antwort des Zugs kommen in den Verlauf).
- `herdr_needs_you.py`: eine Eingabe mit der Marke `[Thema <schlüssel>]` steht als Eintrag „PO“ im Verlauf; die ganze Antwort des Leitstands in einem Zug mit Marke oder `ablegen` als Eintrag „Leitstand“, lokale Bilder werden in den Themenordner kopiert.
- `leitstand_warten.py`: ein gebundenes Thema wird erledigt, wenn im Workflow zum Ticket nach dem Ablegen eine Freigabe des PO steht; wartet die Sitzung ohne diesen Beleg nicht mehr, nennt die Wartemeldung das Thema einmal.
