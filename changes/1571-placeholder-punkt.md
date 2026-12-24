bump: patch

### Fixed — tdd_enforcement: punktgetrennte Kennung mit „placeholder“ gilt nicht mehr als Platzhalter (#1571)

- `_PLACEHOLDER_RE` ignoriert TODO/PLACEHOLDER/FIXME, wenn sie per Punkt oder Bindestrich an einen Bezeichner gebunden sind (z. B. `app.detail.placeholder` in XCUITest-Ausgabe); freistehende Wörter und „TODO.“ am Satzende werden weiter gefunden.
