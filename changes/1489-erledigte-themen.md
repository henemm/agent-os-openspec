bump: patch

### Fixed — Erledigte Themen verschwinden aus „Mit dir zu klären“ (#1489)

- `entscheidung.py pruefen` erledigt offene Themen, deren Ticket in GitHub geschlossen ist (Labels der Grundlage weg); der Takt von `leitstand_warten.py` und jedes `ablegen` rufen die Prüfung auf, fail-open.
- Neues Feld `geprueft` (gesetzt von `ablegen` und `entscheidung.py geprueft <schlüssel>`); das Cockpit zeigt ein offenes Thema nur, wenn es höchstens 4 Stunden ungeprüft ist.
- Die Wartemeldung nennt ein länger ungeprüftes Thema einmal je Prüfstand; die Leitstand-Anleitung schreibt den Abgleich bei Start, nach Wartemeldungen und vor jedem `ablegen` vor.
