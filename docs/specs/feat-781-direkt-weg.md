---
entity_id: feat-781-direkt-weg
type: feature
created: 2026-12-07
updated: 2026-12-07
status: draft
version: "1.0"
workflow: direkt-weg-kleinaufgaben
tags: [intake, workflow, direkt, fast-track, token-haushalt, epic-734]
---

# Weg „Direkt“ für kleine Aufgaben (Issue #781, Epic #734)

## Approval

- [ ] Approved

## Purpose

Kleine Aufgaben (eine Code-Datei oder nur Doku/Konfiguration, höchstens etwa 30 Zeilen, kein Risiko) laufen künftig in einem dritten Weg „Direkt“: eine Sitzung, Änderung, Tests, Auslieferung, ohne Spec, Briefing, Freigabe, RED-Artefakt, Adversary und Übergaben. Die Leitplanken gegen Versehen (Secrets, Rückstand zu `origin/main`, Testlauf-Stempel, Stop-Lock) bleiben, eine zu groß gewordene Aufgabe lässt sich ohne Arbeitsverlust auf Fast Track hochstufen, und der Token-Report zeigt je Issue, welcher Weg lief (Epic #734: Prozess nach Risiko, Token-Haushalt als Zielgröße).

## Source

- **File:** `core/hooks/workflow.py`, `core/hooks/bash_gate.py`, `scripts/token_report.py`, `core/commands/00-intake.md`
- **Identifier:** `cmd_start`, `_validate_transition`, `next_step`, `_plan_lines`, neues `cmd_upgrade`; `_require_qa_run_stamp`, `_merge_riegel`, Block 5c (Adversary-Verdikt vor Commit); `collect_issues`/`_issue_table`; Track-Regel und Start-Block in `/00-intake`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/hooks/workflow.py::_final_loc` (:3475) | function | Hinzugefügte Zeilen seit Phase-8-Basis als `(prod, test)`; Grundlage der 30-Zeilen-Grenze |
| `core/hooks/workflow.py::qa_run_stamp_problem`, `_evidence_reason`, `post_merge_problem` | function | Phase-8-Schwanz des Fast-Zweigs (:3285-3287), gilt unverändert auch für `direct` |
| `core/hooks/workflow.py::_check_set_field_type` (:4366) | function | Lehnt unbekannte `workflow_type`-Werte ab; bleibt Sperre für `set-field workflow_type direct` |
| `core/hooks/workflow.py::_archive_dir` (:2000), `_workflows_dir` | function | Ablage aktiver und archivierter Workflow-Zustände; Quelle der Weg-Spalte |
| `core/hooks/edit_gate.py` | module | Unverändert: RED-Pflicht (:1176) entfällt über `red_test_done=True`, AC-Check (:821) und Spec-Freeze (:1069-1080) greifen ohne `spec_file` nicht |
| `core/hooks/adversary_dialog.py::_FAST_TRACK_TYPES` (:1083) | constant | Unverändert: nur im Adversary-Nachweis genutzt, den `direct` nie erreicht |
| `core/hooks/phase_listener.py`, `core/hooks/post_bash.py` | module | Unverändert, typunabhängig (Stop-Lock :380-462) |
| `scripts/sync_skills.py` | script | Erzeugt `skills/00-intake/SKILL.md`; `--check` prüft den Gleichstand |
| `tests/test_intake_two_tracks_254.py` | test | Prüft heute genau zwei Start-Typen; wird bewusst auf drei angepasst |
| `tests/test_commands_slim_740.py` | test | Byte-Budget des Intake-Texts, muss grün bleiben |
| `tests/test_fast_track_standard_742.py`, `test_set_field_gate_keys_379.py`, `test_ci_nachweis_444.py`, `test_qa_run_require_404.py`, `test_adversary_coverage_gate_259.py`, `test_po_briefing_gate.py`, `test_token_report.py` | test | Regression der berührten Gates und des Reports |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/workflow.py | MODIFY | Typ `direct` in `cmd_start`, Direkt-Zweig in `_validate_transition` mit 30-Zeilen-Grenze, `next_step` und Planansicht für `direct`, neuer Befehl `upgrade` (+ Eintrag in `COMMANDS`) |
| core/hooks/bash_gate.py | MODIFY | Drei Typprüfungen von `== "feature-fast"` auf `in ("feature-fast", "direct")` (:1868, :2211, :2580) |
| scripts/token_report.py | MODIFY | Spalte „Weg“ in der Issue-Tabelle, gelesen aus Workflow-Zustandsdateien inkl. `_archive` |
| core/commands/00-intake.md | MODIFY | Kriterien für „Direkt“, Vorschlagszeile, dritter Start-Block, Leitplanken-Satz |
| skills/00-intake/SKILL.md | MODIFY | Generat via `python3 scripts/sync_skills.py` |
| tests/test_direct_track_781.py | CREATE | Tests zu den Acceptance Criteria |
| tests/test_intake_two_tracks_254.py | MODIFY | AC-3 dort: drei Start-Typen statt zwei |
| CHANGELOG.md | MODIFY | Eintrag 4.46.0 |
| .claude-plugin/plugin.json, CLAUDE.md | MODIFY | Version 4.46.0 |

Bewusst nicht geändert: `core/hooks/edit_gate.py`, `core/hooks/adversary_dialog.py`, `core/hooks/phase_listener.py`, `core/hooks/post_bash.py` (Begründung unter Dependencies und Implementation Details, Punkt 6).

### Estimated Changes

- Files: 1 neu, 4 App-Dateien geändert (dazu Generat, Test-Anpassung, CHANGELOG, Version)
- LoC: ca. +65 `workflow.py`, +5/-3 `bash_gate.py`, +35 `token_report.py`, +15 `00-intake.md`; ca. +180 Test

## Implementation Details

**1. Typ `direct` beim Start (`workflow.py::cmd_start`, :3714-3790).** Die Typprüfung (:3753) akzeptiert `feature`, `feature-fast` und `direct`; die Fehlermeldung nennt alle drei. `--type bug` bleibt abgelehnt (:3749). Für `direct` gilt wie für Fast (:3771) `red_test_done = True`; der Startzustand ist `phase6_implement` (`_log_phase_transition(data, "phase6_implement")`). `base_commit`, Issue-Nummer, `--score` und die Registrierung am Issue (`_claim_on_start`) laufen wie bei den anderen Typen. Die Startausgabe trägt den Hinweis ` [DIREKT → phase6_implement]`. Aufruf: `python3 .claude/hooks/workflow.py start <name> --type direct --issue <N> --score <S>`.

**2. Übergang zu Phase 8 (`_validate_transition`, :3262).** Neuer Zweig vor dem Fast-Zweig für `workflow_type == "direct"`:
- Unbekanntes Ziel → „Unknown phase“ wie bisher.
- Ziele außer `phase6_implement` und `phase8_complete` → Ablehnung mit dem Hinweis, dass der Direkt-Weg nur diese beiden Phasen kennt und für Spec oder Prüfung `workflow.py upgrade` gilt.
- Ziel `phase8_complete`: zuerst die Größengrenze. Konstante `DIRECT_MAX_LOC = 30`. `_final_loc(data)` liefert `(prod, test)`; ist `prod > DIRECT_MAX_LOC`, lautet die Meldung sinngemäß „Direkt-Weg: <prod> Zeilen App-Code hinzugefügt, Grenze 30. Hochstufen: workflow.py upgrade“. Testzeilen zählen nicht (gleiche Muster wie `_final_loc`). Liefert `_final_loc` `None` (keine auflösbare Basis), gilt die Grenze als nicht messbar und blockt nicht (Leitplanke gegen Versehen, keine Abwehr). Danach derselbe Schwanz wie im Fast-Zweig (:3285-3287): `qa_run_stamp_problem(data) or _evidence_reason(target, data) or post_merge_problem(data)`.
- Spec-, ADR-, Briefing- und Freigabeprüfung entfallen im Direkt-Zweig.

**3. Nächster Schritt und Planansicht.** `next_step` (:296): bei `phase6_implement` und `workflow_type == "direct"` ein Freitext-Schritt (Konstante `DIRECT_STEP`), sinngemäß „Änderung und Tests (qa_gate.py --run), dann workflow.py phase phase8_complete“; Freitext wird von `expected_footer_command` (:350) bereits unverändert durchgereicht. Planansicht: `PLAN_STEPS_DIRECT` mit den Schritten 6 (Implement) und 8 (Fertig), plus die vorhandene Auslieferungszeile; `_plan_lines` (:777) und die zweite Auswahlstelle (:1118) wählen sie bei `direct`. Spec (3), Freigabe (4), TDD-RED (5), Adversary (6b) und Validierung (7) erscheinen nicht.

**4. Hochstufen (`workflow.py upgrade`, neues `cmd_upgrade`).** Nur für den aktiven Workflow mit `workflow_type == "direct"`, sonst Exit 1 mit Meldung und unverändertem Zustand. Setzt `workflow_type = "feature-fast"`, `upgraded_from = "direct"`, `current_phase = "phase3_spec"` (mit `_log_phase_transition`), schreibt atomar und meldet `herdr report`. `base_commit`, `red_test_done`, Issue-Nummer und Arbeitsbaum bleiben unangetastet (der Befehl ruft kein Git auf). Ausgabe: `UPGRADED=feature-fast` und `NEXT=/30-write-spec`. `set-field workflow_type direct` bleibt abgelehnt, weil `_check_set_field_type` (:4366) nur `feature` und `feature-fast` kennt; dieser Pfad wird nicht erweitert.

**5. bash_gate (`core/hooks/bash_gate.py`).** An drei Stellen wird die Typprüfung auf `in ("feature-fast", "direct")` erweitert: QA-Stempel ab Phase 8 (`_require_qa_run_stamp`, :1868), Merge-Riegel #444 (`_merge_riegel`, :2211), Adversary-Verdikt vor Commit (Block 5c, :2580). Rebase-Gate (:2565), Secrets Guard und Stop-Lock bleiben unverändert und gelten damit auch für `direct`.

**6. Bewusst nicht geändert.** `edit_gate.py`: RED-Pflicht (:1167-1182) ist über `red_test_done=True` erfüllt, AC-Check und Spec-Freeze greifen ohne `spec_file` nicht. `adversary_dialog.py`: `_FAST_TRACK_TYPES` (:1083) wird nur im Adversary-Nachweis gelesen, den `direct` nie anfordert. Keine Pfadsperre für `core/hooks/`: Gate-Logik ist laut Intake-Risikofrage „Sicherheit = Ja“ und damit voller Prozess; eine zusätzliche Sperre wäre neue Abwehr (Leitlinie #734, Punkt 4).

**7. Token-Report (`scripts/token_report.py`).** Neue Funktion `issue_ways(workflow_dirs)` liest alle `*.json` in den übergebenen Ordnern und deren `_archive`-Unterordner, ermittelt je Datei die Issue-Nummer (Feld `issue_number`, sonst Namensregel wie `issue_number_from_name`) und den Weg: `direct` → „Direkt“, `feature-fast` → „Fast“ (mit `upgraded_from == "direct"` → „Direkt→Fast“), `feature` → „Voll“. Mehrere Workflows zu einem Issue werden mit „/“ verbunden (sortiert, ohne Dubletten); kein Workflow → „–“. Unlesbare Dateien werden übersprungen. Neue Option `--workflows DIR` (mehrfach erlaubt), Standard `.claude/workflows` im aktuellen Projekt, falls vorhanden. `_issue_table` (:297) bekommt die Spalte „Weg“ direkt nach „Issue“, in Text- und Markdown-Ausgabe; die Zeile „nicht zuordenbar“ trägt „–“.

**8. Intake (`core/commands/00-intake.md`).** Nach der Risikotabelle eine Regel: „Direkt“, wenn alle drei Risikofragen Nein UND höchstens eine Code-Datei (oder nur Doku/Konfiguration) UND höchstens etwa 30 Zeilen UND nichts in `core/hooks/`. Im Ausgabeformat (Step 2) steht der Weg mit einem Satz Begründung (`→ **Direkt** — <Grund>`). Step 3 bekommt den dritten Start-Block `python3 .claude/hooks/workflow.py start [name] --type direct --issue <N> --score <S>   # Direkt` und den Hinweis: danach ändern, `qa_gate.py --run`, `workflow.py phase phase8_complete`, ausliefern; wird es größer, `workflow.py upgrade`. Der Leitplanken-Satz (:94) nennt für Direkt: Rebase-Gate, Secrets Guard, Testlauf-Stempel, Stop-Lock. Byte-Budget aus #740 bleibt eingehalten. Danach `python3 scripts/sync_skills.py`.

**9. Nachziehen.** CHANGELOG-Eintrag 4.46.0 (Minor: neuer Weg, kein Breaking Change; bestehende Workflows und Typen bleiben gültig), Version in `.claude-plugin/plugin.json` und `CLAUDE.md`.

## Expected Behavior

- **Input:** `workflow.py start <name> --type direct …`; Phasenwechsel nach `phase8_complete`; `workflow.py upgrade`; Git-Befehle unter bash_gate; `token_report.py` mit Workflow-Ordner.
- **Output:** Direkt-Workflow steht nach dem Start in `phase6_implement`; Phase 8 ist ohne Spec, Briefing, Freigabe und Adversary erreichbar, solange Testlauf-Stempel, Nachweis und Zeilengrenze stimmen; `upgrade` führt nach `phase3_spec` im Fast Track; der Report zeigt je Issue den Weg.
- **Side effects:** `upgrade` schreibt nur den Workflow-Zustand. Der Report liest Zustandsdateien nur.

## Known Limitations

- Die Einstufung „Direkt“ bleibt eine Anweisung an das Modell; der Hook prüft nur die Zeilengrenze beim Abschluss, nicht Dateizahl oder Pfade.
- Die Grenze greift erst beim Übergang nach Phase 8, nicht beim einzelnen Edit (Frühwarnung siehe Alternative V5).
- Ist die Phase-8-Basis nicht auflösbar, ist die Grenze nicht messbar und blockt nicht.
- Die Weg-Spalte kennt nur Workflows, deren Zustandsdateien im gelesenen Ordner liegen; Cloud-Sitzungen ohne lokale Zustandsdatei erscheinen mit „–“.

## Alternativen

- **V3 – kein Workflow, nur Intake-Entscheid:** Kleinaufgaben liefen ohne aktiven Workflow mit einer Ausnahme im Edit-Gate (etwa 3–4 Dateien, ~80 Zeilen). Verworfen, weil Stop-Lock, Testlauf-Stempel, `base_commit` und die Zuordnung im Token-Report am Workflow-Zustand hängen: Leitplanken und Weg-Anzeige fielen weg. Gekippt würde die Entscheidung „Code-Edits nur mit aktivem Workflow“.
- **V5 – V2 plus Frühwarnung beim Edit** (`loc_limit_override=30` im Edit-Gate): warnt früher, sieht aber nur unkommittierte Änderungen und bringt eine fünfte App-Datei (`edit_gate.py`) über die Scoping-Grenze. Verworfen; bei Bedarf als eigenes Issue nach der Nachmessung.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt (Ausnahme AC-13: Messbeleg nach Auslieferung)
- [ ] Eine kleine Aufgabe läuft in einer Sitzung vom Start bis zum Abschluss ohne Spec, Briefing, Freigabe und Prüf-Agent; wird sie zu groß, führt `workflow.py upgrade` ohne Arbeitsverlust in den Fast Track
- [ ] Der Token-Report zeigt je Issue den Weg
- [ ] Version 4.46.0 ist veröffentlicht
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein Projekt ohne Workflow / When `workflow.py start x --type direct --issue 781` läuft / Then steht der Zustand auf `workflow_type: direct`, `current_phase: phase6_implement`, `red_test_done: true`, `base_commit` gesetzt, und die Ausgabe nennt den Direkt-Weg; `--type bug` bleibt abgelehnt und die Fehlermeldung für einen unbekannten Typ nennt `direct`
  - Test: `tests/test_direct_track_781.py::test_start_direct_setzt_phase6_und_red`
- **AC-2:** Given ein Direkt-Workflow ohne `spec_file`, ohne Briefing, ohne Freigabe und ohne Adversary-Verdikt, mit gültigem Testlauf-Stempel, Nachweis, Post-Merge-Zustand und `_final_loc` = (20, 200) / When nach `phase8_complete` gewechselt wird / Then ist der Übergang erlaubt; der Weg braucht keine Übergabe: der Wechsel phase6→phase8 ist ein einziger Schritt ohne Zwischenphase, und der Direkt-Schritt aus `next_step` (phase6) nennt weder `chain` noch `handoff` (die Sitzung liefert in einem Zug aus)
  - Test: `tests/test_direct_track_781.py::test_direkt_durchlauf_bis_phase8_ohne_spec_briefing_freigabe`
- **AC-3:** Given ein Direkt-Workflow, dem der Testlauf-Stempel (bzw. der Nachweis) fehlt / When nach `phase8_complete` gewechselt wird / Then wird abgelehnt mit der Meldung aus `qa_run_stamp_problem` bzw. `_evidence_reason`
  - Test: `tests/test_direct_track_781.py::test_phase8_schwanz_gilt_fuer_direkt`
- **AC-4:** Given ein Direkt-Workflow mit `_final_loc` = (31, 0) / When nach `phase8_complete` gewechselt wird / Then wird abgelehnt, die Meldung nennt 31, die Grenze 30 und `workflow.py upgrade`; mit (30, 500) und mit `None` ist der Übergang erlaubt
  - Test: `tests/test_direct_track_781.py::test_grenze_30_zeilen_app_code`
- **AC-5:** Given ein Direkt-Workflow / When nach `phase3_spec`, `phase4_approved`, `phase5_tdd_red`, `phase6b_adversary` oder `phase7_validate` gewechselt wird / Then wird abgelehnt mit Hinweis auf `workflow.py upgrade`
  - Test: `tests/test_direct_track_781.py::test_direkt_kennt_nur_phase6_und_phase8`
- **AC-6:** Given ein Direkt-Workflow in `phase6_implement` mit geänderter Datei im Arbeitsbaum / When `workflow.py upgrade` läuft / Then gilt `workflow_type: feature-fast`, `upgraded_from: direct`, `current_phase: phase3_spec`, `base_commit` und `red_test_done` sind unverändert, die geänderte Datei ist unverändert, die Ausgabe enthält `NEXT=/30-write-spec`; bei einem Workflow vom Typ `feature` oder `feature-fast` endet `upgrade` mit Exit 1 und unverändertem Zustand
  - Test: `tests/test_direct_track_781.py::test_upgrade_ohne_arbeitsverlust`, `tests/test_direct_track_781.py::test_upgrade_nur_fuer_direkt`
- **AC-7:** Given ein Workflow vom Typ `feature` oder `feature-fast` / When `workflow.py set-field workflow_type direct` läuft / Then wird abgelehnt (Exit ungleich 0) und der Typ bleibt unverändert
  - Test: `tests/test_direct_track_781.py::test_set_field_direct_abgelehnt`
- **AC-8:** Given ein Direkt-Workflow in `phase6_implement` / When `next_step` und die Planansicht abgefragt werden / Then liefert `next_step` den Direkt-Schritt (nicht `/50-implement`), und der Plan zeigt Implement und Fertig, aber weder Spec, Freigabe, TDD-RED, Adversary noch Validierung
  - Test: `tests/test_direct_track_781.py::test_next_step_und_plan_fuer_direkt`
- **AC-9:** Given ein aktiver Direkt-Workflow in `phase6_implement` ohne Adversary-Verdikt / When bash_gate einen `git commit` und einen Merge-Befehl (`gh pr merge`) prüft / Then blockt weder Block 5c noch der Merge-Riegel #444; derselbe Aufbau mit `workflow_type: feature` blockt weiterhin
  - Test: `tests/test_direct_track_781.py::test_bash_gate_commit_und_merge_ohne_verdikt`
- **AC-10:** Given ein Direkt-Workflow in `phase8_complete` mit `qa_gate.require_run: true` und ungültigem Testlauf-Stempel / When bash_gate einen `git commit` prüft / Then wird blockiert (Testlauf-Stempel gilt wie im Fast Track); ein aktiver Stop-Lock blockt Bash auch im Direkt-Weg
  - Test: `tests/test_direct_track_781.py::test_leitplanken_bleiben_fuer_direkt`
- **AC-11:** Given ein Workflow-Ordner mit Zustandsdateien vom Typ `direct`, `feature-fast` mit `upgraded_from: direct`, `feature` (teils im Unterordner `_archive`) und einer unlesbaren Datei / When `token_report.py --workflows <ordner>` in Text- und Markdown-Ausgabe läuft / Then hat die Issue-Tabelle die Spalte „Weg“ mit „Direkt“, „Direkt→Fast“ bzw. „Voll“, „–“ für Issues ohne Workflow und für „nicht zuordenbar“, und die unlesbare Datei bricht nichts ab
  - Test: `tests/test_direct_track_781.py::test_token_report_spalte_weg`
- **AC-12:** Given der Befehlstext `core/commands/00-intake.md` und der Skill / When sie geprüft werden / Then enthalten sie genau drei Start-Blöcke mit den Typen `direct`, `feature`, `feature-fast`, die Direkt-Kriterien (alle Risikofragen Nein, höchstens eine Code-Datei oder nur Doku/Konfiguration, etwa 30 Zeilen, nichts in `core/hooks/`) den Hinweis auf `workflow.py upgrade` und die Vorschlagszeile `→ **Direkt** — <Grund in einem Satz>` (die Einstufung selbst bleibt eine Modellanweisung, geprüft wird der Befehlstext); die Skills sind synchron, das Byte-Budget aus #740 hält
  - Test: `tests/test_direct_track_781.py::test_intake_nennt_direkt_kriterien_und_upgrade`, `tests/test_intake_two_tracks_254.py::test_exactly_two_start_blocks_with_distinct_types` (angepasst auf drei Typen), `tests/test_intake_two_tracks_254.py::test_generated_skills_are_in_sync`, `tests/test_commands_slim_740.py`
- **AC-13:** Given Version 4.46.0 ist ausgeliefert und mindestens ein Issue lief im Direkt-Weg / When `scripts/token_report.py --since <Auslieferung> --md` läuft / Then zeigt die Issue-Tabelle dieses Issue mit Weg „Direkt“ und seinen Neu-Tokens; der Auszug steht im Abschlusskommentar zu #781 und als Nachmessung im Epic #734 neben dem Fast-Median (968.610 Neu-Tokens je Issue, Report vom 2026-12-06)
  - Test: kein automatischer Test; Messbeleg nach Auslieferung (Kommentar an #734 mit Report-Auszug)

> Die Test-Zuordnung wird **bei der Spec-Erstellung** eingetragen, nicht nachträglich:
> Nach der Freigabe ist diese Datei eingefroren (#230) — jede Änderung verschiebt den
> PO-Briefing-Hash und blockt den Workflow-Abschluss. Stimmt der Testname später nicht
> mehr, gehört die Korrektur in die TDD-RED-Artefakte (`workflow.py add-artifact`),
> nicht in diese Datei.

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_direct_track_781.py` (neu, AC-1 bis AC-12)
- `pytest tests/test_intake_two_tracks_254.py tests/test_commands_slim_740.py` (angepasst bzw. Regression, AC-12)
- Regression der berührten Gates und des Reports: `pytest tests/test_fast_track_standard_742.py tests/test_set_field_gate_keys_379.py tests/test_ci_nachweis_444.py tests/test_qa_run_require_404.py tests/test_adversary_coverage_gate_259.py tests/test_po_briefing_gate.py tests/test_token_report.py tests/test_skills_sync.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** „Direkt“ ist eine weitere Stufe des bestehenden Fast-Track-Musters (#254, #742): Typ in `cmd_start`, gezielte Zweige mit Typprüfung in den Gates. Es entsteht kein neues Architekturmuster; die Richtung (Prozess nach Risiko, keine neue Abwehr) ist durch die Leitlinie des Epics #734 bereits entschieden.

## Changelog

- 2026-12-07: Initial spec created
