bump: minor

### Added — Leitstand lastet die freien Plätze aus (#1560)

- `leitstand_warten.py` zählt bauende Sitzungen (Status `working`, `openspec.turn` weder `wartet` noch `du`; `turn` wird nur bei einer Meldung oder fälliger Prüfung gelesen) und hängt an jede Wartemeldung die Zeile „Auslastung: bauend x von y, z Plätze frei“.
- Bauen weniger als das Soll (`soll` in `~/.openspec/leitstand.json` oder `OPENSPEC_LEITSTAND_SOLL`, Standard 3), weckt der Hook den Leitstand beim Sitzungsstart und danach höchstens alle `OPENSPEC_LEITSTAND_AUSLASTUNG` Sekunden (Standard 1800) mit einer „Auslastungsprüfung“; die Zeit der letzten Prüfung liegt in einer eigenen Datei neben dem Stand.
- `leitstand.md` hat den Abschnitt „Auslasten“: nach jeder Wartemeldung, jedem Abschluss, beim Start und bei der Auslastungsprüfung offene Tickets ohne Sitzung per `sitzung-starten.sh --ort` starten; Teilüberschneidung ist eine Auflage im Auftrag statt Grund zu warten; Zurückgehaltenes nennt er je Ticket mit Grund.
