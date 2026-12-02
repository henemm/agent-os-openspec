# Adversary Dialog — feat-514-reconcile-phase-skip
Spec: docs/specs/feat-514-reconcile-phase-skip.md
Datum: 2026-12-02 10:49

## Checkliste
- [x] **Input:** `phase-skip phase5_tdd_red "<Grund>" --evidence <pfad>`; `reconcile [--apply]`; `start <name> --issue <N>`
- [x] **Output:** Phase `phase6_implement` mit protokolliertem Skip; `KEY=VALUE`-Abgleich mit Vorschlag; Footer-Gate und Statuszeile nennen denselben Schritt, auch bei `step_override`
- [x] **Side effects:** neue State-Felder `phase_skips`, `step_override`, `reconcile_result`; Execution-Log-Block `phase_skips`
- [x] **AC-1:** Given ein Feature-Workflow in `phase4_approved` / When `workflow.py phase-skip phase5_tdd_red --evidence <gültig>` ohne Grund (fehlt, leer oder nur Leerzeichen) läuft / Then Exit 1 mit Meldung, Phase und State unverändert, kein `phase_skips`-Eintrag
- [x] **AC-2:** Given derselbe Workflow / When der Grund kürzer als 10 Zeichen ist (nach Trim) / Then Exit 1, State unverändert
- [x] **AC-3:** Given ein gültiger Grund / When `--evidence` fehlt, die Datei nicht existiert, außerhalb des Projekts liegt oder ein Symlink nach außen ist / Then Exit 1, State unverändert
- [x] **AC-4:** Given eine Beleg-Datei / When sie kein `N passed` und keine `OK`-Zeile enthält oder `failed`, `error` oder `FAILED` enthält / Then Exit 1, State unverändert
- [x] **AC-5:** Given gültiger Grund und gültige Beleg-Datei (`12 passed`) / When `phase-skip phase5_tdd_red` läuft / Then Exit 0, Phase `phase6_implement`, `phase_skips` enthält genau einen Eintrag mit `phase`, `reason`, `evidence`, `evidence_sha256` (sha256 der Datei) und `at`, `red_test_done` ist nicht gesetzt, `phase_log` führt den Wechsel mit `trigger=phase-skip`
- [x] **AC-6:** Given eine andere Phase als `phase5_tdd_red` als Argument, ein Workflow in einer Phase außer `phase4_approved`/`phase5_tdd_red`, oder ein Workflow vom Typ `feature-fast` / When `phase-skip` läuft / Then Exit 1, State unverändert
- [x] **AC-7:** Given ein Workflow mit Skip-Eintrag und unveränderter Beleg-Datei, aber ohne RED-Artefakt und ohne `red_test_done` / When `_validate_transition` den Wechsel nach phase7 prüft / Then erlaubt; Given die Beleg-Datei ist gelöscht oder ihr Inhalt hat einen anderen sha256 / Then blockiert
- [x] **AC-8:** Given ein Workflow in phase6 nach einem Skip, ohne registriertes RED-Artefakt / When `edit_gate` und `tdd_enforcement` einen Code-Edit prüfen / Then wird er weiter blockiert wie ohne Skip (beide Gates unverändert)
- [x] **AC-9:** Given ein Workflow mit Skip / When `_write_execution_log` läuft / Then enthält das Log einen Block `phase_skips` mit Phase, Grund und Beleg-Pfad
- [x] **AC-10:** Given ein Workflow mit gesetztem `issue_number` / When `workflow.py reconcile` läuft / Then Exit 0 und die Ausgabe enthält `KEY=VALUE`-Zeilen für Spec im Hauptzweig, PR gemergt und Tests grün (je `ja`, `nein` oder `unbekannt`) sowie einen Vorschlag mit Phase und Befehl; der State bleibt unverändert
- [x] **AC-11:** Given fehlendes `git`, fehlendes `gh`, ein Timeout oder keine Issue-Nummer / When `reconcile` läuft / Then Exit 0 und die betroffenen Werte lauten `unbekannt`, keine Ausnahme
- [x] **AC-12:** Given ein Vorschlag aus `reconcile` / When `reconcile --apply` läuft / Then enthält der State `step_override` mit genau `{step, phase}` und `reconcile_result`, `current_phase` ist unverändert und kein anderes Feld wurde geändert
- [x] **AC-13:** Given ein State mit `reconcile_result`, das einen Vorsprung des Hauptzweigs meldet / When `status_note` läuft / Then enthält die Statuszeile den Hinweis „Hauptzweig läuft der Phase voraus — `workflow.py reconcile` prüfen“; Given kein `reconcile_result` / Then kein Hinweis; in beiden Fällen startet `status_note` keinen `git`- oder `gh`-Prozess
- [x] **AC-14:** Given ein State in `phase5_tdd_red` mit `step_override {step: "/50-implement", phase: "phase5_tdd_red"}` / When `next_step`, `expected_footer_command` und der Footer-Gate (Stop-Hook) laufen / Then nennen alle `/50-implement #<N>`, und eine Antwort mit diesem Fußzeilen-Befehl wird vom Footer-Gate akzeptiert, eine mit dem Normalschritt blockiert (Abnahme aus #513)
- [x] **AC-15:** Given ein `step_override`, dessen `phase` nicht zur aktuellen Phase passt oder dessen Schritt nicht zu den erlaubten Workflow-Befehlen gehört / When `next_step` läuft / Then gilt der Normalschritt
- [x] **AC-16:** Given ein State mit `step_override` / When ein Phasenwechsel über `record_transition` läuft (`phase`, `phase-skip`, `phase_listener` oder anderer Wechselweg) / Then ist `step_override` danach nicht mehr im State
- [x] **AC-17:** Given ein Workflow / When `workflow.py set-field step_override …`, `set-field phase_skips …` oder `set-field reconcile_result …` läuft / Then Exit 1 und das Feld bleibt unverändert
- [x] **AC-18:** Given `core/commands/40-tdd-red.md` / When gelesen / Then steht dort vor dem Schreiben der Tests eine Vorprüfung „Tests schon grün“ mit dem Befehl `workflow.py phase-skip phase5_tdd_red`; `scripts/sync_skills.py --check` endet mit Exit 0
- [x] **AC-19:** Given die Werte `"0"`, `"000"`, `"#0"` und int `0` im State-Feld `issue_number` mit Namen `fix-12-a` / When `hook_utils.workflow_issue_number` läuft / Then `12` (Rückfall auf den Namen); Given `"007"` / Then `7`
- [x] **AC-20:** Given ein Projekt / When `workflow.py start login-neu --issue 0` läuft / Then Exit 1 und keine Workflow-Datei; Given `--issue 77` / Then Exit 0 mit `issue_number` `77`
- [x] **AC-21:** Given ein Projekt / When `workflow.py start w1 --issue` (ohne Wert) oder `start w1 --issue 5 --issue 6` läuft / Then jeweils Exit 1 mit Meldung und keine Workflow-Datei

## Dialog

### Runde 1
**Adversary:** Tests: 4222 passed, 27 skipped (volle Suite, test-run-output.txt); 81 passed fuer die 4 Test-Dateien *_514 plus footer_gate_234, issue_number_513, status_note_325, commands_slim_674/678. py_compile ok, sync_skills --check Exit 0. `git diff 6d76bcf --stat -- core` zeigt nur workflow.py, hook_utils.py, 40-tdd-red.md; edit_gate.py und tdd_enforcement.py unveraendert (AC-8).
Probe phase-skip (Exit-Codes): aus phase3/phase6/phase6b/phase0 -> 1; feature-fast/refactor/bugfix/bug -> 1; Ziel phase6_implement -> 1; nicht freigegebene Spec -> 1 (Spec not approved); zweiter Skip -> 1; absoluter Pfad ausserhalb, `../..`, Symlink nach aussen, Verzeichnis-Symlink nach aussen, Verzeichnis als Beleg -> je 1; Symlink auch nach innen -> 1; Beleg "3 passed, 0 errors", "3 PASSED", "3 xpassed", "foo OK", "OK+error", leer -> 1; nach Skip Beleg veraendert -> Wechsel nach phase7 blockiert (No RED test artifacts).
Treffer, die durchgehen: Beleg "0 passed" -> Exit 0 (F001, spec-woertlich); Beleg "3 passed\nfailure" -> 0 (Spec nennt nur failed/error); Beleg als JSON/Binaerdatei mit "5 passed" -> 0 (bekannte Limitation).
Probe F001/F002: workflow_issue_number fuer "0","000","#0",0,"٥","5 ","+5","##5",True,-3,3.0 -> 12 (Namensrueckfall), "007" -> 7. `start --issue` ohne Wert (`--issue --type feature`) -> Exit 1, kein Workflow. `--issue` mit 5000 Ziffern -> Traceback ValueError (Exit 1, kein Workflow) (F004).
**Implementierer:** (nicht beteiligt, Kontext-Isolation)

### Runde 2
**Adversary:** step_override: _valid_step_override prueft Phase und erlaubte Menge (workflow.py:329); Verfall in record_transition (2525, damit cmd_phase, phase-skip, phase_listener approval) und cmd_complete (4785); weitere Stellen mit `current_phase =` sind cmd_start (neuer Workflow) und dieselben Wege. set-field blockt step_override, phase_skips, reconcile_result (4089 ff.). reconcile: alle Teilpruefungen in try/except Exception, Timeouts 5 s/10 s, kein git/gh -> unbekannt; --apply schreibt nur step_override und reconcile_result, nie current_phase. status_note: _reconcile_hint (1578) liest nur gespeicherte Daten, kein subprocess.
Echtlauf `reconcile` im eigenen Workflow: SPEC_IN_MAIN=nein, PR_MERGED=ja, MAIN_AHEAD=ja. Ursache: PR #515 erwaehnt "#514" nur als Folge-Hinweis, `_reconcile_pr_merged` (4588) matcht `#N` irgendwo in Titel/Body -> Fehlalarm (F002). Ausserdem zeigt der Hinweis nach --apply auch in phase6b (hint prueft nur result.phase == phase, nicht ob phase4/5) (F003). Beides rein beratend (Apply setzt weder Phase noch Gate), Spec nennt `gh pr list --search` woertlich.
Kein Befund mit Spec-Verstoss oder Umgehung der RED-Pflicht.

## Findings
Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:4437
  Description: _green_text_problem akzeptiert "0 passed" und Text mit "failure"
  Spec requirement: AC-4 — N passed, kein failed/error/FAILED
  Conflict: spec-woertlich erfuellt, heuristische Huerde bleibt schwach (bekannte Limitation)
  Remediation: optional N >= 1 verlangen
Finding:
  ID: F002
  Severity: MEDIUM
  Category: edge_case
  Code reference: core/hooks/workflow.py:4588
  Description: PR_MERGED=ja, sobald irgendein gemergter PR "#N" in Titel/Body nennt (real: PR #515 nennt #514)
  Spec requirement: AC-10 — Wert ja/nein/unbekannt
  Conflict: Fehlalarm MAIN_AHEAD bei mehrteiligen Issues; nur ein Vorschlag, kein Gate
  Remediation: nur Closes/Fixes/Resolves #N oder (#N) im Titel zaehlen
Finding:
  ID: F003
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:1578
  Description: Hinweis "Hauptzweig laeuft der Phase voraus" erscheint auch in phase6+ nach --apply
  Spec requirement: AC-13
  Conflict: spec-konform, aber nicht nuetzlich ab phase6
  Remediation: Hinweis nur fuer phase4/phase5 oder main_ahead nur dort setzen
Finding:
  ID: F004
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/workflow.py:3567
  Description: int() einer Zahl mit ueber 4300 Ziffern wirft ValueError (Traceback, Exit 1, kein Workflow angelegt)
  Spec requirement: AC-20/AC-21
  Conflict: kein Datenschaden; unschoene Meldung
  Remediation: Laenge vorab begrenzen (z. B. max 9 Ziffern)

## Confirmations
Confirmation:
  AC: AC-1 bis AC-9 (Input/Output phase-skip)
  Code reference: core/hooks/workflow.py:4480
  Evidence: _phase_skip_problem, _skip_evidence_check und _validate_transition (3212, _skip_evidence_intact 4446) wie in Runde 1 geprobt; Edit-Gates unveraendert
  Status: CONFIRMED
Confirmation:
  AC: AC-10 bis AC-13 (Side effects reconcile)
  Code reference: core/hooks/workflow.py:4647
  Evidence: fail-open, Apply nur Override und Ergebnis, Hinweis aus gespeichertem Ergebnis
  Status: CONFIRMED
Confirmation:
  AC: AC-14 bis AC-17 (step_override)
  Code reference: core/hooks/workflow.py:329
  Evidence: next_step 292, Verfall 2525 und 4785, Schutz 4089
  Status: CONFIRMED
Confirmation:
  AC: AC-18, AC-19, AC-20, AC-21
  Code reference: core/hooks/hook_utils.py:2294
  Evidence: int(digits) > 0 mit Normalisierung; cmd_start 3549 ff. lehnt 0/fehlend/doppelt ab
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
Tests: 4222 passed, 0 failed, 27 übersprungen
Edge cases: geprobt, keine Spec-Verletzung (F002 MEDIUM, F001/F003/F004 LOW, beratend)
Regressions: None found
Checklist: 24/24 points proven

## Geprüfte Dateien

- sha256:561fc1b740b3b2ad017d09ce2f721bcaede5e7f5e33f4622df68dbcfc4c7b1f1  core/hooks/hook_utils.py
- sha256:d5293e90558686c3d8fee42180185062422ff0881a220944a691172fb7c5ec58  core/hooks/workflow.py

## Prüfbasis

- base: 6d76bcf68655963fedc897cc4df2909a9be5e072
- blob:8a3e7cda1cc947e49e442442e83d51beec788475  core/hooks/hook_utils.py
- blob:c419e2130922dee53ac491086098e8ca6884d599  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:561fc1b740b3b2ad017d09ce2f721bcaede5e7f5e33f4622df68dbcfc4c7b1f1  core/hooks/hook_utils.py
- sha256:d5293e90558686c3d8fee42180185062422ff0881a220944a691172fb7c5ec58  core/hooks/workflow.py

## Prüfbasis

- base: 6d76bcf68655963fedc897cc4df2909a9be5e072
- blob:8a3e7cda1cc947e49e442442e83d51beec788475  core/hooks/hook_utils.py
- blob:c419e2130922dee53ac491086098e8ca6884d599  core/hooks/workflow.py
