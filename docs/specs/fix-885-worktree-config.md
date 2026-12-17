---
entity_id: fix-885-worktree-config
type: bugfix
created: 2026-12-17
updated: 2026-12-17
status: draft
version: "1.0"
workflow: fix-885-worktree-config
tags: [config, worktree, gates, "#885", "#1060"]
---

# Worktree-Sitzungen lesen Projekt-Einstellungen aus dem gemergten Stand (#885)

## Approval

- [ ] Approved

## Purpose

In einer Worktree-Sitzung liest `load_config()` die Projekt-Config aus dem Haupt-Ordner. Hinkt der auf altem Stand hinterher, fehlen bereits gemergte Einstellungen (z. B. `qa_gate.test_command`), und `qa_gate.py --run` meldet "Kein Testbefehl konfiguriert". Künftig gilt in Worktree-Sitzungen der gemergte Stand (`refs/remotes/origin/HEAD`), mit Rückfall auf den Haupt-Ordner. Damit bleibt #153 gültig: ein Zweig kann seine eigenen Grenzen nicht ohne Merge lockern (Epic #1060, Schritt 1).

## Source

- **File:** `core/hooks/config_loader.py`
- **Identifier:** `load_config`, `config_source_note`, `_worktree_secrets_section`, neue gemeinsame Funktion für den gemergten Config-Stand (Arbeitsname `merged_config_text`)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `config_loader._is_genuine_worktree_of` | function | Erkennt echte Worktree-Sitzungen (nicht jede `.git`-Datei) |
| `config_loader._find_config_file` / `CONFIG_NAMES` | function | Kandidaten und Reihenfolge der Config-Dateien, `config.yaml`-Regel (#372) |
| `config_loader.load_local_overrides` | function | `settings.local.json` bleibt aus dem Haupt-Ordner |
| `config_loader.secrets_guard_patterns` | function | Grundmuster als Untergrenze (#292) |
| `workflow._merged_deploy_autonomous` / `_git_out` | function | Vorbild (#707); nutzt künftig die gemeinsame Funktion |
| `workflow.trusted_config` | function | Autonomie-Quelle, muss dieselbe Quelle lesen |
| `evidence_gate._raw_config_mentions_gate` | function | Muss denselben Text prüfen wie `load_config` |
| `hook_utils.find_worktree_root` | function | Worktree-Wurzel der Sitzung |
| `git` (CLI, lesend) | extern | `status --porcelain`, `diff origin/HEAD...HEAD`, `show ref:./pfad` |
| `tests/test_loc_gate_config_source_153.py` | test | Stilvorlage und Regressionsschutz für #153 |

## Scope

- **Affected Files:**
  - `core/hooks/config_loader.py` (MODIFY, ca. 90 LoC): gemeinsame Funktion, `load_config`, `config_source_note`, `_worktree_secrets_section`
  - `core/hooks/workflow.py` (MODIFY, ca. 40 LoC): `trusted_config`, `_merged_deploy_autonomous`
  - `core/hooks/evidence_gate.py` (MODIFY, ca. 10 LoC): `_raw_config_mentions_gate`
  - `tests/test_worktree_config_885.py` (CREATE)
  - `CHANGELOG.md` (MODIFY), `.claude-plugin/plugin.json` (MODIFY): Versionsbump
- **Estimated Changes:** ca. 140 LoC App-Code, dazu Tests

## Implementation Details

Eine gemeinsame Funktion in `config_loader.py` liefert für eine Worktree-Sitzung den gemergten Config-Text oder `None` (= Rückfall auf den Haupt-Ordner). Alle Leser (`load_config`, `trusted_config`, `_merged_deploy_autonomous`, `evidence_gate`, `config_source_note`, `_worktree_secrets_section`) nutzen sie, damit nirgends zwei Quellen entstehen.

Die Projektwurzel ist ein Parameter: `trusted_config` nutzt weiter `hook_utils.find_project_root()` (F008, keine Unterordner-Config), alle anderen Leser `config_loader.find_project_root()`. Jeder Aufrufer behält bei Rückfall seine bisherige Wurzel; der Cache gilt je Wurzel.

Ablauf der Funktion:

1. Nur in echten Worktree-Sitzungen (`_is_genuine_worktree_of`). In einer Sitzung im Haupt-Ordner: sofort `None`, kein git-Aufruf.
2. Git-Umgebung bereinigen: `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE` u. ä. werden aus der Umgebung des Unterprozesses entfernt. Alle git-Aufrufe laufen mit `-C <Haupt-Ordner>`, Zeitgrenze je Aufruf höchstens 2 s, `stdin` auf `DEVNULL`. Jede Ausnahme (Fehler, Timeout) führt zu `None`, nie zu einem Absturz.
3. Ref ist der volle Name `refs/remotes/origin/HEAD` (per `symbolic-ref -q`). Fehlt er: `None`.
4. Kandidaten der Config-Dateien nach `CONFIG_NAMES` (Root und `.claude/`). Für jeden Kandidaten wird der Pfad relativ zum Projektordner als `ref:./pfad` gelesen (`git show`), damit ein Projekt im Unterordner des Repos funktioniert. Der erste Kandidat mit Text gewinnt; eine Root-`config.yaml` ohne Plugin-Schlüssel wird am origin-Text geprüft und wie bisher übergangen (#372). Existiert in origin kein Kandidat: `None`.
5. Eigene Änderung im Haupt-Ordner an einem Config-Kandidaten führt zum Rückfall (`None`): `git status --porcelain` zeigt uncommittet oder untracked, oder `git diff origin/HEAD...HEAD -- <Kandidaten>` ist nicht leer (committet, aber nicht gemergt). Kein `git diff --merge-base` (braucht git 2.30).
6. `load_config` nimmt den Text aus der Funktion statt der Datei des Haupt-Ordners, mergt ihn auf die Defaults und legt wie bisher `settings.local.json` aus dem Haupt-Ordner darüber (diese Datei hat Vorrang und fehlt im Worktree meist).
7. `trusted_config` liest dasselbe YAML (weiterhin ohne Defaults und ohne Local-Overrides). `_merged_deploy_autonomous` ersetzt seine eigenen git-Aufrufe durch die gemeinsame Funktion, Ergebnis unverändert (#707); neu fällt es auch bei committeter, nicht gemergter Config-Änderung im Haupt-Ordner auf diesen zurück, wie alle anderen Leser. `evidence_gate._raw_config_mentions_gate` prüft denselben Text wie `load_config`.
8. `config_source_note()` nennt die tatsächliche Quelle ("gemergter Stand (origin/HEAD)" oder Haupt-Ordner-Pfad). Der Hinweis auf eine abweichende Worktree-Datei bleibt, gilt weiter als "nicht wirksam bis zum Merge".
9. `_worktree_secrets_section` vergleicht den Zweig-Abschnitt mit dem wirksamen Stand (gemergter Text bzw. Haupt-Ordner). Die eingebauten Grundmuster (`hook_utils.SECRETS_*`) bleiben Untergrenze (#292).

Bewusst nicht geändert: `hook_utils` (`worktree.required`), `edit_gate`/`protected_config_paths` (#473, Schreibschutz der Datei im Haupt-Ordner), `plugin_refresh`.

Laufzeit: gemessen ca. 10 ms je Hook (zwei git-Aufrufe), nur in Worktree-Sitzungen. Ergebnis wird je Prozess gecacht wie `load_config`.

## Expected Behavior

- **Input:** Hook läuft in einer Worktree-Sitzung; Haupt-Ordner auf altem Stand, `origin/HEAD` enthält die neuere Config.
- **Output:** `load_config()` enthält die Werte des gemergten Stands (z. B. `qa_gate.test_command`); `trusted_config()` und `evidence_gate` sehen dieselben Werte.
- **Side effects:** Nur lesende git-Aufrufe im Haupt-Ordner. Keine Schreibzugriffe, kein Netz.

## Known Limitations

- Eine nur im Zweig geänderte Config wirkt erst nach dem Merge (wie bisher, #153).
- `origin/HEAD` ist höchstens so aktuell wie der letzte `git fetch`; im Hook gibt es kein Netz. Die Quelle steht im Hinweis `config_source_note()`.
- Ist der Config-Stand des Haupt-Ordners auf einem nicht (oder nur per Squash) gemergten Zweig geändert, gilt weiter der Haupt-Ordner (Rückfall durch `diff origin/HEAD...HEAD`).
- `hook_utils` `worktree.required`, `edit_gate`-Schreibschutz und `plugin_refresh` sind bewusst unverändert.
- Je git-Aufruf höchstens 2 s, danach Rückfall auf den Haupt-Ordner; die Funktion stürzt nie ab.
- Gates sind Leitplanken gegen Versehen, keine Abwehr gegen Täuschung (#734).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] In einem Wegwerf-Repo mit altem Haupt-Ordner und gemergter Config liefert `load_config()["qa_gate"]["test_command"]` im Worktree den gemergten Wert, und `qa_gate.py --run` meldet nicht mehr "Kein Testbefehl konfiguriert"
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün, insbesondere #153, #292, #372, #707)

## Acceptance Criteria

- **AC-1:** Given ein echter Worktree, der Haupt-Ordner auf altem Stand ohne `qa_gate.test_command`, `origin/HEAD` mit gemergtem Wert / When `load_config()` im Worktree läuft / Then enthält `qa_gate.test_command` den gemergten Wert
  - Test: `tests/test_worktree_config_885.py::test_stale_main_folder_uses_merged_value`
- **AC-2:** Given im Haupt-Ordner fehlt jede Config-Datei, `origin/HEAD` enthält eine / When `load_config()` im Worktree läuft / Then gilt der Inhalt aus origin
  - Test: `tests/test_worktree_config_885.py::test_config_missing_in_main_folder_origin_wins`
- **AC-3:** Given die Config ist nur im Zweig des Worktrees geändert (z. B. `max_loc_delta` angehoben), nicht gemergt / When `load_config()` im Worktree läuft / Then gilt der alte Wert, #153 bleibt gültig
  - Test: `tests/test_worktree_config_885.py::test_branch_only_change_has_no_effect`
- **AC-4:** Given kein `origin/HEAD` / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner
  - Test: `tests/test_worktree_config_885.py::test_fallback_without_origin_head`
- **AC-5:** Given ein git-Fehler oder Timeout (git nicht aufrufbar, Zeitgrenze 2 s) / When `load_config()` im Worktree läuft / Then Rückfall auf den Haupt-Ordner ohne Ausnahme
  - Test: `tests/test_worktree_config_885.py::test_fallback_on_git_error_or_timeout`
- **AC-6:** Given `origin/HEAD` enthält keine Config-Datei / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner
  - Test: `tests/test_worktree_config_885.py::test_fallback_when_origin_has_no_config`
- **AC-7:** Given eine eigene Änderung der Config im Haupt-Ordner (uncommittet, untracked oder committet, aber nicht gemergt) / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner (je ein Fall)
  - Test: `tests/test_worktree_config_885.py::test_fallback_on_own_change_in_main_folder` (parametrisiert: `uncommitted`, `untracked`, `committed_not_merged`)
- **AC-8:** Given eine Sitzung im Haupt-Ordner / When `load_config()` läuft / Then ist das Ergebnis unverändert und es erfolgt kein git-Aufruf
  - Test: `tests/test_worktree_config_885.py::test_main_folder_session_unchanged_no_git_call`
- **AC-9:** Given `settings.local.json` im Haupt-Ordner mit abweichendem Wert / When `load_config()` im Worktree läuft / Then kommt sie weiter aus dem Haupt-Ordner und hat Vorrang vor dem gemergten Stand
  - Test: `tests/test_worktree_config_885.py::test_local_overrides_stay_in_main_folder_and_win`
- **AC-10:** Given gemergtes `autonomy.mode` in origin, Haupt-Ordner veraltet / When `workflow.trusted_config()` und `evidence_gate` die Config lesen / Then sehen beide denselben gemergten Stand wie `load_config()`
  - Test: `tests/test_worktree_config_885.py::test_trusted_config_and_evidence_gate_share_source`
- **AC-11:** Given `deploy.autonomous` in verschiedenen Konstellationen (#707: gemergt true, Haupt-Ordner geändert, kein origin/HEAD) / When `deploy_autonomous()` läuft / Then Ergebnis wie vor der Änderung
  - Test: `tests/test_worktree_config_885.py::test_deploy_autonomous_behaviour_unchanged`
- **AC-12:** Given eine Worktree-Sitzung / When `config_source_note()` aufgerufen wird / Then nennt sie die tatsächliche Quelle (gemergter Stand origin/HEAD oder Haupt-Ordner-Pfad bei Rückfall)
  - Test: `tests/test_worktree_config_885.py::test_config_source_note_names_actual_source`
- **AC-13:** Given das Projekt liegt in einem Unterordner des Repos / When `load_config()` im Worktree läuft / Then wird die Config über `ref:./pfad` aus origin gelesen
  - Test: `tests/test_worktree_config_885.py::test_project_in_subfolder_of_repo`
- **AC-14:** Given in origin liegt eine `config.yaml` ohne Plugin-Schlüssel / When `load_config()` im Worktree läuft / Then wird sie wie bisher übergangen (#372)
  - Test: `tests/test_worktree_config_885.py::test_app_config_without_plugin_keys_is_skipped`
- **AC-15:** Given der Zweig setzt `secrets_guard.sensitive_patterns` ohne die Grundmuster / When `secrets_guard_patterns()` läuft / Then bleiben die eingebauten Grundmuster enthalten (#292)
  - Test: `tests/test_worktree_config_885.py::test_secrets_guard_floor_remains`
- **AC-16:** Given `GIT_DIR` und `GIT_WORK_TREE` zeigen auf ein fremdes Repo / When `load_config()` im Worktree läuft / Then lenken sie nicht um, es gilt der Stand des richtigen Repos
  - Test: `tests/test_worktree_config_885.py::test_inherited_git_env_does_not_redirect`

> Die Test-Zuordnung wird **bei der Spec-Erstellung** eingetragen, nicht nachträglich:
> Nach der Freigabe ist diese Datei eingefroren (#230) — jede Änderung verschiebt den
> PO-Briefing-Hash und blockt den Workflow-Abschluss. Stimmt der Testname später nicht
> mehr, gehört die Korrektur in die TDD-RED-Artefakte (`workflow.py add-artifact`),
> nicht in diese Datei.

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden), Wegwerf-Repos mit echtem Worktree und lokalem "origin" im Stil von `tests/test_loc_gate_config_source_153.py`:

- `pytest tests/test_worktree_config_885.py`
- Regression: `pytest tests/test_loc_gate_config_source_153.py` sowie die vorhandenen Tests zu #292, #372 und #707

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung folgt der bestehenden Linie (#153, #707) und führt keine neue Grundsatzentscheidung ein. Verworfen wurde Variante A (Worktree-Datei zuerst): Sie würde #153 kippen, weil ein Zweig seine eigenen Grenzen ohne Merge lockern könnte, und verlangte, den Schreibschutz #473 auf die Worktree-Config auszuweiten. #153 bleibt gültig.

## Changelog

- 2026-12-17: Initial spec created
