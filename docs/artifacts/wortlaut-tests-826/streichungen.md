# Gestrichene Wortlaut-Tests (#826)

Grundlage: Spec `docs/specs/fast/wortlaut-tests-826.md`, Regel aus #817 (Wortlaut bleibt nur, wenn er wörtlich beim PO ankommt oder von Code gelesen wird).

## tests/test_skill_stop_instruction.py

| Test | Begründung |
|------|------------|
| `test_tdd_red_skill_no_longer_forbids_self_starting_implementation` | Verbot des alten Stop-Satzes; AC aus #147 ist dauerhaft erfüllt, der Test wäre nur noch trivial grün. |
| `test_tdd_red_command_no_longer_forbids_self_starting_implementation` | Verbot des alten Stop-Satzes; AC aus #147 ist dauerhaft erfüllt, der Test wäre nur noch trivial grün. |
| `test_fifty_implement_skill_no_longer_forbids_self_starting_validation` | Verbot des alten Stop-Satzes; AC aus #147 ist dauerhaft erfüllt, der Test wäre nur noch trivial grün. |
| `test_fifty_implement_command_no_longer_forbids_self_starting_validation` | Verbot des alten Stop-Satzes; AC aus #147 ist dauerhaft erfüllt, der Test wäre nur noch trivial grün. |
| `test_tdd_red_skill_and_command_chaining_are_identical` | Gleichheit Skill/Befehl sichert bereits der Sync-Check (`sync_skills.check()`). |
| `test_fifty_implement_skill_and_command_chaining_are_identical` | Gleichheit Skill/Befehl sichert bereits der Sync-Check (`sync_skills.check()`). |
| `test_tdd_red_chaining_instruction_is_outside_clear_checkpoint_block` | Das Checkpoint-Gerüst ist seit #740 entfernt; die Position sichert der neue Test „Kettenaufruf nach Phasenwechsel“. |
| `test_fifty_implement_chaining_instruction_is_outside_clear_checkpoint_block` | Das Checkpoint-Gerüst ist seit #740 entfernt; die Position sichert der neue Test „Kettenaufruf nach Phasenwechsel“. |
| `test_fifty_implement_command_precondition_precedes_chaining_section` | Prüfte die VERIFIED-Vorbedingung nur über Prosa-Überschriften; sie sichern die bash_gate-Verhaltenstests. |
| `test_fifty_implement_skill_precondition_precedes_chaining_section` | Prüfte die VERIFIED-Vorbedingung nur über Prosa-Überschriften; sie sichern die bash_gate-Verhaltenstests. |

Die übrigen 6 Tests der Datei (4 „enthält Chaining-Satz“ für 40/50 in Skill und Befehl, 2 Positions-Tests) sind in 4 Schnittstellen-Tests aufgegangen: `workflow.py chain <skill>` steht nach `workflow.py phase <phase>`, je Skill und Befehl.

## tests/test_skills_sync.py

| Test | Begründung |
|------|------------|
| `test_checkpoint_instruction_demands_single_emission` | Der Rückbau aus #740 ist erledigt; die Überschrift prüfen test_commands_slim_740 und test_clear_checkpoint_blocks als Parser-Anker. |

## tests/test_repo_own_aliases_147.py

| Test | Begründung |
|------|------------|
| `test_workflow_guide_no_longer_tells_po_to_type_50_implement` | Verbotswort-Test; AC-9 aus #147 ist erfüllt, der Test wäre dauerhaft trivial grün. |
| `test_workflow_guide_no_longer_calls_validation_manual` | Verbotswort-Test; AC-9 aus #147 ist erfüllt, der Test wäre dauerhaft trivial grün. |
| `test_intake_no_longer_calls_validation_manual` | Verbotswort-Test; AC-9 aus #147 ist erfüllt, der Test wäre dauerhaft trivial grün. |
