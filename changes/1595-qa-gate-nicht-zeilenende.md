bump: patch

### Fixed — qa_gate wertet „nicht“ am Zeilenende nicht mehr als Rot (#1595)
- `_DE_RED_RE` erlaubt zwischen „nicht“ und „ok“ nur Leerraum derselben Zeile; grüne TAP-Ausgabe mit Testnamen „… nicht“ vor einer `ok`-Zeile gilt wieder als grün.
