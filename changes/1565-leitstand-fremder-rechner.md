bump: patch
### Fixed — Cockpit erkennt Leitstand, der aus der Vorlage über `sh -c` startete (#1565)
- `sitzungen()` im Cockpit zählt eine Sitzung auch dann als Claude-Sitzung, wenn sie die Rolle `leitstand` trägt oder `claude` als Wort in der Shell-Befehlszeile steht; Leitstände auf anderen Rechnern werden dadurch gefunden (Folge von #1561).
