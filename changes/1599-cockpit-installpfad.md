bump: patch

### Fixed — Cockpit-Installer schreibt keine Temp-Pfade in die echte Konfiguration (#1599)

- `einrichten` von Cockpit, Ticket-Spalte und Projekte-Spalte bricht ohne `HERDR_APP_HOME` aus einem Temp-Ordner (`tempfile.gettempdir()`, `/tmp`, `/var/folders`) mit Meldung „Temp“ ab und ändert nichts; isolierte Läufe mit `HERDR_APP_HOME` richten weiter ein.
- `plugin_refresh.sync_cockpit()` richtet ein schon eingerichtetes Cockpit nach jedem Plugin-Update aus der neuesten Version neu ein, damit der Messpfad zu `dirigent_auslastung.py` gültig bleibt.
- Das Server-Symbol kommt aus der Messung (`system` linux/macos aus `dirigent_messung.auswerten`, je Rechner durchgereicht), nicht mehr aus dem festen Namen „rennwienix“.
