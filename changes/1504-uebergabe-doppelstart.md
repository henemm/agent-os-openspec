bump: patch

### Fixed — Übergabe startet genau eine Nachfolgerin (#1504)

- Meldet `herdr-app do space.new` einen Fehler, hat das Terminal aber trotzdem angelegt, übernimmt die Übergabe dieses Terminal (lebend, selber Ordner, nach dem Aufruf angelegt, Auftrag im Startbefehl) statt per `hc run` eine zweite Nachfolgerin zu starten.
- Erfolgsweg und Zeitlimit bleiben unverändert (dort keine Suche, kein zweiter Start).
