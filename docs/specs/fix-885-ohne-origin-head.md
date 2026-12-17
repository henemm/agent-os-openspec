---
entity_id: fix-885-ohne-origin-head
type: bugfix
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: fix-885-ohne-origin-head
tags: [config, worktree, gates, "#885", "#1060"]
---

# Worktree-Sitzungen lesen den gemergten Stand auch ohne origin/HEAD (#885, Nachbesserung)

## Approval

- [ ] Approved

## Purpose

Die Korrektur aus 4.52.2 wirkt nur, wenn der Haupt-Ordner den Verweis `refs/remotes/origin/HEAD` hat (er sagt, welcher Zweig der Hauptzweig auf dem Server ist). Bei mehreren Projekten fehlt er, dann liest eine Worktree-Sitzung wieder die womöglich veraltete Config des Haupt-Ordners. Künftig gilt in diesem Fall der Stand von `origin/main`, ersatzweise `origin/master`.

Diese Spec löst aus `docs/specs/fix-885-worktree-config.md` ausdrücklich ab: **AC-4** (ohne `origin/HEAD` gilt der Haupt-Ordner), **AC-11** (Fall ohne `origin/HEAD` bei `deploy.autonomous`), **AC-12** (Quellenangabe nennt immer "origin/HEAD") und in den Implementierungsdetails den Schritt 3 "Fehlt er: `None`". Alles Übrige der alten Spec gilt weiter.

## Source

- **File:** `core/hooks/config_loader.py`
- **Identifier:** `merged_config_text`, `config_source_note`, `load_config`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `config_loader._session_worktree` | function | Nur echte Worktree-Sitzungen lesen den gemergten Stand |
| `config_loader._git_read` / `_GIT_BUDGET_S` | function | Lesende git-Aufrufe, gemeinsame Zeitgrenze von 3 s |
| `config_loader._origin_config` | function | Liest die Config aus dem gewählten Verweis |
| `config_loader.effective_config_text` | function | Mitnutzer, Verhalten folgt automatisch |
| `evidence_gate._raw_config_mentions_gate` | function | Mitnutzer, Verhalten folgt automatisch |
| `workflow.trusted_config` | function | Mitnutzer, Verhalten folgt automatisch |
| `workflow._merged_deploy_autonomous` | function | Mitnutzer, Docstring wird nachgezogen |
| `session_banner._default_branch` | function | Vorbild für die Reihenfolge main, dann master |
| `git for-each-ref` | extern | Liest die drei Verweise in einem Aufruf |

## Scope

- **Affected Files:**
  - `core/hooks/config_loader.py` (MODIFY): Wahl des Verweises, Quellenangabe
  - `core/hooks/workflow.py` (MODIFY): Docstrings zu `deploy.autonomous` und `trusted_config`
  - `tests/test_worktree_config_885.py` (MODIFY): geänderte und neue Fälle
  - `docs/bedienung.md` (MODIFY): Satz zum gemergten Stand um den Ersatzweg ergänzen
  - `CHANGELOG.md`, `.claude-plugin/plugin.json`, `README.md`, `CLAUDE.md` (MODIFY): Versionsbump (in den beiden letzten nur die Versionszeile)
- **Estimated Changes:** ca. 20 Zeilen Produktivcode, dazu ca. 100 Zeilen Tests und wenige Zeilen Doku

## Implementation Details

In `merged_config_text` ersetzt ein einziger Aufruf `git for-each-ref --format='%(refname) %(symref)'` über `refs/remotes/origin/HEAD`, `refs/remotes/origin/main` und `refs/remotes/origin/master` den bisherigen `symbolic-ref`-Aufruf.

Wahl des Verweises:

1. `origin/HEAD` ist symbolisch und zeigt unter `refs/remotes/origin/`: dieses Ziel (wie bisher).
2. `origin/HEAD` zeigt auf etwas außerhalb, oder ist vorhanden und nicht symbolisch: Rückfall auf den Haupt-Ordner (F005 bleibt).
3. `origin/HEAD` fehlt oder zeigt ins Leere (git lässt es dann in der Ausgabe aus, Exit 0): `origin/main`, danach `origin/master`.
4. Keiner der drei nutzbar oder git-Fehler: Rückfall auf den Haupt-Ordner.

Die Namen werden exakt verglichen, weil das git-Muster auch Zweige wie `origin/main/x` trifft.

Die gecachte innere Funktion liefert Text und genutzten Verweis. `merged_config_text` behält seine Signatur. `config_source_note()` nennt den genutzten Verweis (`gemergter Stand (origin/main)`); die Angabe in `load_config()` wird mitgezogen.

Alle weiteren Regeln bleiben: eigene Änderung im Haupt-Ordner führt zum Rückfall (verglichen gegen den gewählten Verweis), Symlink-Regel, `config.yaml`-Regel, Zeitgrenze, höchstens 5 git-Aufrufe.

Die Config des Worktree-Zweigs wird weiterhin nie gelesen (#153).

Verworfen: zusätzliches `rev-parse` (bis 7 git-Aufrufe) und `git remote set-head origin -a` beim Sitzungsstart (braucht Netz, ändert fremde Repos, wirkt erst ab der nächsten Sitzung).

Nicht Teil: `hook_utils` und `bash_gate` verhalten sich ohne `origin/HEAD` bewusst streng und lesen keine Config.

## Expected Behavior

- **Input:** Hook läuft in einer Worktree-Sitzung; Haupt-Ordner auf altem Stand ohne `origin/HEAD`, `origin/main` oder `origin/master` enthält die neuere Config.
- **Output:** `load_config()`, `trusted_config()`, `evidence_gate` und `deploy_autonomous()` sehen die Werte des gemergten Stands; die Quellenangabe nennt den genutzten Verweis.
- **Side effects:** Nur lesende git-Aufrufe, kein Netz, keine Schreibzugriffe, fremde Repos werden nicht verändert.

## Known Limitations

In einfacher Sprache, was auch nach dieser Änderung gilt:

- **Anderer Hauptzweig:** Fehlt der Verweis und heißt der Hauptzweig eines Projekts weder `main` noch `master`, kann ein liegengebliebener alter `main`-Stand gelten. Dasselbe gilt, wenn der Hauptzweig `master` heißt und daneben noch ein alter `main` existiert. Gibt es weder `main` noch `master`, gelten wie bisher die Einstellungen des Haupt-Ordners.
- **Selbstständiges Ausliefern:** Ist in einem Projekt die Erlaubnis zum selbstständigen Ausliefern (`deploy.autonomous: true`) bereits übernommen (gemergt), wirkt sie künftig auch ohne den Verweis. Bisher blieb sie dort ohne Wirkung, solange der Haupt-Ordner veraltet war.
- **Aktualität:** Der Stand ist nur so frisch wie der letzte Abgleich mit dem Server (`git fetch`).
- **Erst nach Übernahme:** Eine nur in der Arbeitskopie geänderte Einstellung wirkt weiterhin erst nach dem Merge.
- **Eigene Änderung im Haupt-Ordner:** Dann gilt wie bisher der Haupt-Ordner.
- **Server-Name:** Nur der Server-Eintrag mit dem Namen `origin` wird gelesen.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] In einem Wegwerf-Repo mit altem Haupt-Ordner und gelöschtem `origin/HEAD` liefert eine Worktree-Sitzung den gemergten Testbefehl, und die Meldung "Kein Testbefehl konfiguriert" erscheint nicht mehr
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün, insbesondere #153, #292, #372, #707)

## Acceptance Criteria

- **AC-1:** Given ein echter Worktree, Haupt-Ordner veraltet, `origin/HEAD` gelöscht, `origin/main` mit gemergtem `qa_gate.test_command` / When `load_config()` im Worktree läuft / Then gilt der gemergte Wert
  - Test: `tests/test_worktree_config_885.py::test_without_origin_head_uses_origin_main`
- **AC-2:** Given `origin/HEAD` fehlt und auf dem Server gibt es nur `master` / When `load_config()` im Worktree läuft / Then gilt der Stand von `origin/master`
  - Test: `tests/test_worktree_config_885.py::test_without_origin_head_uses_origin_master`
- **AC-3:** Given `origin/HEAD` fehlt, `origin/main` und `origin/master` existieren mit verschiedenen Werten / When `load_config()` im Worktree läuft / Then gewinnt `origin/main`
  - Test: `tests/test_worktree_config_885.py::test_without_origin_head_main_wins_over_master`
- **AC-4:** Given `origin/HEAD` fehlt und weder `origin/main` noch `origin/master` existieren / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner ohne Ausnahme
  - Test: `tests/test_worktree_config_885.py::test_fallback_without_any_known_ref`
- **AC-5:** Given `origin/HEAD` fehlt und es gibt nur einen Verweis `origin/main/x` / When `load_config()` im Worktree läuft / Then wird er nicht als `origin/main` genommen, es gilt der Haupt-Ordner
  - Test: `tests/test_worktree_config_885.py::test_prefix_match_is_not_origin_main`
- **AC-6:** Given `origin/HEAD` zeigt auf `origin/develop`, `origin/main` hat einen abweichenden Wert / When `load_config()` im Worktree läuft / Then gilt der Stand von `origin/develop`
  - Test: `tests/test_worktree_config_885.py::test_origin_head_target_wins_over_main`
- **AC-7:** Given `origin/HEAD` zeigt auf einen nicht vorhandenen Zweig / When `load_config()` im Worktree läuft / Then gilt der Stand von `origin/main`
  - Test: `tests/test_worktree_config_885.py::test_dangling_origin_head_uses_origin_main`
- **AC-8:** Given `origin/HEAD` ist vorhanden, aber nicht symbolisch / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner
  - Test: `tests/test_worktree_config_885.py::test_non_symbolic_origin_head_falls_back`
- **AC-9:** Given `origin/HEAD` zeigt auf einen lokalen Zweig mit selbst angehobenen Grenzen / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner: Grenze unverändert und `qa_gate.test_command` leer, trotz vorhandenem `origin/main`
  - Test: `tests/test_worktree_config_885.py::test_origin_head_must_point_to_origin`
- **AC-10:** Given `origin/HEAD` fehlt, der tatsächliche Hauptzweig heißt anders und ein alter `origin/main` existiert / When `load_config()` im Worktree läuft / Then gilt der Stand von `origin/main` (bekannte Grenze, bewusst festgehalten)
  - Test: `tests/test_worktree_config_885.py::test_other_default_branch_without_head_uses_main`
- **AC-11:** Given `deploy.autonomous: true` ist gemergt und `origin/HEAD` fehlt / When `deploy_autonomous()` läuft / Then ist das Ergebnis wahr; bei geänderter oder committeter, nicht gemergter Config im Haupt-Ordner bleibt es falsch
  - Test: `tests/test_worktree_config_885.py::test_deploy_autonomous_behaviour_unchanged` (Fall `no_origin_head` erwartet jetzt wahr)
- **AC-12:** Given eine Worktree-Sitzung / When `config_source_note()` läuft / Then nennt sie mit `origin/HEAD` die Quelle wie bisher, ohne `origin/HEAD` den Stand `origin/main`, und ohne nutzbaren Verweis den Pfad im Haupt-Ordner
  - Test: `tests/test_worktree_config_885.py::test_config_source_note_names_actual_source`
- **AC-13:** Given `origin/HEAD` fehlt / When `load_config()` im Worktree läuft / Then erfolgen höchstens 5 git-Aufrufe und die gemeinsame Zeitgrenze von 3 s gilt weiter
  - Test: `tests/test_worktree_config_885.py::test_few_git_calls_without_origin_head` (Zeitgrenze zusätzlich: `test_total_git_time_budget`)

## Test Plan

Automatische Tests in `tests/test_worktree_config_885.py`, mit Wegwerf-Repos, lokalem "origin", echtem Worktree und ausschließlich erfundenen Daten. `origin/HEAD` wird erst nach dem letzten `fetch` gelöscht (git ab 2.48 legt es sonst neu an).

- `pytest tests/test_worktree_config_885.py`
- Geänderte Erwartung: `test_fallback_without_origin_head` geht in AC-1 auf; `test_deploy_autonomous_behaviour_unchanged` und `test_config_source_note_names_actual_source` werden angepasst
- Regression: `pytest tests/test_loc_gate_config_source_153.py` sowie die vorhandenen Tests zu #292, #372 und #707

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung ergänzt nur, wie der gemergte Stand gefunden wird. Die Grundsatzlinie (gemergter Stand statt Zweig-Config, #153, #707) bleibt, die Reihenfolge main, dann master folgt der bestehenden Regel in `session_banner`.

## Changelog

- 2026-12-17: Initial spec created
