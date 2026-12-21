bump: patch

### Changed — Projekte in der Cockpit-Übersicht als eigene, gleich hohe Blöcke (#1371)

- Jedes Projekt steht in der Übersicht in einem eigenen Block mit Rahmen und großem Namen; eingeklappt immer genau zwei Epic-Zeilen fester Höhe und eine Fußzeile, damit alle Blöcke gleich hoch sind, auch ruhende.
- Die zwei Zeilen wählt `zweiZeilen()` in `modell.js`: beauftragt vor Frage vor arbeitender Sitzung, sonst die bisherige Reihenfolge; „Ohne Epic“ belegt die zweite Zeile.
- Fußzeile „Alle Epics sichtbar“, „+ 1 weiteres Epic“ oder „+ N weitere Epics“, bei verdeckten Fragen „· davon M mit Frage“; ein Klick klappt alle Epics auf, „weniger zeigen“ zu. Der Aufklapp-Pfeil ruhender Projekte entfällt.
- „Kein Epic offen“ steht in einem Block ohne Epics nur noch einmal.
- Noch nicht belegt: dass die Liste im echten Fenster genau einen Rollbalken hat und nichts abschneidet (AC-7, auch bei sehr schmalem Fenster). Das Ticket bleibt bis zu diesem Beleg offen.
