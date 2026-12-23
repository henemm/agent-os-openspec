bump: patch

### Fixed — Cockpit lädt nach dem Einrichten neu, Übersicht bleibt brauchbar (#1490)
- `herdr_app_cockpit.py einrichten` und `herdr_app_projekte.py einrichten` schreiben zuletzt `main.js` an Ort und Stelle neu; die laufende Herdr-App lädt den Mod dadurch sofort neu.
- Die Projektliste der Übersicht behält mindestens 180 Punkt Höhe; Themenblock und aufgeklappte Rechner-Auslastung geben Höhe ab und rollen.
- Kopfzeile „N Epics beauftragt, noch ohne Sitzung“ statt „an keinem wird gearbeitet“.
- „Jetzt gerade“ nennt den Ticket-Titel statt abgeschnittener oder Arbeitskopie-Namen; Leitstand-Sitzungen zählen nicht als Arbeit.
- Die Fußzeile „Es arbeiten:“ bricht um, statt rechts abzuschneiden.
