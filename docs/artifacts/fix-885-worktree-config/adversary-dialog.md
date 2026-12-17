# Adversary Dialog — fix-885-worktree-config
Spec: docs/specs/fix-885-worktree-config.md
Datum: 2026-12-17 07:56

## Checkliste
- [x] **Input:** Hook läuft in einer Worktree-Sitzung; Haupt-Ordner auf altem Stand, `origin/HEAD` enthält die neuere Config.
- [x] **Output:** `load_config()` enthält die Werte des gemergten Stands (z. B. `qa_gate.test_command`); `trusted_config()` und `evidence_gate` sehen dieselben Werte.
- [x] **Side effects:** Nur lesende git-Aufrufe im Haupt-Ordner. Keine Schreibzugriffe, kein Netz.
- [x] **AC-1:** Given ein echter Worktree, der Haupt-Ordner auf altem Stand ohne `qa_gate.test_command`, `origin/HEAD` mit gemergtem Wert / When `load_config()` im Worktree läuft / Then enthält `qa_gate.test_command` den gemergten Wert
- [x] **AC-2:** Given im Haupt-Ordner fehlt jede Config-Datei, `origin/HEAD` enthält eine / When `load_config()` im Worktree läuft / Then gilt der Inhalt aus origin
- [x] **AC-3:** Given die Config ist nur im Zweig des Worktrees geändert (z. B. `max_loc_delta` angehoben), nicht gemergt / When `load_config()` im Worktree läuft / Then gilt der alte Wert, #153 bleibt gültig
- [x] **AC-4:** Given kein `origin/HEAD` / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner
- [x] **AC-5:** Given ein git-Fehler oder Timeout (git nicht aufrufbar, Zeitgrenze 2 s) / When `load_config()` im Worktree läuft / Then Rückfall auf den Haupt-Ordner ohne Ausnahme
- [x] **AC-6:** Given `origin/HEAD` enthält keine Config-Datei / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner
- [x] **AC-7:** Given eine eigene Änderung der Config im Haupt-Ordner (uncommittet, untracked oder committet, aber nicht gemergt) / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner (je ein Fall)
- [x] **AC-8:** Given eine Sitzung im Haupt-Ordner / When `load_config()` läuft / Then ist das Ergebnis unverändert und es erfolgt kein git-Aufruf
- [x] **AC-9:** Given `settings.local.json` im Haupt-Ordner mit abweichendem Wert / When `load_config()` im Worktree läuft / Then kommt sie weiter aus dem Haupt-Ordner und hat Vorrang vor dem gemergten Stand
- [x] **AC-10:** Given gemergtes `autonomy.mode` in origin, Haupt-Ordner veraltet / When `workflow.trusted_config()` und `evidence_gate` die Config lesen / Then sehen beide denselben gemergten Stand wie `load_config()`
- [x] **AC-11:** Given `deploy.autonomous` in verschiedenen Konstellationen (#707: gemergt true, Haupt-Ordner geändert, kein origin/HEAD) / When `deploy_autonomous()` läuft / Then Ergebnis wie vor der Änderung
- [x] **AC-12:** Given eine Worktree-Sitzung / When `config_source_note()` aufgerufen wird / Then nennt sie die tatsächliche Quelle (gemergter Stand origin/HEAD oder Haupt-Ordner-Pfad bei Rückfall)
- [x] **AC-13:** Given das Projekt liegt in einem Unterordner des Repos / When `load_config()` im Worktree läuft / Then wird die Config über `ref:./pfad` aus origin gelesen
- [x] **AC-14:** Given in origin liegt eine `config.yaml` ohne Plugin-Schlüssel / When `load_config()` im Worktree läuft / Then wird sie wie bisher übergangen (#372)
- [x] **AC-15:** Given der Zweig setzt `secrets_guard.sensitive_patterns` ohne die Grundmuster / When `secrets_guard_patterns()` läuft / Then bleiben die eingebauten Grundmuster enthalten (#292)
- [x] **AC-16:** Given `GIT_DIR` und `GIT_WORK_TREE` zeigen auf ein fremdes Repo / When `load_config()` im Worktree läuft / Then lenken sie nicht um, es gilt der Stand des richtigen Repos

## Dialog

### Runde 1
**Adversary:** Alle 19 Punkte nach der Nachbesserung neu belegen. Gezielte Tests: test_worktree_config_885 und test_loc_gate_config_source_153 36 passed; betroffene Testdateien (load_config, #292, #372, #707, trusted_config, evidence_gate) 597 passed; 0 failed. Kein Gesamtlauf (Auftrag: nur gezielt).
**Implementierer:** nicht beteiligt (Kontext-Isolation). Belege aus Code, Tests und Wegwerf-Repos:

Confirmation:
  AC: Input
  Code reference: core/hooks/config_loader.py:614
  Evidence: Gemergter Zweig nur in echter Worktree-Sitzung; tests/test_worktree_config_885.py::test_stale_main_folder_uses_merged_value.
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/config_loader.py:657
  Evidence: Symlink-Fall (F001) behoben, trusted_config und evidence_gate lesen dieselbe Funktion; test_trusted_config_and_evidence_gate_share_source, test_symlinked_config_falls_back_to_main_folder.
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/config_loader.py:586
  Evidence: --no-optional-locks; Wegwerf-Repo: kein Eintrag unter main/.git nach load_config veraendert (mtime, Groesse); test_main_folder_index_is_not_written.
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/config_loader.py:657
  Evidence: test_stale_main_folder_uses_merged_value; qa_gate --run: HEAD-Hooks exit 1 ohne Testbefehl, neue Hooks exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/config_loader.py:420
  Evidence: test_config_missing_in_main_folder_origin_wins.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/config_loader.py:618
  Evidence: Nur Refs unter refs/remotes/origin/; test_branch_only_change_has_no_effect, test_origin_head_must_point_to_origin.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/config_loader.py:618
  Evidence: Leere Ref ergibt None; test_fallback_without_origin_head.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/config_loader.py:586
  Evidence: Zeitgrenze min(2 s, Restbudget), except ergibt None; test_fallback_on_git_error_or_timeout, test_total_git_time_budget.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/config_loader.py:662
  Evidence: Kein Kandidat ergibt (None, None); test_fallback_when_origin_has_no_config.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/config_loader.py:627
  Evidence: status mit --ignored plus diff; test_fallback_on_own_change_in_main_folder (3 Faelle), test_ignored_own_config_in_main_folder_falls_back; ignorierter Ordner .claude/ mit eigener Config: 33.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/config_loader.py:614
  Evidence: Rueckkehr vor jedem git-Aufruf; test_main_folder_session_unchanged_no_git_call.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/config_loader.py:436
  Evidence: test_local_overrides_stay_in_main_folder_and_win.
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/workflow.py:2757
  Evidence: test_trusted_config_and_evidence_gate_share_source.
  Status: CONFIRMED

Confirmation:
  AC: AC-10 (evidence_gate)
  Code reference: core/hooks/evidence_gate.py:44
  Evidence: Liest denselben Text wie load_config.
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/workflow.py:6372
  Evidence: test_deploy_autonomous_behaviour_unchanged (4 Faelle), test_deploy_autonomous_from_origin_without_main_config.
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/config_loader.py:382
  Evidence: test_config_source_note_names_actual_source.
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/config_loader.py:657
  Evidence: test_project_in_subfolder_of_repo; ls-tree liefert im Unterordner relative Pfade.
  Status: CONFIRMED

Confirmation:
  AC: AC-14
  Code reference: core/hooks/config_loader.py:660
  Evidence: test_app_config_without_plugin_keys_is_skipped. Randfall F008.
  Status: CONFIRMED

Confirmation:
  AC: AC-15
  Code reference: core/hooks/config_loader.py:482
  Evidence: test_secrets_guard_floor_remains.
  Status: CONFIRMED

Confirmation:
  AC: AC-16
  Code reference: core/hooks/config_loader.py:585
  Evidence: test_inherited_git_env_does_not_redirect.
  Status: CONFIRMED

### Runde 2
**Adversary:** F001-F007 nachpruefen und Regressionen der Nachbesserung suchen: .claude als Symlink (untracked, ignoriert, eingecheckt), ignoriertes .claude/ mit 20000 Dateien (--ignored), ignorierte und eigene Plugin-config.yaml, Index und .git unveraendert, Unterordner, symlinkte App-config.yaml.
**Implementierer:** nicht beteiligt. Ergebnisse:

Status der Befunde aus Runde 1 (adversary-dialog-runde1.md):
- F001 behoben (Dateimodus per ls-tree, Rueckfall).
- F002 behoben (--no-optional-locks).
- F003 behoben (--ignored).
- F004 behoben (3 s Gesamtbudget, ls-tree; hoechstens 5 Aufrufe laut test_few_git_calls).
- F005 behoben fuer den gemeldeten Weg (Ziel muss unter refs/remotes/origin/ liegen). Absichtliches update-ref bleibt moeglich (#734).
- F006 behoben (App-config.yaml zaehlt nicht; eigene Plugin-config.yaml loest weiter den Rueckfall aus).
- F007 als gewollt (AC-2) durch Test festgehalten.

Regressionsproben ohne Befund: ignoriertes .claude/ mit 20000 Dateien ohne Config (Wert gemergt, 28 ms); .claude-Symlink untracked oder ignoriert (Wert gemergt); eingecheckter Symlink .claude -> meta (Rueckfall, 70); ignorierte App-config.yaml (Wert gemergt).

Finding:
  ID: F008
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/config_loader.py:655
  Description: Der Symlink-Rueckfall greift vor der Plugin-Pruefung. Eine eingecheckte App-config.yaml als Symlink schaltet den gemergten Stand ab, wenn die Plugin-Config nur in einem nachrangigen Kandidaten liegt (.claude/config.yaml, .openspec.yaml).
  Spec requirement: AC-14 / #372 - config.yaml ohne Plugin-Schluessel wird uebergangen.
  Evidence: Wegwerf-Repo, config.yaml -> app.yaml und .openspec.yaml mit neuem qa_gate in origin: test_command im Worktree None.
  Remediation: Optional. Rueckfall ist die sichere Seite (Verhalten wie vor der Aenderung), sehr seltene Konstellation.

Hinweis ohne Befund-Nummer: In einem Partial Clone kann git show einen fehlenden Blob nachladen (Netz); nicht nachgestellt.

Punktstand: 19/19 belegt.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Offen nur F008 (LOW, nicht blockierend). Tests gezielt: 633 passed, 0 failed, 0 uebersprungen (36 + 597).

## Geprüfte Dateien

- sha256:6e01b78a2bbdf9cfacaed0b1f0517b029f09cbd42325bc159c2677a44a0a083b  core/hooks/config_loader.py
- sha256:0e3e63651ed7befe0e1b53dbb84aa6fda653bebc77710b9f975cfe2efcddec94  core/hooks/evidence_gate.py
- sha256:fa45b8c72a04b3fd1edd40e17a6ed5b3bd14ef5473da5fdcbd1b7d34ff63a597  core/hooks/workflow.py

## Prüfbasis

- base: 6762ae195727d827c54e36b7e3eb233b77b3b29f
- blob:89e417ee595ff6bd99e85160944239af999ae146  core/hooks/config_loader.py
- blob:aa3a629892f08f8f5a93e0df810153db51185518  core/hooks/evidence_gate.py
- blob:2058ca28fd9c7188342d4173eeae39257e023c1a  core/hooks/workflow.py
- fp:cae5aed9e5c19244f0518863ce862020fea45c5897d4b6fc39be179f73ced672  core/hooks/config_loader.py
- fp:89311c3bbba02ffcacf5648e9d2e3f51cb8e877b6bbba1fd11ea155c519bd346  core/hooks/evidence_gate.py
- fp:a4826c283ed2727592c8038acfdf8989342b06a151cb8017f2169d507e033eac  core/hooks/workflow.py
