# Basiszweig in ship.py, Commands und Abgleich (#876)

## Problem

#875 speichert je Workflow einen Basiszweig (`base_branch`). `scripts/ship.py`, `/60-validate`,
`/70-deploy` und der Abgleich `_reconcile_spec_in_main` nutzen weiter fest den Hauptzweig.

## Lösung

- `ship.py`: Basis = `--base`, sonst `base_branch` des zum Zweig passenden Workflows
  (`_shipping_workflow()`), sonst Default-Branch des Remotes. Weicht die Basis vom Default-Branch ab,
  wartet `ship.py` nicht auf eine Veröffentlichung (die läuft nur auf dem Hauptzweig).
- Neuer Befehl `workflow.py base-ref [<issue-nr|name>]` gibt `BASE_REF=origin/<zweig>` aus
  (ohne Workflow oder ohne Feld: `origin/main`). `/60-validate` und `/70-deploy` nutzen ihn.
- `_reconcile_spec_in_main` prüft gegen den Basiszweig des Workflows.

## Acceptance Criteria

- **AC-1:** Ein Workflow mit `base_branch=origin/<zweig>` führt in `ship.py` (ohne `--base`) zu `gh pr create --base <zweig>`.
- **AC-2:** Ohne `base_branch` oder ohne passenden Workflow nimmt `ship.py` wie bisher den Default-Branch; `--base` hat immer Vorrang.
- **AC-3:** Bei einer Basis ungleich dem Default-Branch wartet `ship.py` nach dem Merge nicht auf eine Veröffentlichung und meldet das.
- **AC-4:** `workflow.py base-ref` gibt den Basiszweig des aktiven bzw. des per Issue-Nummer gewählten Workflows aus, sonst `origin/main`.
- **AC-5:** `core/commands/60-validate.md` und `core/commands/70-deploy.md` lesen den Basiszweig über `base-ref` statt fest `origin/main`; die Skills sind neu erzeugt.
- **AC-6:** `_reconcile_spec_in_main` meldet `ja`, wenn die Spec im Basiszweig des Workflows liegt, auch wenn sie in `origin/main` fehlt.

## Known Limitations

- Passen mehrere Workflows gleich gut zum Zweig, gilt der Default-Branch (Hinweis auf stderr); `--base` hilft.
- GitHub schließt ein Issue bei `Closes #N` nur beim Merge in den Default-Branch; bei anderer Basis bleibt es offen.
- Die übrigen `origin/main`-Prüfungen im Abgleich (Vorarbeits-Suche #947) bleiben unverändert.

## Scope

`scripts/ship.py`, `core/hooks/workflow.py`, `core/commands/60-validate.md`, `core/commands/70-deploy.md`,
generierte `skills/`, Testdatei `tests/test_base_branch_nebenstellen_876.py`, `changes/876-basiszweig-nebenstellen.md`.
Nicht dabei: Vorarbeits-Suche #947, Release-Ablauf.

## Test Plan

Pytest mit Wegwerf-Repos und gestelltem `gh`: je Acceptance Criterion mindestens ein Test, erst rot, dann grün;
anschließend vorhandene Tests zu `ship.py`, Basiszweig (#875) und Abgleich.

## Definition of Done

Alle Acceptance Criteria durch Tests belegt, CI grün, PR mit `Closes #876` gemergt, Version veröffentlicht.
