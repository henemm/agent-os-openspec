bump: patch

### Fixed — Geschickte Bilder in der Großansicht der Sitzung (#1693)
- Die Bildansicht (⇧⌘I) findet jetzt auch Bilder, die Claude per `SendUserFile` geschickt hat, samt relativer Pfade. Bisher zählten nur mit `Read` geöffnete Bilder, sonst hieß es „Keine Bilder in dieser Sitzung“.
