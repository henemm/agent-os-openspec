bump: patch
### Changed — Lebende Teile vom alten Dirigenten gelöst (#1616)
- Nachweisweg in `/00-intake`, Rechnerliste und Herdr-Anbindung laden keine Module des alten Dirigenten mehr; er kann im nächsten Schritt (Epic #1156) gelöscht werden. Für Benutzer ändert sich nichts.
- `herdr_bridge.pane_lesen` meldet den Status, wie Herdr ihn liefert; eine Sitzung am Nutzungslimit gilt dort nicht mehr als arbeitend. Das betrifft nur den angehaltenen alten Dirigenten.
- Der ACL-Test zu #1575 läuft auch auf Rechnern, auf denen es zur geprüften Benutzernummer einen Namen gibt.
