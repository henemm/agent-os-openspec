bump: patch

### Fixed — TAP-Direktive „# TODO“/„# SKIP“ an ok/not-ok-Zeile ist kein Platzhalter (#708)

- `tdd_enforcement._find_placeholder` schneidet die TAP-Direktive (`# TODO …`, `# SKIP …`) von `ok`/`not ok`-Zeilen ab, bevor es nach Platzhaltern sucht; ein echtes RED-Artefakt von `node --test` mit todo-Tests wird nicht mehr abgelehnt. Testname und andere Zeilen werden weiter geprüft.
