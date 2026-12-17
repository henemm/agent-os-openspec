# Adversary Dialog — fix-885-ohne-origin-head
Spec: docs/specs/fix-885-ohne-origin-head.md
Datum: 2026-12-17 19:36

## Checkliste
- [x] **Input:** Hook läuft in einer Worktree-Sitzung; Haupt-Ordner auf altem Stand ohne `origin/HEAD`, `origin/main` oder `origin/master` enthält die neuere Config.
- [x] **Output:** `load_config()`, `trusted_config()`, `evidence_gate` und `deploy_autonomous()` sehen die Werte des gemergten Stands; die Quellenangabe nennt den genutzten Verweis.
- [x] **Side effects:** Nur lesende git-Aufrufe, kein Netz, keine Schreibzugriffe, fremde Repos werden nicht verändert.
- [x] **AC-1:** Given ein echter Worktree, Haupt-Ordner veraltet, `origin/HEAD` gelöscht, `origin/main` mit gemergtem `qa_gate.test_command` / When `load_config()` im Worktree läuft / Then gilt der gemergte Wert
- [x] **AC-2:** Given `origin/HEAD` fehlt und auf dem Server gibt es nur `master` / When `load_config()` im Worktree läuft / Then gilt der Stand von `origin/master`
- [x] **AC-3:** Given `origin/HEAD` fehlt, `origin/main` und `origin/master` existieren mit verschiedenen Werten / When `load_config()` im Worktree läuft / Then gewinnt `origin/main`
- [x] **AC-4:** Given `origin/HEAD` fehlt und weder `origin/main` noch `origin/master` existieren / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner ohne Ausnahme
- [x] **AC-5:** Given `origin/HEAD` fehlt und es gibt nur einen Verweis `origin/main/x` / When `load_config()` im Worktree läuft / Then wird er nicht als `origin/main` genommen, es gilt der Haupt-Ordner
- [x] **AC-6:** Given `origin/HEAD` zeigt auf `origin/develop`, `origin/main` hat einen abweichenden Wert / When `load_config()` im Worktree läuft / Then gilt der Stand von `origin/develop`
- [x] **AC-7:** Given `origin/HEAD` zeigt auf einen nicht vorhandenen Zweig / When `load_config()` im Worktree läuft / Then gilt der Stand von `origin/main`
- [x] **AC-8:** Given `origin/HEAD` ist vorhanden, aber nicht symbolisch / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner
- [x] **AC-9:** Given `origin/HEAD` zeigt auf einen lokalen Zweig mit selbst angehobenen Grenzen / When `load_config()` im Worktree läuft / Then gilt der Haupt-Ordner: Grenze unverändert und `qa_gate.test_command` leer, trotz vorhandenem `origin/main`
- [x] **AC-10:** Given `origin/HEAD` fehlt, der tatsächliche Hauptzweig heißt anders und ein alter `origin/main` existiert / When `load_config()` im Worktree läuft / Then gilt der Stand von `origin/main` (bekannte Grenze, bewusst festgehalten)
- [x] **AC-11:** Given `deploy.autonomous: true` ist gemergt und `origin/HEAD` fehlt / When `deploy_autonomous()` läuft / Then ist das Ergebnis wahr; bei geänderter oder committeter, nicht gemergter Config im Haupt-Ordner bleibt es falsch
- [x] **AC-12:** Given eine Worktree-Sitzung / When `config_source_note()` läuft / Then nennt sie mit `origin/HEAD` die Quelle wie bisher, ohne `origin/HEAD` den Stand `origin/main`, und ohne nutzbaren Verweis den Pfad im Haupt-Ordner
- [x] **AC-13:** Given `origin/HEAD` fehlt / When `load_config()` im Worktree läuft / Then erfolgen höchstens 5 git-Aufrufe und die gemeinsame Zeitgrenze von 3 s gilt weiter

## Dialog

### Runde 1
**Adversary:** Gesamtlauf (`qa_gate.py --run` lehnt ab: kein `qa_gate.test_command`; daher direkt `pytest tests/ -n 4`, Ausgabe test-run-output.txt): 78 failed, 7008 passed, 27 skipped. Vergleichslauf auf Basis 039779a6 (Klon im Scratchpad): 16 failed, 7059 passed, 27 skipped. 62 Fehlschläge sind neu (F001: 60, F002: 2), die 16 übrigen bestehen schon auf der Basis. Gezielt #153/#292/#372/#707/#885/#1069: 173 passed, 2 failed (beide #707).
**Implementierer:** nicht beteiligt (Kontexttrennung).

### Runde 2
**Adversary:** Wegwerf-Repos im Scratchpad: gepackte Verweise, Symref-Kette auf lokalen Zweig (Rückfall), HEAD ins Leere ausserhalb origin (origin/main), HEAD-Datei unlesbar (origin/main), HEAD nicht symbolisch mit fehlendem Objekt (Haupt-Ordner), gleichnamige lokale Zweige/Tags (Haupt-Ordner), `origin/HEAD/x` (ohne Wirkung), dreckiger Haupt-Ordner (dessen Wert), Zweig-Config (ohne Wirkung), Datei-Schnappschuss vor/nach (keine Änderung), 5 git-Aufrufe, `qa_gate.py --run` im Worktree ohne origin/HEAD (Exit 0, gemergter Befehl, keine Meldung "Kein Testbefehl"). Neu gefunden: F003. Gegenprobe zu F001: in der Kopie `sync_skills.py` ausgeführt, von 62 neuen Fehlschlägen bleiben 4 (2x F002, 2x Alias-Dateien unter `.claude/commands/`).
**Implementierer:** nicht beteiligt.

### Runde 3 (zweite und letzte Prüfrunde nach Korrektur)
**Adversary:** Ganze Suite erneut (`pytest tests/ -n 4`, test-run-output.txt): 16 failed, 7070 passed, 27 skipped. Namentlicher Vergleich mit Basis 039779a6: dieselben 16 Fehlschläge, keiner neu, keiner weggefallen (alle schon vor dieser Änderung rot). F001 behoben: `sync_skills.py --check` meldet 16 Skills synchron, die Kurzbefehle 70-deploy, 80-workflow, 81-add-artifact sind nachgezogen. F002 behoben: die beiden #707-Tests prüfen den neuen Vertrag (inkl. Rückfall ohne origin/main und echtem git-Fehler Exit 128), die #707-Spec vermerkt die Ablösung. F003 bleibt bewusst offen (PO-Leitlinie #734, keine Härtung gegen Absicht; laut Auftraggeber).
**Implementierer:** F001 und F002 korrigiert.

Stand der Findings:
- F001: behoben. Code reference: skills/70-deploy/SKILL.md:1
- F002: behoben. Code reference: tests/test_deploy_selbst_707.py:374
- F003: offen, akzeptiert (LOW). Code reference: core/hooks/config_loader.py:643

### Nachprüfung nach Rebase (nur Delta)
**Adversary:** Basis jetzt origin/main e2f821c1 (4.66.0), Version 4.66.1, `sync_skills.py --check`: 16 Skills synchron. Gegenüber origin/main ist der Code-Diff in config_loader.py und workflow.py inhaltlich der geprüfte; die neu hinzugekommenen Hooks (dirigent_*) nutzen `merged_config_text` nicht. Gesamtlauf laut test-run-output.txt: 7141 passed, 43 skipped, 0 failed (nicht wiederholt). `tests/test_volllauf_sperre_1033.py`: 12 passed, 16 skipped; die 16 übersprungenen sind namentlich genau die 16 früheren Fehlschläge der Basis (kein vorher grüner Test abgeschaltet), Grund deckt sich mit Spec Zeile 45 und AC-8 (nur Linux). Gezielt #885/#707/#153/#292/#372/#1069: 175 passed. F003 unverändert offen (LOW).
**Implementierer:** Rebase, Versionssprung, skipif.

Code reference: core/hooks/config_loader.py:643
Code reference: core/hooks/workflow.py:6472
Code reference: tests/test_volllauf_sperre_1033.py:23
Code reference: .claude-plugin/plugin.json:3

## Findings

Finding:
  ID: F001
  Severity: CRITICAL
  Category: regression
  Code reference: .claude-plugin/plugin.json:3
  Description: Version auf 4.64.1 gehoben, aber die erzeugten Skills (skills/*/SKILL.md) und Kurzbefehle (.claude/commands/) tragen noch 4.64.0 (`sync_skills.py --check` meldet 16 abweichende Skills).
  Spec requirement: Definition of Done - Regressionslauf grün
  Conflict: 60 Tests sind dadurch rot, die CI des PR schlägt fehl.
  Remediation: `python3 scripts/sync_skills.py` ausführen und die Kurzbefehle 70-deploy, 80-workflow, 81-add-artifact nachziehen (alias_sync.refresh_aliases).

Finding:
  ID: F002
  Severity: CRITICAL
  Category: regression
  Code reference: tests/test_deploy_selbst_707.py:372
  Description: `test_worktree_no_origin_head_falls_back` (Z. 372) und `test_worktree_git_error_falls_back` (Z. 380, origin/HEAD ins Leere) erwarten den alten Vertrag (False) und erhalten True.
  Spec requirement: AC-7, AC-11, Definition of Done (#707 grün)
  Conflict: Das neue Verhalten ist laut 885-Spec gewollt, aber die #707-Tests sind rot und docs/specs/feat-707-deploy-selbst.md (AC-6 Z. 115, Z. 77 und 92) beschreibt weiter den alten Stand. Die 885-Spec nennt diese Ablösung nicht und führt die Datei nicht im Scope.
  Remediation: Beide Tests auf den neuen Vertrag umstellen (bzw. einen echten git-Fehler testen), Ablösung von #707 AC-6 in der 885-Spec festhalten.

Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/config_loader.py:643
  Description: Im Ersatzweg wird der Symref-Wert von origin/main bzw. origin/master nicht geprüft. Zeigt `refs/remotes/origin/main` symbolisch auf den Worktree-Zweig und fehlt origin/HEAD, wird dessen Config gelesen (reproduziert: max_loc_delta 99999). Mit vorhandenem origin/HEAD fällt derselbe Fall zurück.
  Spec requirement: Implementation Details - "Die Config des Worktree-Zweigs wird weiterhin nie gelesen (#153)"
  Conflict: Nur durch bewusstes `git symbolic-ref` erreichbar; gleichwertig ist `git update-ref refs/remotes/origin/main refs/heads/<zweig>`, das auch mit origin/HEAD wirkt (nachgestellt), also keine neue Fähigkeit.
  Remediation: In Zeile 644 nur nicht symbolische Verweise (leerer symref) nehmen.

## Confirmations

Confirmation:
  AC: Input
  Code reference: core/hooks/config_loader.py:654
  Evidence: _session_worktree begrenzt auf echte Worktrees; test_stale_main_folder_uses_merged_value, test_main_folder_session_unchanged_no_git_call
  Status: CONFIRMED

Confirmation:
  AC: Output
  Code reference: core/hooks/config_loader.py:420
  Evidence: load_config, trusted_config (core/hooks/workflow.py:2841), evidence_gate und deploy_autonomous lesen denselben Text; Probe origin/main zeigt Wert und Quelle
  Status: CONFIRMED

Confirmation:
  AC: Side effects
  Code reference: core/hooks/config_loader.py:629
  Evidence: for-each-ref, ls-tree, show, status, diff mit --no-optional-locks; Datei-Schnappschuss unverändert
  Status: CONFIRMED

Confirmation:
  AC: AC-1
  Code reference: core/hooks/config_loader.py:642
  Evidence: test_without_origin_head_uses_origin_main; Probe mit gepackten Verweisen
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/config_loader.py:621
  Evidence: test_without_origin_head_uses_origin_master; Probe Quelle origin/master
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/config_loader.py:642
  Evidence: Reihenfolge der Tupel; test_without_origin_head_main_wins_over_master
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/config_loader.py:645
  Evidence: test_fallback_without_any_known_ref; Probe mit gleichnamigem Zweig/Tag
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/config_loader.py:643
  Evidence: exakter Namensvergleich; test_prefix_match_is_not_origin_main
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/config_loader.py:641
  Evidence: test_origin_head_target_wins_over_main
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/config_loader.py:637
  Evidence: for-each-ref lässt ein hängendes HEAD aus (git 2.56); test_dangling_origin_head_uses_origin_main
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/config_loader.py:639
  Evidence: leerer symref führt zum Rückfall; test_non_symbolic_origin_head_falls_back
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/config_loader.py:639
  Evidence: test_origin_head_must_point_to_origin; Probe mit Symref-Kette
  Status: CONFIRMED

Confirmation:
  AC: AC-10
  Code reference: core/hooks/config_loader.py:642
  Evidence: test_other_default_branch_without_head_uses_main
  Status: CONFIRMED

Confirmation:
  AC: AC-11
  Code reference: core/hooks/workflow.py:6472
  Evidence: test_deploy_autonomous_behaviour_unchanged (6 Fälle grün); Docstring Z. 6461-6470 nachgezogen. Folgen für #707 siehe F002
  Status: CONFIRMED

Confirmation:
  AC: AC-12
  Code reference: core/hooks/config_loader.py:383
  Evidence: test_config_source_note_names_actual_source; Probe aller drei Ausgaben
  Status: CONFIRMED

Confirmation:
  AC: AC-13
  Code reference: core/hooks/config_loader.py:659
  Evidence: 5 git-Aufrufe im Protokoll, eine Zeitgrenze; test_few_git_calls_without_origin_head, test_total_git_time_budget
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

VERDICT: VERIFIED

Alle 16 Punkte belegt, F001 und F002 behoben, F003 (LOW) bewusst offen.
Tests: 7141 passed, 0 failed, 43 übersprungen (Stand nach Rebase auf e2f821c1).

## Geprüfte Dateien

- sha256:3da7ed5271c7c38c90a387e6d25e67411032bacd845f15f3c82928396c1236bf  .claude-plugin/plugin.json
- sha256:14a0e0b3e32263d47a36e7b5312b76852fe185139988f676c919f6678559cb20  core/hooks/config_loader.py
- sha256:b5bc8a02a72c3bdaca0acbdd3bca1da9bc65cf980de2807a74f3789bb06cbd5e  core/hooks/workflow.py
- sha256:34cf32bec4f38a7ffec64ac612713080bbe01d78ea01dab456bdc183f97a404d  tests/test_deploy_selbst_707.py
- sha256:59389a22e6a0c7229165ebeaf7ef67c7e0955aa78ca7c41d39e60100209546e0  tests/test_volllauf_sperre_1033.py

## Prüfbasis

- base: e2f821c1cce6c95ad57becc584d3f97296d91fb7
- blob:e25b55260617ff09de16b99ab2e6feccf19a2fba  .claude-plugin/plugin.json
- blob:9f9e7bab18b391e0270e8ec09b995d86e3a8c8b3  core/hooks/config_loader.py
- blob:c0f1b57e892249e23bb4f8a4236c21437b79bec8  core/hooks/workflow.py
- blob:e4b919cf3af0e0dbd2128a7cb0ea17d718732593  tests/test_deploy_selbst_707.py
- blob:10717a0246ef1660210af6c9c0b47fc2f5d0c4c2  tests/test_volllauf_sperre_1033.py
- fp:5867d5bfc8b6e81db079cf08206dc3ef1c44b9d935494a1f4525fcffba48e136  .claude-plugin/plugin.json
- fp:7f708536eedda00b201037978eec5bd26cdda3a537a6a4f4c8719dfba580c719  core/hooks/config_loader.py
- fp:a61e7bfef64ca9dd0c01b1cb2cc59eb9f84c2894be1fcad4bcfc1a0eafceb359  core/hooks/workflow.py
- fp:85327cc64d6f829dc3d1132b937b0388cb654b8a42079f678b87512e33022e99  tests/test_deploy_selbst_707.py
- fp:c989426c344dade8d39a4792f91b2a525a90280251442cd81c1b452100f284f7  tests/test_volllauf_sperre_1033.py
