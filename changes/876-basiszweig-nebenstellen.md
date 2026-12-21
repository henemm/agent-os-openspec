bump: minor

### Added — Basiszweig in ship.py, Commands und Abgleich (#876)

- `scripts/ship.py` nimmt als PR-Basis `--base`, sonst den Basiszweig (`base_branch`) des zum Branch passenden Workflows, sonst den Default-Branch. Bei einer anderen Basis als dem Default-Branch wartet es nach dem Merge nicht auf eine Veröffentlichung und meldet das.
- Neuer Befehl `workflow.py base-ref [<issue-nr|name>]` gibt `BASE_REF=origin/<zweig>` aus (ohne Workflow oder Feld `origin/main`); `/60-validate` und `/70-deploy` lesen die Basis darüber.
- Der Abgleich (`reconcile`) sucht die Spec im Basiszweig des Workflows statt fest in `origin/main`.
