# Adversary Dialog — ausgang-nichts-bauen-926
Spec: docs/specs/fast/ausgang-nichts-bauen-926.md
Datum: 2026-12-15 15:01

## Checkliste
- [x] **AC-1:** `workflow.py no-build --reason x` wird in `phase1_context`, `phase2_analyse`, `phase3_spec`, `phase4_approved` und `phase5_tdd_red` angenommen (Exit 0, Feld gesetzt).
- [x] **AC-2:** In `phase6_implement` und später endet `no-build` mit Exit 1 und setzt kein Feld.
- [x] **AC-3:** Nach `no-build` in `phase3_spec` liefert `next_step`/`expected_footer_command` `/99-reset` statt `/30-write-spec`, und der Fußzeilen-Gate akzeptiert `❗ Du: /99-reset #<N>`.
- [x] **AC-4:** `skills/99-reset/SKILL.md` trägt `disable-model-invocation: false`, und `sync_skills.py --check` meldet keine Drift.
- [x] **AC-5:** `10-context`, `20-analyse` und `30-write-spec` (Quelle und Skill) enthalten den Hinweis auf `workflow.py no-build`; README nennt die erweiterten Phasen.
- [x] **AC-6:** Der End-zu-End-Ablauf im Wegwerf-Projekt (`start fast-x --type feature-fast`, Wechsel nach `phase3_spec`, `no-build`, `abandon --reason`) archiviert den Workflow mit Status `abandoned` ohne Fehler.

## Dialog

### Runde 1
**Adversary:** Phasen-Matrix per Skript über alle `workflow.PHASES` (Wegwerf-Projekt): phase1..phase5 Exit 0 mit `no_build_reason=x`; phase0_idle, phase6_implement, phase6b_adversary, phase7_validate, phase8_complete Exit 1, Feld nicht gesetzt, Meldung nennt die Phasen aus der Konstante. step_override: mit `{"step":"/30-write-spec","phase":"phase3_spec"}` liefert `next_step` `/30-write-spec`, ohne Override `/99-reset` (Reihenfolge in `next_step` unverändert). Kein Gate gelockert: `no_build_reason` wird nur in endstate/plan/ship ausgewertet (phasenunabhängig, unverändert). `sync_skills.py --check`: "Skills synchron (16 geprüft)". Version 4.48.57 in plugin.json, README, CHANGELOG, CLAUDE.md konsistent, kein 4.48.56 außer CHANGELOG. Gezielte Tests (venv): tests/test_no_build_exit_424.py + tests/test_deploy_selbst_707.py = 53 passed. Gesamtsuite: 8 failed, 5418 passed, 13 skipped (Ursache: neue Sätze in 20-analyse/30-write-spec reißen Größenbudgets; 99-reset ist kein Redirect-Skill mehr).
**Implementierer:** (nicht befragt; Adversary-Lauf ohne Rückfrage)

Finding:
  ID: F001
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/workflow.py:191
  Description: Die Erweiterung von `_NO_BUILD_PHASES` ist funktional korrekt, aber der Commit fügt in core/commands/20-analyse.md (2994 -> 3098 Bytes) und 30-write-spec.md (5000 -> 5104 Bytes) je einen Satz hinzu und überschreitet damit die Befehlsbudgets.
  Spec requirement: AC-5 / Definition of Done — "Build/Tests grün"; AC-5 verlangt den Hinweis in 20-analyse und 30-write-spec, ohne Budget-Anpassung.
  Conflict: Fehlschläge: tests/test_commands_slim_674.py::test_every_command_has_budget (20-analyse 3098>3000, 30-write-spec 5104>5000), tests/test_commands_slim_740.py::test_each_command_within_budget (dito), tests/test_commands_slim_678.py::test_total_within_83kb (Summe 52450 > 52200).
  Remediation: Hinweis kürzer fassen bzw. an anderer Stelle einsparen oder die Budgets in den drei Tests bewusst anheben und dokumentieren.

Finding:
  ID: F002
  Severity: HIGH
  Category: regression
  Code reference: core/hooks/workflow.py:191
  Description: skills/99-reset/SKILL.md ist durch `disable-model-invocation: false` kein Redirect-Skill mehr; .claude/commands/99-reset.md wurde zum Kurz-Alias.
  Spec requirement: AC-4 / Definition of Done — Suite grün.
  Conflict: tests/test_fix_schritte_ueberspringen.py::test_repo_aliases_match_alias_content erwartet 11 Redirect-Skills, es sind 12 (assert 12 == 11); tests/test_wortlaut_proben_817.py::test_ac4_robustness_probe_renamed_versions_no_unreleased schlägt im verschachtelten Lauf fehl (8 Fehlschläge insgesamt in der Gesamtsuite, 4 Testfunktionen im gezielten Nachlauf bestätigt).
  Remediation: Erwartungswert/Liste in den betroffenen Tests an die neue Lage anpassen (analog zur bereits angepassten test_deploy_selbst_707.py) und Gesamtsuite erneut laufen lassen.

### Runde 2
**Adversary:** Nachlauf der vier fehlschlagenden Testdateien einzeln bestätigt die Fehler reproduzierbar (nicht flakey, nicht xdist-bedingt). Die fachliche Kernänderung (AC-1..AC-6) hält; das Gate "Suite grün" nicht.
**Implementierer:** Korrektur in 5c30382c (Befehlsbudgets, Redirect-Zahl 12), Rebase auf main 4.48.58.

### Runde 2 (Nachprüfung)
**Adversary:** Gezielt 110 Tests grün (test_no_build_exit_424, commands_slim_674/740, fix_schritte_ueberspringen, wortlaut_proben_817, deploy_selbst_707); green-full.txt: 5555 passed, 13 skipped. Testdiff gegen origin/main enthält keine Budgetanhebung (nur REDIRECT_COUNT 11->12 und 99-reset aus Voll-Alias-Menge, beides durch AC-4 gedeckt). sync_skills --check: synchron (16). Keine Konfliktmarker. CHANGELOG: 4.48.58 steht vor 4.48.57. Auffällig: zwei .pyc unter tests/__pycache__ sind getrackt (Commit 611f178d).

Finding:
  ID: F003
  Severity: LOW
  Category: anti_pattern
  Code reference: core/hooks/workflow.py:191
  Description: tests/__pycache__/*.pyc (conftest, test_no_build_exit_424) wurden mit 611f178d versehentlich eingecheckt; nicht per .gitignore abgedeckt.
  Spec requirement: AC-5 / Definition of Done — nur fachliche Änderungen.
  Conflict: Build-Artefakte im Diff; keine funktionale Auswirkung.
  Remediation: `git rm --cached` der beiden Dateien vor Merge.

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:191
  Evidence: Matrix-Skript: phase1..phase5 Exit 0, no_build_reason=x gesetzt.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/workflow.py:5639
  Evidence: phase6_implement, phase6b_adversary, phase7_validate, phase8_complete: Exit 1, Feld None.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/workflow.py:329
  Evidence: next_step liefert /99-reset nach no-build in phase3_spec; step_override bleibt davor maßgeblich; Fußzeilentest test_fusszeile_99_reset_nach_no_build_in_phase3_926 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:191
  Evidence: skills/99-reset/SKILL.md Zeile 3 `disable-model-invocation: false`; sync_skills.py --check: "Skills synchron (16 geprüft)". (Nebenwirkung siehe F002.)
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:191
  Evidence: grep no-build: je 1 Treffer in core/commands und skills für 10-context, 20-analyse, 30-write-spec; README Z. 217 nennt phase1 bis phase5. (Budgetfolge siehe F001.)
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:5548
  Evidence: test_abandon_nach_no_build_in_phase3_926 grün (Teil der 53 bestandenen Tests).
  Status: CONFIRMED

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Runde-1-Funde F001/F002 behoben (Budgets unverändert, Zähler angepasst). F003 (LOW, getrackte .pyc) ist nicht blockierend, vor Merge entfernen.
Tests: 5555 passed, 0 failed, 13 übersprungen
Checklist: 6/6 points proven

## Geprüfte Dateien

- sha256:8e09fdf1f8f822867fff1d0c28edeb5ccdc34859bfe7d6d35cf62099d5acc982  core/hooks/workflow.py

## Prüfbasis

- base: b3c8840814ee5f20ccceb51b316dc1e1f57b6d51
- blob:aff0e8927fceb96f7a9cd6cdb83c1919c860d541  core/hooks/workflow.py
- fp:c7355b5146d4fb8ca8333eb7345ff24b229ccd66d32626dd26e75386487a13c1  core/hooks/workflow.py
