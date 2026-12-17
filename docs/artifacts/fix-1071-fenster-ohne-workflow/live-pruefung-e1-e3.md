# Live-Prüfung E1–E3 (#1071), 2026-12-17, eigene Testfenster, erfundene Daten

- E1 positiv: Ein nicht abgeschickter Entwurf steht in `pane read --source visible`:
  `❯ erfundener Entwurf 1071, nicht abschicken` zwischen den zwei Trennlinien.
  `state_change_seq` ändert sich beim Tippen NICHT (10771 vorher und nachher) → Prüfsumme der Eingabezeile ist nötig.
  Die Eingabebox kann auch Vorschlags- oder Platzhaltertext zeigen (`❯ Try "…"`); der ist stabil.
- E2 positiv: Dialoge haben keine Eingabebox (zwei `─`-Linien mit `❯`-Zeile dazwischen).
  - Rückfrage: eine `─`-Linie, `Ask · …`, `❯ 1. …`, Schluss `↑/↓ to navigate · enter to select · esc to cancel`; Status `blocked`.
  - Berechtigung: eine `─`-Linie, innen `╌`-Linien, `Do you want to proceed?`, `❯ 1. Yes`, Schluss `… esc to cancel`; Status `blocked`.
- E3 positiv: `agent list` liefert `terminal_id`, `state_change_seq`, `workspace_id` lokal (iMac) und auf dem MacBook Pro (3 von 3).
