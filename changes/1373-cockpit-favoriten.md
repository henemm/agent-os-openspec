bump: minor

### Added — Cockpit-Übersicht: Projekte als Favorit, übrige hinter „N weitere Projekte“ (#1373)

- Jeder Projektblock trägt rechts im Kopf einen Stern (★/☆); sein Klick setzt oder löst den Favoriten (gespeichert unter `favoriten` in `openspec.leitstand`, am Gruppenschlüssel des Projekts).
- Mit mindestens einem vorhandenen Favoriten zeigt die Übersicht nur diese als volle Blöcke, darunter die gestrichelte Zeile „N weitere Projekte“ mit Hinweisen („N Fragen warten“, „N Sitzungen arbeiten“); ein Klick zeigt die übrigen als kompakte Einzeilen, „weniger zeigen“ verbirgt sie. Zifferntasten gelten nur den vollen Blöcken.
- Archivierte Repos erscheinen nirgends mehr (Liste, Zeile, Zahlen der Kopfzeile); ohne Archiv-Auskunft gilt keines als archiviert.
