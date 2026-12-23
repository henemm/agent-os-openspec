bump: patch

### Fixed — Themenblock verdrängt die Projektliste nicht mehr (#1490)
- Cockpit-Übersicht: Der Block „Mit dir zu klären“ / „Für dich entschieden“ ist nur so hoch wie seine Einträge (`overflow_y_scroll()` statt `overflow_y_scrollbar()`, Höchsthöhe 440); die Projektzeilen stehen wieder darunter.
- „Für dich entschieden“ zeigt nur noch Entscheidungen des Leitstands der letzten 24 Stunden (höchstens 5, neueste zuerst); Entscheidungen des PO und Themen ohne `entschieden_von` erscheinen nicht.
- `entscheidung.py schliessen` kennt `--von po|leitstand` (Vorgabe `po`) und schreibt `entschieden_von` ins Thema; ein anderer Wert ist ein Fehler ohne Wirkung. Die Leitstand-Anleitung nennt, wann `--von leitstand` gilt.
