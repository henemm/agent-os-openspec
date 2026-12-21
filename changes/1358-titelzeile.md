bump: patch

### Fixed — Ruhende Sitzungen mit langem Titel laden nach (#1358)

- Plugin-Nachladen erkennt die obere Trennlinie der Eingabezeile auch dann, wenn sie
  einen gekürzten Sitzungstitel trägt (`<Titel>… ─`). Solche Sitzungen galten bisher
  als „unklar“ und blieben auf dem alten Stand.
