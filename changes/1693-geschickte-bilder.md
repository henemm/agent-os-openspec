bump: patch

### Fixed — Bilder in Sitzungen lassen sich groß öffnen (#1693)
- Unter jedem gelesenen oder geschickten Bild steht jetzt „🔍 Groß ansehen“ (bei mehreren „🔍 Groß ansehen (2 Bilder)“). Ein Klick öffnet das Bild über das ganze Fenster der Herdr-App, auch wenn die Sitzung auf einem anderen Rechner läuft. Nötig sind das Layout „Leitstand“ und ein erneutes `herdr_app_bild.py einrichten` und `herdr_app_cockpit.py einrichten`.
- Die Bildansicht (⇧⌘I) findet jetzt auch Bilder, die Claude per `SendUserFile` geschickt hat, samt relativer Pfade. Bisher zählten nur mit `Read` geöffnete Bilder, sonst hieß es „Keine Bilder in dieser Sitzung“.
- Der Secrets-Schutz hält Aufrufe eines Mods, die eine Umgebungsvariable lesen, nicht mehr für einen Dateizugriff.
