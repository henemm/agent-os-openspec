---
entity_id: feat-325-ci-adversary-gate
type: feature
created: 2026-12-02
updated: 2026-12-02
status: draft
version: "1.0"
workflow: feat-325-ci-adversary-gate
tags: [adversary, ci-gate, fingerprint, hash-binding, github-actions]
test_targets: ["tests/test_ci_adversary_gate.py"]
---

# CI-Gate für den gestempelten Adversary-Nachweis (#325)

## Approval

- [ ] Approved

## Purpose

Heute prüft nur das lokale Commit-Gate (5c), ob ein Adversary-Nachweis vorliegt; wer ohne Hooks arbeitet, merged ungeprüften Code. Dieses Feature fügt ein serverseitiges Gate analog `scripts/ci_spec_gate.py` hinzu: Jeder PR mit Code-Änderung braucht einen im PR enthaltenen, gültigen Adversary-Dialog, der jede geänderte Code-Datei an den PR-Stand bindet. Die Bindung läuft über einen rebase-stabilen Änderungs-Fingerabdruck, damit ein Rebase den Nachweis nicht entwertet.

## Source

- **File:** `scripts/ci_adversary_gate.py` (neu) — **Identifier:** `main`, `check_pr`
- **File:** `core/hooks/adversary_dialog.py` — **Identifier:** neu `change_fingerprint`, Parameter für den CI-Bindungsschritt in `validate_dialog_artifact_ex`; erweitert `stamp_dialog_artifact`
- **File:** `core/hooks/bash_gate.py` — **Identifier:** Commit-Gate 5c (Hinweis auf nicht versionierten Dialog)
- **File:** `core/hooks/workflow.py` — **Identifier:** `override-ambiguous`
- **File:** `scripts/ship.py`, `setup.py` (`install_ci_gate`), `templates/ci_adversary_gate.yml` (neu), `.github/workflows/ci.yml`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `adversary_dialog.validate_dialog_artifact_ex` | function | Einzige Quelle der Dialog-Regeln (Checkliste, Mindestrunden, Verdict, Circuit Breaker); lokaler Datei-Hash-Schritt wird per Parameter durch die CI-Bindung ersetzt, keine Regelkopie |
| `adversary_dialog.dialog_verdict`, `_parse_examined_files_section` | function | Verdict und `## Geprüfte Dateien`-Block lesen |
| `adversary_dialog.stamp_dialog_artifact` | function | Schreibt künftig zusätzlich `fp:`-Zeilen im `## Prüfbasis`-Block |
| `hook_utils.is_gated_code_path` | function | Definition „Code-Datei" (identisch zum TDD-Gate) |
| `config_loader.load_config` | module | Abschnitt `ci_adversary_gate` (`enabled`, `mode`) |
| `scripts/ci_spec_gate.py` | script | Vorbild für Hook-Modul-Laden, Trailer-Regex, `--changed-files`/`--commit-message`; Sektionsliste wird ergänzt |
| git-CLI (`diff`, `merge-base`, `show`, `hash-object`, `ls-files`, `check-ignore`) | external | Änderungsmenge, Fingerabdruck, Basis-Config |
| GitHub Actions (`actions/checkout`) | external | CI-Job mit PR-Head-Checkout |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `scripts/ci_adversary_gate.py` | CREATE | CI-Gate: Änderungsmenge, Ausnahmen, Dialog- und Bindungsprüfung, Exit 0/1 |
| `templates/ci_adversary_gate.yml` | CREATE | Konsumenten-Action, Default `mode: warn` per Kommentar |
| `tests/test_ci_adversary_gate.py` | CREATE | Subprozess-Tests gegen temporäre Git-Repos plus Unit-Tests |
| `core/hooks/adversary_dialog.py` | MODIFY | `change_fingerprint`, `fp:`-Stempel, CI-Bindungsparameter |
| `core/hooks/bash_gate.py` | MODIFY | 5c: gültiger, aber nicht versionierter Dialog blockiert mit `git add <pfad>`-Hinweis |
| `core/hooks/workflow.py` | MODIFY | `override-ambiguous <grund>` schreibt Abschnitt `## Freigabe trotz AMBIGUOUS` ins Dialog-Artefakt |
| `core/hooks/config_loader.py` | MODIFY | Abschnitt `ci_adversary_gate` in Sektionsliste (Zeile 44) |
| `scripts/ci_spec_gate.py` | MODIFY | Abschnitt `ci_adversary_gate` in Sektionsliste (Zeile 91) |
| `scripts/ship.py` | MODIFY | Stagt registrierte bzw. Standard-Dialoge des aktiven Workflows mit |
| `setup.py` | MODIFY | `.gitignore`-Negation idempotent; `install_ci_gate` kopiert Gate und installiert Workflow-Vorlage |
| `.gitignore` | MODIFY | Dreierregel `!docs/artifacts/*/`, `docs/artifacts/*/*`, `!docs/artifacts/*/adversary-dialog.md` (Verzeichnis wieder öffnen, sonst greift die Datei-Negation nicht) |
| `.github/workflows/ci.yml` | MODIFY | Job `adversary-gate` (mode block) |
| `CHANGELOG.md`, `.claude-plugin/plugin.json` | MODIFY | Version 4.30.0 |

### Estimated Changes

- Files: 14
- LoC: +650/-20

## Implementation Details

**Fingerabdruck.** `change_fingerprint(path, base)` bildet sha256 über die Ausgabe von `git diff --no-color --no-ext-diff --no-renames --diff-algorithm=myers -U0 <base> -- <datei>`, nachdem alle Zeilen entfernt sind, die mit `diff --git`, `index `, `--- `, `+++ `, `@@`, `new file mode`, `deleted file mode`, `old mode`, `new mode`, `similarity` oder `rename` beginnen. Übrig bleiben nur die eigenen Änderungszeilen, unabhängig von Zeilennummern und Nachbarbereichen. Empirie: 7 echte Commits auf 3 ältere Basen umgepflanzt, Fingerabdruck in 36/36 Fällen identisch. Neue Dateien: Fingerabdruck = ganzer Inhalt.

**Stempel.** `stamp_dialog_artifact` schreibt im `## Prüfbasis`-Block je Datei `- fp:<64hex>  <pfad>`; Basis ist merge-base `origin/main` `HEAD` (wie bisher). Ohne Git oder `origin/main` entfällt der `fp:`-Eintrag (best-effort wie heute). Die lokale #289-Prüfung bleibt unverändert.

**CI-Prüfung** (`python3 scripts/ci_adversary_gate.py --base origin/main`). Änderungsmenge = Dateien gegen merge-base(`origin/<base>`, HEAD). Je Code-Datei (`is_gated_code_path`, gelöschte Dateien ausgenommen) gilt sie als gebunden, wenn ein im PR enthaltener Dialog sie im letzten `## Geprüfte Dateien`-Block führt UND (sha256 der Datei im PR-Head == Hash ODER Fingerabdruck gegen merge-base(`origin/<base>`, HEAD) == gestempelter `fp`). Die Dialog-Regeln sind die von `validate_dialog_artifact_ex`; der lokale Datei-Hash-Schritt wird durch die CI-Bindung ersetzt. Mindestrunden: `MIN_ROUNDS`, weil die CI die Risiko-Herleitung nicht sicher kennt (Entscheidung, siehe ADR-Feld). Verdict `VERIFIED`/`HOLDS`; `AMBIGUOUS` nur mit nichtleerem Abschnitt `## Freigabe trotz AMBIGUOUS`.

**Ausnahmen.** Keine Code-Datei → OK. Fast-Spec (`docs/specs/fast/`) im PR → OK. Trailer `Adversary-Gate: skip <Grund>` in irgendeinem PR-Commit → OK mit Ausgabe des Grundes; leerer Grund → blockiert. Kill-Switch `ci_adversary_gate.enabled: false`. `ci_adversary_gate.mode: warn|block` (Default `block`; `warn` gibt Befunde aus, Exit 0). Die Config wird von der Basis gelesen (`git show origin/<base>:<config>`), nicht vom PR-Head, damit ein PR sich nicht selbst freistellt; Arbeitsbaum-Fallback nur beim `--changed-files`-Testaufruf. Test-Schnittstelle: `--changed-files … --commit-message …` wie das Spec-Gate. Exit 0 = frei, 1 = blockiert.

**Versionierung des Nachweises.** `.gitignore` erhält nach `docs/artifacts/*` die Dreierregel `!docs/artifacts/*/`, `docs/artifacts/*/*`, `!docs/artifacts/*/adversary-dialog.md` (Framework; Git schließt eine Datei unter einem ignorierten Verzeichnis sonst nicht wieder ein); `setup.py` ergänzt sie idempotent in der Konsumenten-`.gitignore`. `install_ci_gate` kopiert `ci_adversary_gate.py` und installiert `templates/ci_adversary_gate.yml` als `.github/workflows/adversary-gate.yml` (nie überschreiben); Konsumenten-Default ist `warn`, Umschalten auf `block` steht als Kommentar in der Vorlage. `scripts/ship.py` stagt den registrierten bzw. Standard-Dialog des aktiven Workflows mit. Commit-Gate 5c: Ist der Dialog gültig, aber ignoriert oder untracked, blockiert der Commit mit Hinweis `git add <pfad>`; das Gate schreibt nie Dateien.

**CI-Job.** `adversary-gate` in `.github/workflows/ci.yml`: checkout mit `ref: ${{ github.event.pull_request.head.sha }}`, `fetch-depth: 0`, mode block. Fork-PRs: Das Basis-Ref muss geholt werden (`git fetch origin <base>`); dokumentiert in der Vorlage.

## Expected Behavior

- **Input:** PR-Stand (Head, Basis-Ref), Dialog-Artefakte im PR, Commit-Nachrichten, Config der Basis.
- **Output:** Exit 0 mit kurzer Begründung (Ausnahme bzw. alle Dateien gebunden) oder Exit 1 mit Liste der Befunde (je Datei bzw. Dialog-Regel); im Modus `warn` immer Exit 0.
- **Side effects:** Keine in der CI; lokal nur der erweiterte Stempel und `override-ambiguous` (schreibt in das registrierte Dialog-Artefakt).

## Known Limitations

- Das Gate prüft Form und Bindung, nicht die Echtheit: Eine Sitzung ohne Hooks kann einen Dialog fälschen. Umgehung wird sichtbar (Dialog oder Trailer im PR) und teurer, nicht unmöglich.
- Gelöschte Dateien brauchen keine Bindung.
- Fork-PRs brauchen ein geholtes Basis-Ref.
- Mindestrunden in der CI sind `MIN_ROUNDS`, auch wenn lokal eine höhere Risikostufe galt.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein PR mit Code-Änderung und ohne gültigen, gebundenen Adversary-Dialog (und ohne Trailer) wird von der CI abgewiesen; mit Dialog läuft er durch, auch nach einem Rebase auf eine neuere Hauptlinie
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given eine Code-Datei mit Änderung und ein Stempel / When `change_fingerprint` zweimal gegen unterschiedliche Basen (Rebase mit geändertem Nachbarbereich) läuft / Then ist der Fingerabdruck identisch, und bei geänderter eigener Zeile verschieden
  - Test: tests/test_ci_adversary_gate.py::test_change_fingerprint_rebase_stable
- **AC-2:** Given ein Stempelvorgang mit Git und `origin/main` / When `stamp_dialog_artifact` läuft / Then enthält `## Prüfbasis` je Datei eine Zeile `- fp:<64hex>  <pfad>`; ohne Git oder `origin/main` fehlt sie ohne Fehler
  - Test: tests/test_ci_adversary_gate.py::test_stamp_writes_fp_lines
- **AC-3:** Given ein PR mit Code-Datei, gültigem Dialog und passendem Hash / When das CI-Gate läuft / Then Exit 0
  - Test: tests/test_ci_adversary_gate.py::test_valid_dialog_passes
- **AC-4:** Given ein gültig gestempelter PR, der danach auf eine Basis mit geänderten Nachbarzeilen umgepflanzt wurde / When das CI-Gate läuft / Then Exit 0 (Bindung über `fp`)
  - Test: tests/test_ci_adversary_gate.py::test_rebase_neighbor_change_stays_green
- **AC-5:** Given ein Dialog mit passendem Stempel / When danach eine eigene Zeile der Code-Datei geändert wird / Then Exit 1
  - Test: tests/test_ci_adversary_gate.py::test_own_line_changed_blocks
- **AC-6:** Given ein PR mit Code-Änderung ohne Dialog im PR / When das CI-Gate läuft / Then Exit 1 mit Hinweis auf fehlenden Nachweis
  - Test: tests/test_ci_adversary_gate.py::test_missing_dialog_blocks
- **AC-7:** Given ein gültiger Dialog, der eine geänderte Code-Datei nicht im letzten `## Geprüfte Dateien`-Block führt / When das CI-Gate läuft / Then Exit 1 mit Nennung der Datei
  - Test: tests/test_ci_adversary_gate.py::test_unbound_file_blocks
- **AC-8:** Given ein Dialog mit Verdict BROKEN / When das CI-Gate läuft / Then Exit 1
  - Test: tests/test_ci_adversary_gate.py::test_broken_verdict_blocks
- **AC-9:** Given ein Dialog mit Verdict AMBIGUOUS / When er keinen nichtleeren Abschnitt `## Freigabe trotz AMBIGUOUS` hat / Then Exit 1; mit diesem Abschnitt Exit 0
  - Test: tests/test_ci_adversary_gate.py::test_ambiguous_requires_release_section
- **AC-10:** Given ein PR-Commit mit Trailer `Adversary-Gate: skip <Grund>` / When das CI-Gate läuft / Then Exit 0 und der Grund wird ausgegeben; bei leerem Grund Exit 1
  - Test: tests/test_ci_adversary_gate.py::test_skip_trailer_with_and_without_reason
- **AC-11:** Given ein PR mit Fast-Spec unter `docs/specs/fast/` / When das CI-Gate läuft / Then Exit 0 ohne Dialog
  - Test: tests/test_ci_adversary_gate.py::test_fast_spec_exempt
- **AC-12:** Given ein PR ohne Code-Datei (nur Doku) / When das CI-Gate läuft / Then Exit 0
  - Test: tests/test_ci_adversary_gate.py::test_docs_only_exempt
- **AC-13:** Given `ci_adversary_gate.enabled: false` in der Basis-Config / When das CI-Gate läuft / Then Exit 0 auch ohne Dialog
  - Test: tests/test_ci_adversary_gate.py::test_kill_switch
- **AC-14:** Given `mode: warn` / When Befunde vorliegen / Then werden sie ausgegeben, Exit 0; ohne Angabe gilt `block`
  - Test: tests/test_ci_adversary_gate.py::test_warn_mode_exit_zero
- **AC-15:** Given ein PR, der die Config im PR-Head auf `enabled: false` setzt, die Basis aber nicht / When das CI-Gate läuft / Then gilt die Basis-Config (Exit 1 ohne Dialog)
  - Test: tests/test_ci_adversary_gate.py::test_config_from_base_not_pr_head
- **AC-16:** Given ein gelöschte Code-Datei in der Änderungsmenge / When das CI-Gate läuft / Then braucht sie keine Bindung
  - Test: tests/test_ci_adversary_gate.py::test_deleted_file_needs_no_binding
- **AC-17:** Given Dialoge mit zu wenigen Runden oder unvollständiger Checkliste / When das CI-Gate läuft / Then Exit 1 nach denselben Regeln wie `validate_dialog_artifact_ex` (Mindestrunden `MIN_ROUNDS`)
  - Test: tests/test_ci_adversary_gate.py::test_dialog_rules_shared_with_validator
- **AC-18:** Given `workflow.py override-ambiguous <grund>` / When es ausgeführt wird / Then steht der Grund zusätzlich zum State im Abschnitt `## Freigabe trotz AMBIGUOUS` des registrierten Dialog-Artefakts
  - Test: tests/test_ci_adversary_gate.py::test_override_ambiguous_writes_section
- **AC-19:** Given eine Konsumenten-`.gitignore` / When `setup.py` zweimal läuft / Then steht die Dreierregel genau einmal darin und `git check-ignore` meldet `docs/artifacts/<wf>/adversary-dialog.md` als nicht ignoriert, andere Dateien dort weiter als ignoriert; `install_ci_gate` kopiert das Gate, installiert `adversary-gate.yml` mit Default `warn` und überschreibt eine vorhandene Datei nie
  - Test: tests/test_ci_adversary_gate.py::test_setup_gitignore_idempotent_and_workflow_install
- **AC-20:** Given ein aktiver Workflow mit registriertem oder Standard-Dialog / When `scripts/ship.py` stagt / Then ist der Dialog Teil des Commits
  - Test: tests/test_ci_adversary_gate.py::test_ship_stages_dialog
- **AC-21:** Given ein gültiger Dialog, der ignoriert oder untracked ist / When das Commit-Gate 5c läuft / Then blockiert es mit Hinweis `git add <pfad>` und schreibt selbst keine Datei
  - Test: tests/test_ci_adversary_gate.py::test_bash_gate_5c_unversioned_hint
- **AC-22:** Given das Framework-Repo / When `.github/workflows/ci.yml` und die Config-Sektionslisten gelesen werden / Then existiert der Job `adversary-gate` (Checkout `head.sha`, `fetch-depth: 0`, block) und `ci_adversary_gate` steht in `config_loader.py` und `scripts/ci_spec_gate.py`
  - Test: tests/test_ci_adversary_gate.py::test_ci_job_and_config_sections_registered

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_ci_adversary_gate.py` (Subprozess gegen temporäre Git-Repos für AC-3 bis AC-17; Unit-Tests für `change_fingerprint`, Stempel-`fp`, setup-`.gitignore`, ship-Staging, bash_gate-5c, `override-ambiguous`)
- Regressionslauf: `pytest tests/` (insbesondere `test_ci_spec_gate.py` und die Adversary-Dialog-Tests)

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Variantenwahl (B: Änderungs-Fingerabdruck statt ganzer Datei-Hash oder reiner Formalprüfung) ist hier und im Kontextdokument begründet und folgt dem bestehenden Muster „eine Regel, zwei Aufrufer" aus dem Spec-Gate; es entsteht keine neue Querschnitts-Architektur. Mindestrunden `MIN_ROUNDS` in der CI, weil die CI die Risiko-Herleitung nicht sicher kennt.

## Changelog

- 2026-12-02: Initial spec created
