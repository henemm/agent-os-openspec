bump: patch

### Fixed — Leitstand-Themen: Nacharbeiten aus der Gegenprüfung (#1401)

- Automatische Eingaben (`<bash-input>`, `<bash-stdout>`, `<bash-stderr>`, `<local-command-…>`, `<Name> hook feedback:`) erscheinen im Thema nicht mehr als Aussage des PO.
- Die Bildsuche in Antworten ist auch bei einer offenen Klammer mit vielen Leerzeichen sofort fertig; Bilder mit Leerzeichen, Klammerpaar, Titel oder `<…>` im Ziel werden weiter erkannt.
- Lokale Bilder als `file://`-Adresse oder mit `%20` statt Leerzeichen werden ins Thema kopiert; ein Dateiname mit wörtlichem `%20` wird weiter gefunden.
- Nur das Leitstand-Terminal (Label `openspec.rolle=leitstand`) merkt sich Eingaben für `zuordnen`; liegengebliebene Merkdateien über der Aufbewahrungsfrist räumt `ablegen` weg.
- `beispiel#812` und `henemm/beispiel#812` ergeben eine Themenablage, `schliessen` findet sie mit beiden Schreibweisen; Tickets anderer Eigentümer bleiben getrennt.
