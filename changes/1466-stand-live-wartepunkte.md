bump: patch

### Fixed — Wartepunkte nach dem Leeren kommen aus hc, nicht aus der Stand-Datei (#1466)

- Nach dem Leeren nennt der Auftrag Wartepunkte und offene Fragen an den PO aus der Stand-Datei als veraltet; sie werden nicht übernommen.
- Der Auftrag hängt den Abschnitt „Wartepunkte laut hc (jetzt)“ an: wartende andere Terminals desselben Projekts laut `hc ls --json` mit ihren `openspec.frage.*`-Labels (fail-open: „nicht ermittelbar“).
- Die Anweisungen zur Stand-Sicherung verbieten, Wartepunkte oder offene Fragen an den PO in den Stand zu schreiben.
