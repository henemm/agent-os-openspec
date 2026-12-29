bump: minor

### Added — Ruhende Sitzungen per /restart neu starten (#1757)

- `workflow.py neustarten <rechner>/<terminal>` tippt `/restart` in eine ruhende Sitzung mit leerer Eingabezeile, damit sie neue Claude-Code-Version, Modell und Plugin lädt; das Gespräch bleibt erhalten. Arbeitende Sitzungen und Text in der Eingabe lehnt der Befehl mit Grund ab.
- Ist Remote Control verbunden (Claude Code verweigert dann `/restart`), trennt der Befehl sie über `/remote-control`; nach dem Neustart verbindet sie sich von selbst wieder.
- Leitstand-Anweisung: wann der Leitstand ruhende Sitzungen neu startet.
