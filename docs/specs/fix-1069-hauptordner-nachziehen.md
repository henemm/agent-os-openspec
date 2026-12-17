---
entity_id: fix-1069-hauptordner-nachziehen
type: feature
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: fix-1069-hauptordner-nachziehen
tags: [worktree, git, sync, hooks, ship, "#1069", "#1060"]
---

# Hauptordner nach Übernahme auf main selbst nachziehen, auch aus dem Worktree (#1069)

## Approval

- [ ] Approved

## Purpose

Wer in einem Worktree arbeitet und seinen Stand auf den Hauptzweig bringt, lässt den Hauptordner des Projekts veraltet zurück. Bisher durfte nur eine Sitzung im Hauptordner nachziehen (`sync-main`, #169), und das Gleiche war im Session-Banner ein zweites Mal gebaut (#185, #399). Künftig zieht das Plugin den Hauptordner nach einem erfolgreichen Push auf den Hauptzweig oder einer Übernahme (`git push`, `gh pr merge`, `scripts/ship.py`) selbst nach, und `sync-main` funktioniert auch aus dem Worktree. Beides läuft über EINE gemeinsame Umsetzung mit denselben Sicherheitsregeln (Epic #1060).

## Source

- **File:** `core/hooks/session_banner.py`
- **Identifier:** neue Funktion `sync_folder` samt Ergebnis-Typ `SyncResult` (herausgelöst aus `main_folder_sync`, `_blocker`, `_ff_merge`, `_pull_forward`, `_main_checkout`); Aufrufer `session_singleton_guard._do_sync_main`, `post_bash.main`, `scripts/ship.py::main`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `session_banner._git`, `_git_env`, `_monotonic`, `_term_group` | function | Git ohne Anmeldedialog, mit Zeitgrenze und eigener Prozessgruppe (#371, #382, #399); werden vom Kern weiterverwendet |
| `session_banner._blocker` | function | Prüft laufenden Merge/Rebase, offene Änderungen an versionierten Dateien, eigene Commits; wird zum Kern |
| `session_banner._ff_merge` | function | `git merge --ff-only` mit eigenem Zeitbudget und `maintenance.auto=false`; wird zum Kern |
| `session_banner._main_checkout` | function | Erster Eintrag von `git worktree list` = Hauptordner; verliert die Bedingung "cwd ist der Hauptordner" |
| `session_singleton_guard._do_sync_main`, `_is_sync_main_command` | function | CLI-Modus `sync-main`; Regeln entfallen, ruft den Kern; Bash-Ausnahme im Hauptordner bleibt die einzige |
| `post_bash.main`, `_extract_stdout` | function | PostToolUse und PostToolUseFailure für Bash (`hooks/hooks.json`, beide mit `post_bash.py`, Timeout 30 s); neuer Auslöser |
| `hook_utils.framework_disabled` | function | `post_bash.main` steigt heute früh aus; das Nachziehen läuft davor, weil die Worktree-Pflicht auch bei `framework.enabled: false` gilt |
| `scripts/ship.py` (`push`, `merge_pr`, `start_plugin_refresh`) | module | Hintergrund-Auslieferung; ruft nach erfolgreichem Merge `sync-main` per Unterprozess, vor `start_plugin_refresh` |
| `config_loader.load_config`, `get_default_config`, `PLUGIN_CONFIG_KEYS` | function | Schalter `main_folder.auto_sync`, Vorgabe an |
| `tests/test_sync_main_169.py`, `tests/test_banner_behind_origin_185.py` | test | Regressionsschutz; `test_sync_aborts_in_worktree` kehrt sich um |
| `git`, `gh` (CLI) | extern | `worktree list`, `fetch`, `merge --ff-only`, `rev-list`, `symbolic-ref` |

## Scope

- **Affected Files:**
  - `core/hooks/session_banner.py` (MODIFY, ca. +110/-45 LoC): Kern `sync_folder`, `SyncResult`, Standardzweig-Erkennung, Hinweistext; `main_folder_sync` wird dünner Aufruf des Kerns
  - `core/hooks/session_singleton_guard.py` (MODIFY, ca. +25/-60 LoC): `_do_sync_main` ruft den Kern, löst Worktree auf den Hauptordner auf
  - `core/hooks/post_bash.py` (MODIFY, ca. +45 LoC): Auslöser `git push` / `gh pr merge`, vor dem `framework_disabled`-Ausstieg
  - `scripts/ship.py` (MODIFY, ca. +25 LoC): Schalter prüfen, `sync-main` per Unterprozess mit Zeitgrenze
  - `config.yaml` (MODIFY, +4 LoC): Abschnitt `main_folder` mit `auto_sync: true`
  - `core/hooks/config_loader.py` (MODIFY, ca. +4 LoC): `main_folder` in `PLUGIN_CONFIG_KEYS` und in `get_default_config`
  - `tests/test_main_folder_sync_1069.py` (CREATE)
  - `tests/test_sync_main_169.py` (MODIFY): `test_sync_aborts_in_worktree` kehrt sich um (echtes `git worktree add`)
  - `tests/test_banner_behind_origin_185.py` (MODIFY nur falls ein Import oder eine Hilfsfunktion umbenannt wird)
  - `docs/bedienung.md` (MODIFY): Abschnitte Worktree-Pflicht und Einstellungen, Hinweis auf nicht erfasste Wege
  - `docs/architektur.md` (MODIFY): Zeilen 416-420 (`sync-main` nur im Hauptordner entfällt), Zeile 381 (Banner nutzt den Kern)
  - `CHANGELOG.md`, `.claude-plugin/plugin.json`, `README.md`, `CLAUDE.md`, `skills/*/SKILL.md`, `.claude/commands/*.md` (MODIFY): Versionsbump auf 4.53.0 (Stempel steht heute überall auf 4.52.2)
- **Estimated Changes:** ca. 15 Dateien, App-Code ca. +210/-105 LoC, dazu Tests und Doku

## Implementation Details

**Kern.** `session_banner.sync_folder(folder, *, fetch_timeout, deadline, default_branch_only)` liefert ein `SyncResult` mit Status `aktuell`, `nachgezogen` (mit Anzahl N), `lokal_voraus`, `nicht_nachgezogen` (mit Grund in Alltagssprache) oder `nicht_messbar` (offline, Fetch gescheitert, kein Upstream, git nicht lesbar). Er wirft nie. Ablauf: Fetch mit Zeitgrenze, Rückstand zählen, Ausschlussgründe prüfen, `git merge --ff-only`. Die Regeln stehen nur hier; `_do_sync_main` behält keine eigenen Prüfungen mehr.

**Ausschlussgründe (je einer, dann bleibt alles unverändert):** offene Änderungen an versionierten Dateien, laufender Merge oder Rebase (`MERGE_HEAD`, `rebase-merge`, `rebase-apply`), eigene Commits (HEAD ist kein Vorfahr des Upstreams), Hauptordner steht auf einem anderen Zweig als dem Standardzweig oder ist detached, Fast-Forward scheitert (zum Beispiel `index.lock` bei gleichzeitigem Nachziehen; dann wird der Rückstand neu gemessen, 0 gilt als erledigt), Zeitbudget erschöpft.

**Standardzweig** ist der Zweig hinter `refs/remotes/origin/HEAD` (`symbolic-ref -q`), ersatzweise `main`, dann `master`. Hauptordner = erster Eintrag von `git worktree list --porcelain` (wie `_main_checkout`), nicht ein Pfadmuster. Der Parameter `default_branch_only` ist für Auslöser aus einem Worktree an: der Hauptordner wird nur nachgezogen, wenn er auf dem Standardzweig steht. Banner und `sync-main` aus dem Hauptordner behalten das heutige Verhalten (Upstream des ausgecheckten Zweigs), damit die bestehenden Tests unverändert gelten.

**Aufrufer und Auslöser:**

- *Banner* (Sitzungsstart im Hauptordner): ruft den Kern, Schalter `session_banner.behind_check`, Ausgabe und Verhalten unverändert; im Worktree schweigt er weiter (#399).
- *`sync-main`*: löst einen Worktree über `git worktree list` auf den zugehörigen Hauptordner auf und ruft den Kern mit `default_branch_only` an; aus dem Hauptordner selbst wie heute. Exit-Codes wie heute: 0 bei aktuell, nachgezogen und lokal voraus; 1 bei jedem Abbruch (auch Fetch gescheitert) mit Meldung auf stdout. Der Schalter `main_folder.auto_sync` gilt hier nicht, weil der Befehl bewusst getippt wird. `_is_sync_main_command` bleibt die einzige Bash-Ausnahme im Hauptordner; freie Git-Befehle dort bleiben gesperrt.
- *`post_bash`*: nur aus einem Worktree und nur wenn `main_folder.auto_sync` nicht `false` ist. `git push` löst aus, wenn der Befehl `git push` enthält, der Push erfolgreich war und das Ziel der Standardzweig ist (belegt durch `-> <zweig>` in stdout oder stderr, ersatzweise durch den Refspec im Befehl, etwa bei `-q`; `_extract_stdout` liest nur stdout, der Auslöser muss auch das Fehlerfeld und stderr der Antwort lesen). `gh pr merge` löst immer aus, auch bei PostToolUseFailure (Annahme, nicht nachgestellt: der Befehl kann den PR übernehmen und danach mit Fehler enden, weil `main` im Hauptordner ausgecheckt ist); ist nichts übernommen, ist der Rückstand 0 und das Ergebnis stumm. Push auf einen Arbeitszweig bleibt stumm. Ein Hinweis erscheint nur, wenn der Standardzweig im Hauptordner wirklich zurückliegt und nicht nachgezogen wurde; er geht als `additionalContext` an Claude und nennt den Grund ohne Git-Vokabular. Treffen mehrere Hinweise in einem Lauf zusammen (Unter-Issue, Kontextgröße, Hauptordner), gibt `post_bash` sie als EIN JSON-Objekt mit verbundenem `additionalContext` aus, nicht als mehrere Zeilen. Jeder Fehler wird geschluckt, der Exit-Code bleibt 0. Zeitbudget insgesamt ca. 12 s (Hook-Timeout 30 s).
- *`scripts/ship.py`*: ein Hintergrundlauf meldet sein Ende nicht an `post_bash` (dort sieht der Hook nur `python3 ship.py`), also zieht `ship.py` nach erfolgreichem `merge_pr` selbst nach, direkt vor `start_plugin_refresh`. Weil der Weg über den Unterprozess `sync-main` geht und dieser den Schalter bewusst nicht kennt, prüft `ship.py` den Schalter selbst vor dem Aufruf (`config_loader.load_config()["main_folder"]["auto_sync"]`, bei jedem Fehler gilt "an"). Der Unterprozess läuft mit Zeitgrenze (20 s) und stdin auf DEVNULL; `ship.py` fängt die Ausgabe ab und gibt nur bei einem Ausschlussgrund einen Hinweis in Alltagssprache auf stderr aus (Offline bleibt stumm). Fehler, Timeout und Exit 1 ändern den Exit-Code von `ship.py` nicht. Den Pfad zum Guard sucht `ship.py` wie `start_plugin_refresh` neben sich (`../core/hooks/`), ersatzweise unter `.claude/hooks/`; fehlt er, bleibt es stumm.

**Offline.** Scheitert der Fetch, ist das Ergebnis `nicht_messbar`: Automatismus (post_bash, ship.py) und Banner schweigen, `sync-main` meldet den Fehlschlag mit Exit 1.

**Schalter.** `main_folder.auto_sync` in `config.yaml` (Vorgabe `true`), Default in `get_default_config`, Abschnitt in `PLUGIN_CONFIG_KEYS`. Nur das Literal `false` schaltet ab. Er gilt für den Automatismus (`post_bash`, `ship.py`), nicht für `sync-main`; `session_banner.behind_check` steuert weiter nur den Sitzungsstart.

## Expected Behavior

- **Input:** Eine Sitzung in einem Worktree führt `git push` auf den Standardzweig, `gh pr merge` oder `ship.py --merge` aus; der Hauptordner steht sauber auf dem Standardzweig und liegt hinter origin. Oder der PO tippt `session_singleton_guard.py sync-main` im Worktree.
- **Output:** Der Hauptordner steht auf dem Stand von origin; es ist keine Meldung nötig. Kann nicht nachgezogen werden, bleibt der Hauptordner unverändert und Claude bekommt einen Hinweis mit Grund.
- **Side effects:** Fetch und `git merge --ff-only` im Hauptordner (schreibend, nur Fast-Forward, nie bei offenen Änderungen). Kein Reset, kein Checkout, kein Stash, kein Rebase.

## Known Limitations

- Die Entscheidung aus #169, dass `sync-main` nur im Hauptordner läuft, entfällt. Der Grundsatz aus #399, dass der Banner im Worktree schweigt, bleibt. Freie Git-Befehle auf den Hauptordner bleiben gesperrt, der Weg läuft nur über das Skript.
- Nicht erfasst: `gh pr merge --auto` und Übernahmen im Browser; der nächste Auslöser oder der nächste Sitzungsstart holt sie nach. `docs/bedienung.md` nennt das.
- Sitzungsstart und `sync-main` direkt im Hauptordner ziehen wie heute auch einen anderen ausgecheckten Zweig auf dessen eigenen Remote-Stand nach; die Beschränkung auf den Standardzweig gilt für alle Wege aus einem Worktree.
- Steht der Hauptordner auf einem anderen Zweig, bleibt er unverändert; der lokale Standardzweig wird nicht ohne Checkout fortgeschrieben.
- Versionierte `__pycache__/*.pyc` im Framework-Repo (17 Dateien im Index trotz `.gitignore`) zählen als offene Änderungen und verhindern dort das Nachziehen dauerhaft; das behebt #980.
- Unter `.claude/scripts/ship.py` in Konsumenten-Projekten ist der Guard nur über `.claude/hooks/` erreichbar; fehlt er dort, zieht `ship.py` nicht nach.
- Gleichzeitiges Nachziehen aus zwei Worktrees: der Verlierer misst neu; Rückstand 0 gilt als erledigt, sonst bleibt es beim Hinweis.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] In einem Wegwerf-Repo mit echtem Worktree zieht ein `git push` auf den Standardzweig aus dem Worktree den sauberen Hauptordner nach, und `sync-main` aus dem Worktree wirkt auf denselben Hauptordner
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün, insbesondere #169, #185, #399, #403)

## Acceptance Criteria

- **AC-1:** Given ein echter Worktree, der Hauptordner steht sauber auf dem Standardzweig und liegt 1 Commit hinter origin / When `post_bash` die Meldung eines erfolgreichen `git push origin main` aus dem Worktree erhält (Ziel `-> main` in stderr) / Then steht der Hauptordner auf dem Stand von origin, der Exit-Code ist 0 und es gibt keinen Hinweis
  - Test: `tests/test_main_folder_sync_1069.py::test_git_push_to_default_branch_pulls_main_folder`
- **AC-2:** Given dieselbe Lage, der Push lief mit `-q` ohne Zielausgabe / When `post_bash` läuft / Then belegt der Refspec im Befehl das Ziel und der Hauptordner wird nachgezogen
  - Test: `tests/test_main_folder_sync_1069.py::test_quiet_push_target_taken_from_refspec`
- **AC-3:** Given dieselbe Lage / When `post_bash` ein Ereignis zu `gh pr merge` meldet, sowohl als PostToolUse als auch als PostToolUseFailure mit dem Fehlerfeld `error` / Then steht der Hauptordner auf dem Stand von origin, Exit 0
  - Test: `tests/test_main_folder_sync_1069.py::test_gh_pr_merge_pulls_on_success_and_on_failure_event`
- **AC-4:** Given `gh pr merge` wurde ausgeführt, aber nichts übernommen (Hauptordner nicht zurückliegend) / When `post_bash` läuft / Then bleibt der Hauptordner unverändert, es gibt keinen Hinweis, Exit 0
  - Test: `tests/test_main_folder_sync_1069.py::test_gh_pr_merge_without_change_is_silent`
- **AC-5:** Given ein Hintergrundlauf von `scripts/ship.py --merge` mit erfolgreichem Merge (gestubbtes `gh`, echtes Git) / When `ship.py` endet / Then steht der Hauptordner auf dem Stand von origin, der Nachzug lief vor `start_plugin_refresh` und der Exit-Code von `ship.py` ist unverändert 0
  - Test: `tests/test_main_folder_sync_1069.py::test_ship_pulls_main_folder_after_merge`
- **AC-6:** Given ungespeicherte Änderungen an einer versionierten Datei im Hauptordner / When ein Auslöser (`post_bash` nach `git push`) nachziehen will / Then bleibt der Hauptordner unverändert, Claude bekommt einen Hinweis mit Grund in Alltagssprache, Exit 0
  - Test: `tests/test_main_folder_sync_1069.py::test_blocked_by_uncommitted_changes_notes_reason`
- **AC-7:** Given im Hauptordner läuft ein Merge oder Rebase (Marker `MERGE_HEAD`, `rebase-merge`, `rebase-apply`, je ein Fall) / When ein Auslöser nachziehen will / Then bleibt der Hauptordner unverändert, Hinweis mit Grund, Exit 0
  - Test: `tests/test_main_folder_sync_1069.py::test_blocked_by_running_merge_or_rebase` (parametrisiert: `merge`, `rebase_merge`, `rebase_apply`)
- **AC-8:** Given der Hauptordner hat eigene Commits, die origin nicht kennt / When ein Auslöser nachziehen will / Then bleibt der Hauptordner unverändert, Hinweis mit Grund, Exit 0
  - Test: `tests/test_main_folder_sync_1069.py::test_blocked_by_own_commits`
- **AC-9:** Given der Hauptordner steht auf einem anderen Zweig als dem Standardzweig, auch detached (je ein Fall) / When ein Auslöser aus dem Worktree nachziehen will / Then bleibt der Hauptordner unverändert, Hinweis mit Grund, Exit 0
  - Test: `tests/test_main_folder_sync_1069.py::test_blocked_when_main_folder_on_other_branch_or_detached` (parametrisiert: `other_branch`, `detached`)
- **AC-10:** Given ein Push aus dem Worktree auf einen Arbeitszweig (nicht Standardzweig) / When `post_bash` läuft / Then gibt es weder Nachziehen noch Hinweis noch Fetch, Exit 0
  - Test: `tests/test_main_folder_sync_1069.py::test_push_to_work_branch_is_silent`
- **AC-11:** Given kein Netz (Fetch scheitert) / When `post_bash` nach `git push` auf den Standardzweig und `ship.py` nach dem Merge nachziehen wollen / Then bleibt alles stumm und unverändert, Exit-Codes unverändert; derselbe Fall über `sync-main` endet mit Exit 1 und Meldung
  - Test: `tests/test_main_folder_sync_1069.py::test_offline_is_silent_for_automatic_and_exit_1_for_sync_main`
- **AC-12:** Given ein echter Worktree und ein sauberer, zurückliegender Hauptordner / When `session_singleton_guard.py sync-main` im Worktree läuft / Then wirkt es auf den zugehörigen Hauptordner, meldet "nachgezogen" und endet mit Exit 0 (aktuell und lokal voraus ebenfalls Exit 0); der Test `test_sync_aborts_in_worktree` in `tests/test_sync_main_169.py` ist entsprechend umgekehrt
  - Test: `tests/test_main_folder_sync_1069.py::test_sync_main_from_worktree_acts_on_main_folder`
- **AC-13:** Given eine Sitzung im Hauptordner / When der Guard andere Bash-Befehle auf den Hauptordner prüft (freies `git pull`, `git -C <hauptordner> merge`, `sync-main` mit Zusatz-Argument) / Then bleiben sie gesperrt, nur der exakte `sync-main`-Aufruf wird durchgelassen
  - Test: `tests/test_main_folder_sync_1069.py::test_other_git_commands_on_main_folder_stay_blocked`
- **AC-14:** Given `main_folder.auto_sync: false` in der Projekt-Config / When `post_bash` nach `git push` auf den Standardzweig läuft und `ship.py` nach dem Merge endet / Then wird nichts nachgezogen (kein Fetch, kein Unterprozess); `sync-main` von Hand zieht trotzdem nach; ohne den Schlüssel ist der Automatismus an
  - Test: `tests/test_main_folder_sync_1069.py::test_auto_sync_switch_off_disables_only_the_automatism`
- **AC-15:** Given zwei Worktrees ziehen gleichzeitig denselben Hauptordner nach (einer scheitert an `index.lock`) / When beide fertig sind / Then steht der Hauptordner auf dem Stand von origin, kein Prozess meldet einen Fehler an den Aufrufer, Exit 0
  - Test: `tests/test_main_folder_sync_1069.py::test_concurrent_sync_ends_consistent`
- **AC-16:** Given ein Fehler im Nachziehen (Ausnahme im Kern, Timeout) / When `post_bash` und `ship.py` laufen / Then bleibt der Exit-Code von `post_bash` 0 und der von `ship.py` unverändert
  - Test: `tests/test_main_folder_sync_1069.py::test_sync_failure_never_breaks_push_or_ship`
- **AC-17:** Given `framework.enabled: false` / When `post_bash` nach `git push` auf den Standardzweig läuft / Then zieht es trotzdem nach (die Worktree-Pflicht gilt weiter)
  - Test: `tests/test_main_folder_sync_1069.py::test_sync_runs_even_when_framework_disabled`
- **AC-18:** Given Sitzungsstart im Hauptordner und in einem Worktree / When der Banner läuft / Then ist sein Verhalten wie vor der Änderung: im Hauptordner nachziehen oder Hinweis nach `session_banner.behind_check`, im Worktree still; `main_folder.auto_sync` hat darauf keinen Einfluss
  - Test: `tests/test_banner_behind_origin_185.py::test_behind_sauber_wird_nachgezogen_ohne_git_vokabular`
- **AC-19:** Given ein Befehl löst in `post_bash` sowohl den Hinweis zur Kontextgröße als auch den Hinweis zum nicht nachgezogenen Hauptordner aus / When der Hook endet / Then ist seine Ausgabe genau ein gültiges JSON-Objekt, dessen `additionalContext` beide Hinweise enthält
  - Test: `tests/test_main_folder_sync_1069.py::test_multiple_notes_are_one_json_object`

> Die Test-Zuordnung wird **bei der Spec-Erstellung** eingetragen, nicht nachträglich:
> Nach der Freigabe ist diese Datei eingefroren (#230) — jede Änderung verschiebt den
> PO-Briefing-Hash und blockt den Workflow-Abschluss. Stimmt der Testname später nicht
> mehr, gehört die Korrektur in die TDD-RED-Artefakte (`workflow.py add-artifact`),
> nicht in diese Datei.

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), Wegwerf-Repos mit echtem `git worktree add` und lokalem "origin" im Stil der Fixture `clones` aus `tests/test_sync_main_169.py`; `gh` wird gestubbt, Git ist echt:

- `pytest tests/test_main_folder_sync_1069.py`
- Regression: `pytest tests/test_sync_main_169.py tests/test_banner_behind_origin_185.py` sowie die Tests zu `post_bash` (#403) und `ship.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Keine ADR-Datei. Die Entscheidung aus #169 (`sync-main` nur im Hauptordner) wird hier ausdrücklich gekippt und in dieser Spec, in `docs/architektur.md` und im CHANGELOG festgehalten. Der Grundsatz aus #399 (Banner schweigt im Worktree) und die Sperre freier Git-Befehle im Hauptordner bleiben. Verworfen wurden ein neues Modul `main_sync.py` (verschiebt rund 190 Zeilen samt Tests, sprengt die Grenze von 250 Zeilen) und die Variante "nur `sync-main` freigeben" (erfüllt den Automatismus nicht).

## Changelog

- 2026-12-17: Initial spec created
