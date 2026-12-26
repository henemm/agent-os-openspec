bump: patch

### Fixed — melden: eigener Rechnername und --force (#1666)

- `workflow.py melden <eigener-rechner>/<t>` stellt lokal zu (Kurzname aus `hostname -s` und LocalHostName), und `hc send` läuft mit `--force`, damit auch beschäftigte Zielsitzungen die Meldung erhalten (vorher Exit 9). Fehlertext nennt jetzt die hc-Meldung.
