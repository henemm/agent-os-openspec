# Mini-Spec: ship-nacheinander-1426 (Issue #1426)

Nach dem Merge mehrerer PRs kurz hintereinander prüft der Hilfszweig-Lauf des Releases
einen Stand, der nie getestet wurde („Baum von Merge-Commit weicht vom getesteten Head ab“),
und die Veröffentlichung bleibt aus. PO-Entscheidung 2026-12-22: Auslieferungen laufen
**nacheinander** (Option 1). Teil 1 (SHA-Auflösung in `scope_for`) ist in 4.108.0.

## Scope

- In: `scripts/ship.py --merge` bringt den PR-Zweig vor dem Merge auf den Stand der Basis
  und wartet die CI erneut ab; Doku; Notizdatei; danach Branch-Schutz `strict=true`.
- Out: Änderungen am Release-Workflow, an `ci_adversary_gate.py`, an anderen Skripten.

## Was ändert sich

- `scripts/ship.py`: neue Funktion `behind_by(number)` (fragt `gh api repos/<o>/<r>/compare/<base>...<headOid>`,
  liefert `behind_by` oder `None` bei Fehler) und `bring_up_to_date(number, ...)`: liegt der Zweig
  hinter der Basis, `gh pr update-branch <N>`, dann `wait_ci` erneut, dann erneute Prüfung;
  höchstens 3 Runden. Aufruf in `main()` nach grüner CI und vor `merge_pr`. Ausgabe `UPDATED=<Runden>`.
  Scheitert `gh pr merge` und der Zweig liegt danach hinter der Basis, genau einmal dieselbe Schleife,
  dann erneut mergen.
- `docs/arbeitsweise.md` (Abschnitt Ausliefern): Satz „Der Zweig wird vor dem Merge auf den Stand der Basis gebracht, CI läuft erneut.“
- `changes/1426-ship-nacheinander.md` (bump: patch).
- Nach Auslieferung: Branch-Schutz `required_status_checks.strict=true` auf `main`.

## Acceptance Criteria

- **AC-1:** Liegt der PR-Zweig hinter der Basis (`behind_by > 0`), ruft `ship.py --merge` vor dem Merge `gh pr update-branch <N>` auf und wartet danach erneut auf grüne CI.
- **AC-2:** Liegt der Zweig nicht hinter der Basis, wird kein `update-branch` aufgerufen und der Ablauf bleibt wie bisher (kein zusätzlicher Wartezyklus).
- **AC-3:** Wird die CI nach `update-branch` rot oder läuft in Zeitüberschreitung, wird nicht gemergt (`MERGED=no`, Exit 1).
- **AC-4:** Nach höchstens 3 Aktualisierungsrunden ohne aufgeholten Stand wird nicht gemergt (`MERGED=no`), mit verständlicher Meldung.
- **AC-5:** Ist `behind_by` nicht ermittelbar (API-Fehler), wird wie bisher gemergt; die Prüfung blockiert nie allein wegen eines Abfragefehlers.
- **AC-6:** `UPDATED=<Runden>` erscheint in der Ausgabe, wenn mindestens eine Aktualisierung stattfand.
- **AC-8:** Scheitert `gh pr update-branch` selbst (zum Beispiel Konflikt oder fehlende Rechte), wird nicht gemergt (`MERGED=no`, Exit 1); das ist PO-bestätigt (2026-12-22) und gilt auch für den Wiederholungsversuch nach abgelehntem Merge.
- **AC-7 (nachgelagert):** Nach Auslieferung steht `strict=true` im Branch-Schutz von `main` und der nächste Hilfszweig-Lauf zeigt `SCOPE=short`.

## Test Plan

`tests/test_ship_nacheinander_1426.py`: `ship._gh`, `wait_ci`, `pr_view` durch Fakes ersetzt (kein Netz);
je ein Test pro AC-1 bis AC-6 und AC-8. AC-7 wird im Betrieb belegt (Branch-Schutz abfragen, Hilfszweig-Lauf).

## Definition of Done

- Neue Tests grün, bestehende `tests/test_ship_*` grün.
- Notizdatei und Doku-Satz vorhanden.
- Branch-Schutz `strict=true` gesetzt, nächster Hilfszweig-Lauf `SCOPE=short`, Version erscheint nach dem Merge.
