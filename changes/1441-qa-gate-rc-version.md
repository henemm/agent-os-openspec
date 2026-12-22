bump: patch

### Fixed — qa_gate liest Versionsangabe `rc.39` nicht mehr als Exit-Code (#1441)
- `rc` zählt nur noch mit `=` oder `:` als Exit-Code; „1.0.0-rc.39“ in Testausgaben löst keinen Fehlalarm BROKEN mehr aus.
