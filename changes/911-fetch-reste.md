bump: patch

### Fixed — Abgebrochener Fetch beim Sitzungsstart hinterlässt keine Reste mehr (#911)

- Läuft der Fetch des Sitzungsbanners in den Timeout, wird seine Prozessgruppe angehalten, ihre offenen `tmp_*`-Dateien unter `<git-common-dir>/objects` werden ermittelt (Linux `/proc`, sonst `lsof`), die Gruppe wird beendet und genau diese Dateien werden gelöscht.
- Fremde Reste und Dateien außerhalb von `objects` bleiben erhalten; lassen sich die offenen Dateien nicht ermitteln, wird nichts gelöscht. Das Aufräumen dauert höchstens rund 1 Sekunde.
