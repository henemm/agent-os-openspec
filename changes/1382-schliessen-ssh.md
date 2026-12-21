bump: patch

### Fixed — Übergabe über Rechnergrenzen schließt die Vorgängerin wieder (#1382)

- Der Schließ-Befehl des Fernstarts setzt keine alten herdr-Variablen mehr, sondern übergibt den `hc`-Pfad des Quell-Rechners als `OPENSPEC_HC_BIN`.
- `handoff --close-prev` nutzt diesen Pfad, wenn per ssh keine eigene App-Sitzung erkannt wird, und beendet die belegte, ruhende Vorgängerin per `hc kill`. Ohne gültigen Wert bleibt alles wie bisher.
