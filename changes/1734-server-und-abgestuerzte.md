bump: patch

### Fixed — Arbeitskopien bleiben auf dem Server und nach Abstürzen nicht mehr liegen (#1734)

- Nach `close-self` hielt auf Linux die aufrufende Shell (dash) die Arbeitskopie selbst fest, sie blieb mit „laufendes Programm sh“ liegen. Das Aufräumen ersetzt die Shell jetzt.
- Die Sperre einer Claude-Sitzung, die nicht mehr läuft, hält eine Kopie nicht mehr fest. Alle übrigen Prüfungen (ausgeliefert, gesichert, unbenutzt, 6 Stunden Ruhe) gelten weiter.
