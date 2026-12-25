bump: minor

### Added — Prüfliste per `adversary_dialog.py tick` abhaken (#1631)

- Neues Kommando `adversary_dialog.py tick <protokoll> <punkt> --beleg "<Zitat>"`: hakt einen offenen Checklisten-Punkt (Kennung wie `AC-2` oder eindeutiger Textteil) nur ab, wenn das Zitat wörtlich im Abschnitt `## Dialog` steht, und schreibt den Beleg in die Zeile (`— Beleg: …`).
- Ohne Beleg, mit Beleg außerhalb von `## Dialog`, bei keinem oder mehrdeutigem Treffer und bei nachgelagerten Punkten (`workflow.py nachweis`) bricht es mit Exit 1 ab und lässt das Protokoll unverändert; ein bereits abgehakter Punkt bleibt unverändert (Exit 0).
- `/50-implement` (8b/8c) und der Prüfer-Agent `implementation-validator` nennen diesen Weg; Häkchen werden nicht mehr per Texteditor gesetzt, was der Auto-Modus-Prüfer von Claude Code sperrte.
