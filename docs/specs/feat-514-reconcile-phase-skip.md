---
entity_id: feat-514-reconcile-phase-skip
type: feature
created: 2026-12-02
updated: 2026-12-02
status: draft
version: "1.0"
workflow: feat-514-reconcile-phase-skip
tags: [workflow, gate, phase-skip, reconcile, step-override, footer-gate]
---

# Abgleich State gegen Wirklichkeit, benannter Phase-Skip, Ausweg im Footer-Gate (Issue #514, Teil 3–5)

## Approval

- [ ] Approved

## Purpose

Läuft der Hauptzweig dem Workflow-State voraus oder sind die Tests der Spec schon grün, bleibt der Workflow heute in einer Phase hängen, deren erwarteter Befehl nicht mehr sinnvoll ist. Der Footer-Gate (#234) verlangt ihn trotzdem, und der einzige Ausweg wäre ein vorgetäuschtes RED. Diese Änderung führt drei geprüfte Bausteine ein: `workflow.py phase-skip` (benannter Sprung über `phase5_tdd_red` mit Pflicht-Grund und geprüfter Beleg-Datei), `workflow.py reconcile` (Abgleich von State und Wirklichkeit mit Phasenvorschlag) und `step_override` (ersetzt den erwarteten Footer-Befehl, wirkt in `next_step`). Dazu zwei kleine Korrekturen aus der #513-Gegenprüfung (F001 Issue-Nummer 0, F002 `--issue` ohne Wert oder doppelt).

Diese Spec setzt die Teile 3–5 und die Restbefunde F001/F002 aus Issue #514 um (Folge zu #513, siehe `docs/specs/fix-513-issue-nummer.md`). Grundlage und Variantenwahl (B) stehen in `docs/context/feat-514-reconcile-phase-skip.md`.

## Source

- **File:** `core/hooks/workflow.py`, `core/hooks/hook_utils.py`, `core/commands/40-tdd-red.md`
- **Identifier:** neu `workflow.cmd_phase_skip`, neu `workflow.cmd_reconcile`; geändert `workflow.next_step`, `workflow._status_note_base`, `workflow.record_transition`, `workflow._validate_transition`, `workflow.cmd_start`, `workflow._SET_FIELD_PROTECTED`, `workflow._write_execution_log`, `workflow.COMMANDS`, `hook_utils.workflow_issue_number`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `workflow.next_step` / `expected_footer_command` (#234) | function | einzige Quelle des erwarteten Schritts; `step_override` wirkt hier, damit Footer-Gate, `status_note`, Plan, `endstate` und `herdr_bridge` nicht auseinanderlaufen |
| `core/hooks/footer_gate.py` (#234) | hook | bleibt unverändert; liest `expected_footer_command` |
| `workflow._validate_transition` | function | Vorwärts-Gates für phase6; bekommt den Skip-Eintrag als dritte Alternative zu RED-Artefakt und `red_test_done` |
| `workflow.record_transition` | function | gemeinsamer Wechselweg; lässt `step_override` verfallen |
| `core/hooks/edit_gate.py`, `core/hooks/tdd_enforcement.py` | hooks | bleiben unverändert; Code-Edits in phase6 weiter nur mit echtem RED |
| `core/hooks/hook_utils.py` (#513) | module | `workflow_issue_number` (F001) |
| `override-ambiguous`, `no-build --reason`, `mark-red` (#379) | Muster | geprüfte Befehle statt `set-field` für gate-relevante Felder |
| `scripts/sync_skills.py` | script | erzeugt `skills/40-tdd-red/SKILL.md` aus `core/commands/` |
| `git`, `gh` | extern | nur im CLI-Befehl `reconcile`, fail-open, nie in Hooks pro Prompt |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/workflow.py | MODIFY | `phase-skip`, `reconcile`, `step_override` in `next_step`, Verfall in `record_transition`, Skip in `_validate_transition`, Hinweis in `_status_note_base`, `phase_skips`-Block im Execution-Log, `cmd_start` (F001/F002), `_SET_FIELD_PROTECTED`, `COMMANDS` |
| core/hooks/hook_utils.py | MODIFY | `workflow_issue_number`: String-Pfad nur `int(ziffern) > 0`, Ergebnis normalisiert (`"007"` wird `"7"`) |
| core/commands/40-tdd-red.md | MODIFY | Vorprüfung „Tests schon grün?“ mit Verweis auf `phase-skip` statt vorgetäuschtem RED |
| skills/40-tdd-red/SKILL.md | MODIFY | regeneriert per `scripts/sync_skills.py` |
| tests/test_phase_skip_514.py | CREATE | `phase-skip`, Beleg-Prüfung, Gate-Alternative, Execution-Log, Edit-Gate unverändert |
| tests/test_reconcile_514.py | CREATE | `reconcile`, `--apply`, fail-open, `status_note`-Hinweis |
| tests/test_step_override_514.py | CREATE | `step_override` in `next_step`, Footer-Gate, Verfall, Schutz in `set-field` |
| tests/test_issue_input_514.py | CREATE | F001 und F002 |
| CHANGELOG.md, .claude-plugin/plugin.json, docs/architektur.md | MODIFY | Version 4.31.0, Befehlsliste |

### Estimated Changes

- Files: 4 neu, 8 geändert (plus 1 generiert)
- LoC: +260 Produktion / +300 Test
- Risk Level: HIGH (`core/hooks`, neuer Weg an der RED-Pflicht vorbei; Adversary mit zwei Runden)

## Implementation Details

**`workflow.py phase-skip phase5_tdd_red "<Grund>" --evidence <pfad>`.**

- Zulässig nur für die Phase `phase5_tdd_red`, nur aus `phase4_approved` oder `phase5_tdd_red`, nur bei `workflow_type == feature`. Alles andere: Exit 1 mit Meldung, State unverändert. Spec-Freigabe, Adversary und Evidence sind nie überspringbar.
- Der Grund ist Pflicht: nach Trim nicht leer und mindestens 10 Zeichen.
- Der Beleg ist Pflicht: Datei innerhalb des Projekts (kein Pfad und kein Symlink, der nach außen zeigt), Inhalt enthält `\b\d+ passed\b` oder eine Zeile mit `^OK`, und enthält weder `failed` noch `error` noch `FAILED` (Groß-/Kleinschreibung egal). Der sha256 der Datei wird gespeichert.
- Bei Erfolg: neuer Eintrag in `phase_skips`: `{phase, reason, evidence, evidence_sha256, at}`. `red_test_done` wird **nicht** gesetzt. Der Wechsel nach `phase6_implement` läuft über `record_transition(trigger="phase-skip")`.
- `_validate_transition` akzeptiert für phase6 und später als dritte Alternative (neben RED-Artefakt und `red_test_done`/`ui_test_red_done`) einen `phase_skips`-Eintrag für `phase5_tdd_red`, dessen Beleg-Datei noch existiert und denselben sha256 hat.
- Ehrlich dokumentiert: Die Beleg-Prüfung ist eine heuristische Hürde, kein Beweis. Jeder Skip steht mit Grund und Beleg im Execution-Log.

**Edit-Gates bleiben unverändert.** `edit_gate.py` und `tdd_enforcement.py` verlangen für Code-Edits in phase6 weiter ein registriertes RED-Artefakt. Ein Skip öffnet sie nicht. Bei bereits grünen Tests gibt es nichts zu implementieren; wer trotzdem Code ändern muss, braucht echtes RED (Known Limitation).

**`workflow.py reconcile [--apply]`.** Fail-open: jeder Fehler einer Teilprüfung ergibt den Wert `unbekannt`, nie einen Abbruch.

- Spec im Hauptzweig: `git cat-file -e origin/main:<spec_file>`, Timeout 5 s.
- PR gemergt: `gh pr list --search "<N>" --state merged`, Timeout 10 s, nur wenn eine Issue-Nummer bekannt ist.
- Tests grün: nur aus vorhandenen Belegen (`phase_skips`, Artefakte); `reconcile` führt selbst keine Tests aus.
- Ausgabe als `KEY=VALUE`-Zeilen plus ein Vorschlag (Phase und Befehl).
- `--apply` schreibt nur `step_override` (`{step, phase}`) und `reconcile_result`. Es setzt nie die Phase; die Vorwärts-Gates bleiben.

**`step_override`.** Wirkt am Anfang von `next_step()`: gilt nur, wenn `override.phase == current_phase` und `override.step` in der erlaubten Menge der Workflow-Befehle liegt; sonst wird er ignoriert und der Normalschritt gilt. Verfällt in `record_transition`, also bei jedem Phasenwechsel auf allen Wegen. Zusammen mit `phase_skips` und `reconcile_result` in `_SET_FIELD_PROTECTED` geschützt: gesetzt wird er nur von `reconcile --apply`.

**`status_note`-Hinweis.** Nur aus dem gespeicherten `reconcile_result`, kein `git` oder `gh` pro Prompt: „Hauptzweig läuft der Phase voraus — `workflow.py reconcile` prüfen.“

**Execution-Log.** `_write_execution_log` bekommt einen Block `phase_skips` mit Phase, Grund, Beleg-Pfad und Zeitpunkt, zusätzlich zu `phases_skipped` aus `phase_log`.

**`/40-tdd-red`.** Neue Vorprüfung vor dem Schreiben der Tests: Sind die Tests der Spec schon grün, kein vorgetäuschtes RED, sondern `workflow.py phase-skip phase5_tdd_red "<Grund>" --evidence <pfad>`. Danach `python3 scripts/sync_skills.py`.

**F001 (`workflow_issue_number`, `cmd_start`).** Der String-Pfad gilt nur bei `int(ziffern) > 0` und liefert den normalisierten Wert (`"007"` wird `"7"`, `"0"` ungültig, Rückfall auf die Namensregel). `cmd_start --issue 0` (auch `#0`, `000`) ist Exit 1 ohne angelegten Workflow.

**F002 (`cmd_start`).** `--issue` ohne folgenden Wert und doppeltes `--issue` sind Exit 1 mit Meldung, kein Workflow angelegt.

## Expected Behavior

- **Input:** `phase-skip phase5_tdd_red "<Grund>" --evidence <pfad>`; `reconcile [--apply]`; `start <name> --issue <N>`
- **Output:** Phase `phase6_implement` mit protokolliertem Skip; `KEY=VALUE`-Abgleich mit Vorschlag; Footer-Gate und Statuszeile nennen denselben Schritt, auch bei `step_override`
- **Side effects:** neue State-Felder `phase_skips`, `step_override`, `reconcile_result`; Execution-Log-Block `phase_skips`

## Known Limitations

- Die Beleg-Prüfung ist heuristisch: Eine Datei mit Text „3 passed“ besteht sie. Sie zeigt nicht, dass die Tests wirklich liefen. Schutz sind der Pflicht-Grund, der sha256 und der Eintrag im Execution-Log, den der Adversary und die Retro sehen.
- Nach einem Skip bleiben Code-Edits in phase6 gesperrt, solange kein RED-Artefakt registriert ist. Das ist gewollt: Sind die Tests schon grün, gibt es nichts zu implementieren; wer doch Code braucht, schreibt echtes RED.
- `reconcile` führt keine Tests aus und kennt „Tests grün“ nur aus vorhandenen Belegen.
- `status_note` kennt den Vorsprung des Hauptzweigs nur nach einem früheren `reconcile --apply`; ohne gespeichertes Ergebnis kommt kein Hinweis (bewusst: keine Netzabfrage pro Prompt).
- `phase-skip` gilt nur für `phase5_tdd_red` und nur für Feature-Workflows; Bugfix- und Refactor-Workflows springen nicht.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] `phase-skip` ohne Grund wird abgelehnt, und der Footer-Gate nennt mit `step_override` den überschriebenen Schritt (Abnahme aus #513)
- [ ] Ein Workflow, dessen Tests schon grün sind, kommt mit benanntem, protokolliertem Skip nach phase6, ohne vorgetäuschtes RED und ohne dass Code-Edits ohne RED frei werden
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf `pytest tests/` grün)
- [ ] Version 4.31.0 ist in `plugin.json` und `CHANGELOG.md` eingetragen

## Acceptance Criteria

- **AC-1:** Given ein Feature-Workflow in `phase4_approved` / When `workflow.py phase-skip phase5_tdd_red --evidence <gültig>` ohne Grund (fehlt, leer oder nur Leerzeichen) läuft / Then Exit 1 mit Meldung, Phase und State unverändert, kein `phase_skips`-Eintrag
  - Test: tests/test_phase_skip_514.py::test_phase_skip_without_reason_rejected

- **AC-2:** Given derselbe Workflow / When der Grund kürzer als 10 Zeichen ist (nach Trim) / Then Exit 1, State unverändert
  - Test: tests/test_phase_skip_514.py::test_phase_skip_short_reason_rejected

- **AC-3:** Given ein gültiger Grund / When `--evidence` fehlt, die Datei nicht existiert, außerhalb des Projekts liegt oder ein Symlink nach außen ist / Then Exit 1, State unverändert
  - Test: tests/test_phase_skip_514.py::test_phase_skip_evidence_missing_or_outside_rejected

- **AC-4:** Given eine Beleg-Datei / When sie kein `N passed` und keine `OK`-Zeile enthält oder `failed`, `error` oder `FAILED` enthält / Then Exit 1, State unverändert
  - Test: tests/test_phase_skip_514.py::test_phase_skip_evidence_content_checked

- **AC-5:** Given gültiger Grund und gültige Beleg-Datei (`12 passed`) / When `phase-skip phase5_tdd_red` läuft / Then Exit 0, Phase `phase6_implement`, `phase_skips` enthält genau einen Eintrag mit `phase`, `reason`, `evidence`, `evidence_sha256` (sha256 der Datei) und `at`, `red_test_done` ist nicht gesetzt, `phase_log` führt den Wechsel mit `trigger=phase-skip`
  - Test: tests/test_phase_skip_514.py::test_phase_skip_records_entry_and_moves_to_phase6

- **AC-6:** Given eine andere Phase als `phase5_tdd_red` als Argument, ein Workflow in einer Phase außer `phase4_approved`/`phase5_tdd_red`, oder ein Workflow vom Typ `feature-fast` / When `phase-skip` läuft / Then Exit 1, State unverändert
  - Test: tests/test_phase_skip_514.py::test_phase_skip_restricted_to_phase5_feature

- **AC-7:** Given ein Workflow mit Skip-Eintrag und unveränderter Beleg-Datei, aber ohne RED-Artefakt und ohne `red_test_done` / When `_validate_transition` den Wechsel nach phase7 prüft / Then erlaubt; Given die Beleg-Datei ist gelöscht oder ihr Inhalt hat einen anderen sha256 / Then blockiert
  - Test: tests/test_phase_skip_514.py::test_validate_transition_accepts_skip_with_intact_evidence

- **AC-8:** Given ein Workflow in phase6 nach einem Skip, ohne registriertes RED-Artefakt / When `edit_gate` und `tdd_enforcement` einen Code-Edit prüfen / Then wird er weiter blockiert wie ohne Skip (beide Gates unverändert)
  - Test: tests/test_phase_skip_514.py::test_code_edit_after_skip_still_needs_red

- **AC-9:** Given ein Workflow mit Skip / When `_write_execution_log` läuft / Then enthält das Log einen Block `phase_skips` mit Phase, Grund und Beleg-Pfad
  - Test: tests/test_phase_skip_514.py::test_execution_log_contains_phase_skips

- **AC-10:** Given ein Workflow mit gesetztem `issue_number` / When `workflow.py reconcile` läuft / Then Exit 0 und die Ausgabe enthält `KEY=VALUE`-Zeilen für Spec im Hauptzweig, PR gemergt und Tests grün (je `ja`, `nein` oder `unbekannt`) sowie einen Vorschlag mit Phase und Befehl; der State bleibt unverändert
  - Test: tests/test_reconcile_514.py::test_reconcile_prints_key_value_and_suggestion

- **AC-11:** Given fehlendes `git`, fehlendes `gh`, ein Timeout oder keine Issue-Nummer / When `reconcile` läuft / Then Exit 0 und die betroffenen Werte lauten `unbekannt`, keine Ausnahme
  - Test: tests/test_reconcile_514.py::test_reconcile_is_fail_open

- **AC-12:** Given ein Vorschlag aus `reconcile` / When `reconcile --apply` läuft / Then enthält der State `step_override` mit genau `{step, phase}` und `reconcile_result`, `current_phase` ist unverändert und kein anderes Feld wurde geändert
  - Test: tests/test_reconcile_514.py::test_reconcile_apply_sets_only_override_and_result

- **AC-13:** Given ein State mit `reconcile_result`, das einen Vorsprung des Hauptzweigs meldet / When `status_note` läuft / Then enthält die Statuszeile den Hinweis „Hauptzweig läuft der Phase voraus — `workflow.py reconcile` prüfen“; Given kein `reconcile_result` / Then kein Hinweis; in beiden Fällen startet `status_note` keinen `git`- oder `gh`-Prozess
  - Test: tests/test_reconcile_514.py::test_status_note_hint_from_stored_result_only

- **AC-14:** Given ein State in `phase5_tdd_red` mit `step_override {step: "/50-implement", phase: "phase5_tdd_red"}` / When `next_step`, `expected_footer_command` und der Footer-Gate (Stop-Hook) laufen / Then nennen alle `/50-implement #<N>`, und eine Antwort mit diesem Fußzeilen-Befehl wird vom Footer-Gate akzeptiert, eine mit dem Normalschritt blockiert (Abnahme aus #513)
  - Test: tests/test_step_override_514.py::test_footer_gate_uses_step_override

- **AC-15:** Given ein `step_override`, dessen `phase` nicht zur aktuellen Phase passt oder dessen Schritt nicht zu den erlaubten Workflow-Befehlen gehört / When `next_step` läuft / Then gilt der Normalschritt
  - Test: tests/test_step_override_514.py::test_step_override_ignored_when_phase_or_command_invalid

- **AC-16:** Given ein State mit `step_override` / When ein Phasenwechsel über `record_transition` läuft (`phase`, `phase-skip`, `phase_listener` oder anderer Wechselweg) / Then ist `step_override` danach nicht mehr im State
  - Test: tests/test_step_override_514.py::test_step_override_expires_on_transition

- **AC-17:** Given ein Workflow / When `workflow.py set-field step_override …`, `set-field phase_skips …` oder `set-field reconcile_result …` läuft / Then Exit 1 und das Feld bleibt unverändert
  - Test: tests/test_step_override_514.py::test_protected_fields_reject_set_field

- **AC-18:** Given `core/commands/40-tdd-red.md` / When gelesen / Then steht dort vor dem Schreiben der Tests eine Vorprüfung „Tests schon grün“ mit dem Befehl `workflow.py phase-skip phase5_tdd_red`; `scripts/sync_skills.py --check` endet mit Exit 0
  - Test: tests/test_phase_skip_514.py::test_tdd_red_command_documents_precheck

- **AC-19:** Given die Werte `"0"`, `"000"`, `"#0"` und int `0` im State-Feld `issue_number` mit Namen `fix-12-a` / When `hook_utils.workflow_issue_number` läuft / Then `12` (Rückfall auf den Namen); Given `"007"` / Then `7`
  - Test: tests/test_issue_input_514.py::test_workflow_issue_number_requires_positive_and_normalizes

- **AC-20:** Given ein Projekt / When `workflow.py start login-neu --issue 0` läuft / Then Exit 1 und keine Workflow-Datei; Given `--issue 77` / Then Exit 0 mit `issue_number` `77`
  - Test: tests/test_issue_input_514.py::test_start_rejects_issue_zero

- **AC-21:** Given ein Projekt / When `workflow.py start w1 --issue` (ohne Wert) oder `start w1 --issue 5 --issue 6` läuft / Then jeweils Exit 1 mit Meldung und keine Workflow-Datei
  - Test: tests/test_issue_input_514.py::test_start_rejects_missing_and_duplicate_issue_value

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_phase_skip_514.py` (AC-1 bis AC-9, AC-18)
- `pytest tests/test_reconcile_514.py` (AC-10 bis AC-13)
- `pytest tests/test_step_override_514.py` (AC-14 bis AC-17)
- `pytest tests/test_issue_input_514.py` (AC-19 bis AC-21)
- Regressionslauf: `pytest tests/` (besonders `test_footer_gate_234.py`, `test_issue_number_513.py`, `test_status_note_325.py`)
- `python3 -m py_compile core/hooks/workflow.py core/hooks/hook_utils.py`
- `python3 scripts/sync_skills.py --check`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Erweiterung bestehender Muster (geprüfte Befehle statt `set-field`, #379; eine Quelle für den Schritt, #234) ohne neue Architekturform. Gewählt wurde Variante B (geprüfte Beleg-Datei, `reconcile --apply`) statt A (Freitext-Beleg, als Gate zu schwach) und C (Tests selbst ausführen, bläht die Spec-Struktur und bringt Timeouts); die Abwägung steht im Kontextdokument. Alles ist reversibel durch Entfernen der neuen Felder.

## Changelog

- 2026-12-02: Initial spec created
