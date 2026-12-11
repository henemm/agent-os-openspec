---
entity_id: feat-875-basiszweig
type: feature
created: 2026-12-11
updated: 2026-12-11
status: draft
version: "1.0"
workflow: feat-875-basiszweig
tags: [workflow, bash_gate, adversary_dialog, base_branch]
---

# Basiszweig je Workflow (Issue #875, Schritt 1 von Variante D)

## Approval

- [ ] Approved

## Purpose

Jeder Workflow bekommt einen eigenen Basiszweig (State-Feld `base_branch`, Vorgabe `origin/main`), der beim Start gesetzt und danach nicht still änderbar ist. Die Commit-Sperre (bash_gate 5b) und die Prüfbasis (adversary_dialog) verwenden diesen Zweig statt des fest verdrahteten `origin/main`; so lässt sich parallel auf main und auf einem Integrationszweig im selben Repo arbeiten.

Schritt 2 (Issue #876: `scripts/ship.py`, `core/commands/60-validate.md`, `core/commands/70-deploy.md`, `_reconcile_spec_in_main`) ist ausdrücklich nicht Teil dieser Spec.

## Source

- **File:** `core/hooks/hook_utils.py`, `core/hooks/bash_gate.py`, `core/hooks/adversary_dialog.py`, `core/hooks/workflow.py`
- **Identifier:** `workflow_base_ref`, `normalize_base_ref` (neu, hook_utils); Gate 5b und `_commit_change_set` (bash_gate); `_review_base`, `_phase8_base` (adversary_dialog); `cmd_start`, `cmd_set_base` (neu), `_SET_FIELD_PROTECTED` (workflow)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `hook_utils._observable_base` | function | Muster für einen Basiszweig-Helfer (kennt `observable_surface.base_branch`) |
| `workflow.py` State und `phase_log` | module | Ablage von `base_branch` und Protokoll der Änderung |
| `workflow._SET_FIELD_PROTECTED` | constant | Schutz gegen stilles Überschreiben per `set-field` |
| `workflow._phase8_base` | function | wird auch von `workflow.py` (Z. 3676–3686) aufgerufen, muss konsistent bleiben |
| `git` (`fetch`, `rev-parse`, `rev-list`, `check-ref-format`) | external | Existenz- und Rückstandsprüfung |
| `tests/test_bash_gate_merge_head_352.py`, `tests/test_adversary_rebase_289.py` | tests | Muster für die neuen Tests |

## Scope

- **Affected Files:**
  - `core/hooks/hook_utils.py` (MODIFY): Helfer `workflow_base_ref(wf)`, `normalize_base_ref(name)`
  - `core/hooks/bash_gate.py` (MODIFY): Gate 5b (~Z. 2528–2570) und `_commit_change_set` (~Z. 1838)
  - `core/hooks/adversary_dialog.py` (MODIFY): `_review_base(top, wf=None)` (Z. 845, Aufrufer Z. 924/951), `_phase8_base` (Z. 1534), Text Z. 1405
  - `core/hooks/workflow.py` (MODIFY): `start --base`, `START_USAGE`, Setzen des Felds neben `base_commit` (Z. 3983), Befehl `set-base`, `_SET_FIELD_PROTECTED` (Z. 4524)
  - `tests/test_base_branch_875.py` (CREATE): Tests zu allen ACs
- **Nicht im Scope (Issue #876):** `scripts/ship.py`, `core/commands/60-validate.md`, `core/commands/70-deploy.md`, `_reconcile_spec_in_main`
- **Estimated Changes:** 4 App-Dateien, ~160–200 LoC, plus Tests

## Implementation Details

Entscheidungen aus der Analyse (wörtlich übernommen):

1. **State-Feld `base_branch`**, Vorgabe `origin/main` bei fehlendem Feld (alte States ohne Migration). Helfer `workflow_base_ref(wf)` und `normalize_base_ref(name)` in `hook_utils.py`.
2. **Eingabe:** `start --base <zweig>`; ergänzt zu `origin/<name>`; erlaubt `^origin/[A-Za-z0-9][A-Za-z0-9._/-]*$`, kein `..`, `//`, `@{`, Ende `/`/`.`/`.lock`, max. 200 Zeichen; zusätzlich `git check-ref-format --branch`; git-Aufrufe mit `--end-of-options`/voller Ref.
3. **Schutz:** `base_branch` in `_SET_FIELD_PROTECTED`. Nachsetzen nur über `workflow.py set-base origin/<zweig>` (prüft Existenz per `rev-parse --verify`, protokolliert alt/neu/Zeit im phase_log). Verweigert, wenn schon ein Adversary-Stempel existiert, außer `--force <grund>`. Neustart nur Notweg (verliert Phase, Freigabe, Aktivminuten).
4. **bash_gate 5b:** `git fetch origin <zweig>`; danach `rev-parse --verify -q refs/remotes/origin/<zweig>`. Ref fehlt (bei explizit gesetzter Basis) -> BLOCK mit Zweigname; Ref da, fetch fehlgeschlagen/Timeout -> mit lokaler Ref weiter (kein Netz = kein Block). Ohne `base_branch` altes Verhalten (keine neue Existenzprüfung). Alle Meldungen (Rückstand, Merge-Fall, Rebase-Hinweis) mit Zweignamen aus dem Helfer. Gleiches in `_commit_change_set` (Z. 1838).
5. **adversary_dialog:** `_review_base(top, wf=None)` (Aufrufer Z. 924/951 reichen wf durch), `_phase8_base` nutzt `workflow_base_ref(wf)`, Text Z. 1405. Der Aufruf in `workflow.py` Z. 3676–3686 wird auf Konsistenz geprüft.
6. **Tests (RED zuerst):** die vier Fertig-Kriterien plus Validierung, `set-base`-Schutz, altes State ohne Feld.

Die Details der Helfer und Meldungstexte stehen im Kontextdokument `docs/context/feat-875-basiszweig.md`.

## Expected Behavior

- **Input:** `workflow.py start <name> --base <zweig>` (optional); später `workflow.py set-base origin/<zweig> [--force <grund>]`.
- **Output:** Commit-Sperre und Prüfbasis arbeiten gegen `origin/<zweig>`; Meldungen nennen den tatsächlichen Zweignamen.
- **Side effects:** Feld `base_branch` im Workflow-State; Eintrag im `phase_log` bei `set-base`.

## Known Limitations

- Offline und nie gefetchter Basiszweig blockiert (gewollt, die Meldung nennt das).
- Zwischenzustand bis Issue #876: `ship.py`, `60-validate.md`, `70-deploy.md` und `_reconcile_spec_in_main` kennen den Basiszweig noch nicht und nutzen weiter `origin/main`.
- Neustart eines Workflows ist nur Notweg (verliert Phase, Freigabe, Aktivminuten).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein Workflow mit `--base <zweig>` kann committen, solange er nicht hinter `origin/<zweig>` liegt, und wird sonst mit dem richtigen Zweignamen blockiert
- [ ] Ein laufender Workflow lässt sich per `workflow.py set-base origin/<zweig>` protokolliert umstellen
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein Workflow mit `base_branch=origin/<zweig>`, der nicht hinter `origin/<zweig>` liegt / When ein Commit versucht wird / Then lässt Gate 5b den Commit zu, auch wenn er hinter `origin/main` läge.
  - Test: tests/test_base_branch_875.py::test_commit_allowed_when_not_behind_base_branch
- **AC-2:** Given ein Workflow mit `base_branch=origin/<zweig>`, der hinter diesem Zweig liegt / When ein Commit versucht wird / Then blockt Gate 5b und die Meldung nennt `origin/<zweig>` statt `origin/main`.
  - Test: tests/test_base_branch_875.py::test_commit_blocked_behind_base_branch_names_branch
- **AC-3:** Given ein Workflow ohne Basiszweig-Angabe / When Commit-Sperre und Prüfbasis laufen / Then wirken sie unverändert gegen `origin/main`, ohne zusätzliche Existenzprüfung.
  - Test: tests/test_base_branch_875.py::test_default_without_base_uses_origin_main
- **AC-4:** Given ein explizit gesetzter Basiszweig, dessen Ref `refs/remotes/origin/<zweig>` nicht existiert / When ein Commit versucht wird / Then blockt Gate 5b mit dem Zweignamen in der Meldung.
  - Test: tests/test_base_branch_875.py::test_missing_base_branch_blocks
- **AC-5:** Given ein vorhandener Basiszweig, aber ein fehlgeschlagener oder zeitüberschrittener `git fetch` / When ein Commit versucht wird / Then wird mit der lokalen Ref weitergeprüft und nicht blockiert (kein Netz ist nicht Zweig fehlt).
  - Test: tests/test_base_branch_875.py::test_fetch_failure_with_local_ref_does_not_block
- **AC-6:** Given eine ungültige Eingabe wie `a..b`, `x//y`, `x@{1}`, Ende `/`, `.` oder `.lock`, mehr als 200 Zeichen oder Leerzeichen / When `start --base` oder `set-base` aufgerufen wird / Then wird sie abgelehnt und der State nicht verändert.
  - Test: tests/test_base_branch_875.py::test_base_input_validation_rejects_invalid
- **AC-7:** Given die Eingabe `start --base feature-x` / When der Workflow startet / Then steht im State `base_branch` mit dem Wert `origin/feature-x`.
  - Test: tests/test_base_branch_875.py::test_start_base_normalizes_to_origin_prefix
- **AC-8:** Given ein laufender Workflow ohne Adversary-Stempel / When `workflow.py set-base origin/<zweig>` aufgerufen wird / Then prüft der Befehl die Existenz per `rev-parse --verify`, setzt das Feld und protokolliert alten und neuen Wert samt Zeit im `phase_log`; bei nicht vorhandenem Zweig wird verweigert.
  - Test: tests/test_base_branch_875.py::test_set_base_checks_existence_and_logs_phase_log
- **AC-9:** Given ein Workflow mit vorhandenem Adversary-Stempel / When `set-base` ohne `--force` aufgerufen wird / Then wird verweigert; mit `--force <grund>` greift die Änderung und der Grund steht im `phase_log`.
  - Test: tests/test_base_branch_875.py::test_set_base_refused_after_adversary_stamp_unless_force
- **AC-10:** Given ein Aufruf von `workflow.py set-field base_branch <wert>` / When der Befehl läuft / Then wird er abgewiesen, weil `base_branch` in `_SET_FIELD_PROTECTED` steht.
  - Test: tests/test_base_branch_875.py::test_set_field_protects_base_branch
- **AC-11:** Given ein alter State ohne Feld `base_branch` / When `workflow_base_ref(wf)` aufgerufen wird / Then liefert er `origin/main`, ohne dass der State migriert werden muss.
  - Test: tests/test_base_branch_875.py::test_old_state_without_field_defaults_to_origin_main
- **AC-12:** Given ein Workflow mit gesetztem Basiszweig / When `_review_base(top, wf)` und `_phase8_base(wf, top)` die Prüfbasis bestimmen / Then verwenden beide `origin/<zweig>`, und ohne `wf` bleibt `_review_base` bei `origin/main`.
  - Test: tests/test_base_branch_875.py::test_adversary_review_base_uses_workflow_base

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden, RED zuerst):
- `pytest tests/test_base_branch_875.py`
- Regression: `pytest tests/test_bash_gate_merge_head_352.py tests/test_adversary_rebase_289.py tests/test_adversary_coverage_gate_259.py tests/test_merge_continue_gate_355.py tests/test_banner_behind_origin_185.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Erweiterung des bestehenden Workflow-State um ein Feld samt Helfer, ohne neue Architekturgrenze. Die Wahl Variante D (State-Feld in zwei Schritten) statt Projekt-Config ist im Kontextdokument begründet.

## Changelog

- 2026-12-11: Initial spec created
