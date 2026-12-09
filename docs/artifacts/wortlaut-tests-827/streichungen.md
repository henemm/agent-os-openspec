# Gestrichene Wortlaut-Tests (#827)

Grundlage: Spec `docs/specs/fast/wortlaut-tests-827.md`, Regel aus #817 (Wortlaut bleibt nur, wenn er wörtlich beim PO ankommt oder von Code gelesen wird).

| Datei | Test | Begründung |
|-------|------|------------|
| tests/test_intake_bugs_250a1.py | `test_known_cause_means_low_uncertainty` | Prüfte eine Prosa-Bewertungsregel („Ursache bekannt … Low“), die kein Code liest; keine Schnittstelle. |
| tests/test_intake_two_tracks_254.py | `test_no_single_adversary_round_promise` | Verbot „1 Runde“; AC #254 dauerhaft erfüllt, nur noch trivial grün. Mindestrunden prüft das Verhalten von `adversary_dialog.py`. |
| tests/test_intake_two_tracks_254.py | `test_full_process_is_no_longer_a_stage_name` | Verbot „Full Process“; AC #254 erfüllt, die Typen sichert `test_exactly_two_start_blocks_with_distinct_types` (`--type`). |
| tests/test_ampel_kalibrierung_485.py | `test_po_briefer_red_reasons_closed_list` | Prosa-Regeln des Agententexts über Prosa-Anker; die Parser-Schnittstelle (`## Ampel`, `Ampel: gruen/rot`) sichert test_spec_ampel_470, das Gate-Verhalten `test_green_briefing_without_question_passes_gate`. |
| tests/test_ampel_kalibrierung_485.py | `test_po_briefer_not_red_list` | wie oben; AC #485 erfüllt. |
| tests/test_edit_gate_spec_freeze_230.py | `test_docs_updater_no_longer_promises_unconditional_spec_edit` | Den Spec-Freeze erzwingt edit_gate; belegt durch `test_edit_at_approval_blocked` / `test_edit_after_approval_blocked`. |
| tests/test_edit_gate_spec_freeze_230.py | `test_validate_command_spec_file_not_edit_target` | wie oben (Gate-Verhalten schon getestet). |
| tests/test_edit_gate_spec_freeze_230.py | `test_template_placeholder_removed` | Verbot eines alten Platzhalters; AC einmalig erfüllt. |
| tests/test_phase_listener_followlines_311.py | `test_spec_170_konsistenz_folgezeilen_tabelle_schritt6` | Wortlaut einer abgeschlossenen, historischen Spec; Folgezeilen-Verhalten testen die Listener-Tests derselben Datei. |
| tests/test_phase_listener_followlines_311.py | `test_bash_gate_kommentar_nennt_keine_festen_phrasen` | Kommentarwortlaut ist kein Verhalten. |
| tests/test_phase_listener_restrictions_277.py | `test_spec_170_schritt4_passt_zur_tabelle` | Wortlaut einer historischen Spec; Override-allein-Regel testen die Listener-Tests. |

Teilweise gestrichen (Test bleibt mit Schnittstellen-Teil): `test_no_bug_fast_track_left_in_commands_or_skills` („Manuell testen“), `test_intake_has_bug_section_before_scoring` (Überschrift, Reihenfolge, Prosa), `test_docs_have_no_bug_fast_track_left` (Prosa-Verbote), `test_intake_nennt_direkt_kriterien_und_upgrade` (Kriterien, Leitplanken), `test_befehlstexte_nennen_uebernehmen_skills_ohne_drift` („registrier“), `test_befehlstext_und_skill_synchron` (Anker „### 1a.“, „Epic“), `test_po_briefer_defines_ampel_section` (Prosa-Regeln), `test_tdd_red_command_documents_precheck` („schon grün“), `test_intake_nennt_risikofragen_und_standard` und `test_intake_process_mode_und_score_rueckfall` (Ankersatz, Tabellenkopf, Überschrift).
