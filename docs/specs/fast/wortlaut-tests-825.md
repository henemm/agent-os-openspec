# Mini-Spec: wortlaut-tests-825 (Issue #825)

28 Testfunktionen in 14 Dateien (Autonomie-Kette, Übergabe, herdr, Kontext) prüfen
Prosa-Wortlaut in Befehls- und Doku-Texten (Prosa-Überschriften als Anker, Satz-Phrasen,
Zeichenfenster, Prosa-Verbote) und brechen bei harmlosen Umformulierungen. Folge aus #817
(Kategorie C der Bestandsliste `docs/tests/wortlaut-inventar-817.md`), Teil von Epic #734.
Entscheidung je Test steht in der Spalte „Vorschlag“ der Bestandsliste; diese Spec übernimmt
sie. Vorbild: #823 (`docs/specs/fast/wortlaut-tests-823.md`).

## Scope

- In: die 28 Testfunktionen aus Issue #825 (Liste unten), CHANGELOG, Patch-Version.
- Out: übrige Kategorie-C-Tests (#824 läuft parallel an Auslieferungs-/Deploy-Tests, keine
  gemeinsame Testdatei), jeder Hook-, Befehls-, Agenten- oder Vorlagentext.

## Was ändert sich

Regel (aus #817): Wortlaut bleibt nur, wenn er (a) wörtlich beim PO ankommt oder (b) von
Code gelesen wird. Schnittstellen sind: Marker `KEY=`, Befehls-/Skriptaufrufe
(`workflow.py chain <nxt>`, `workflow.py start`, `workflow.py handoff`, `workflow.py batch`,
`workflow.py approvals --auto`, `workflow.py process-mode`,
`session_singleton_guard.py claim --issue`, `git push`, `git symbolic-ref`), Konfig-Schlüssel
(`deploy.autonomous`, `session_model`), Werkzeug-/Agentnamen (`Explore`, `TaskList`,
`TaskStop`), ❗Du-Zeilen und `sync_skills.py --check`.

- **test_autonomy_kette_472**
  - `test_human_gates_named`: gestrichen oder auf Marker reduziert: die Gates sind in Hooks
    erzwungen und dort getestet; bleibt nur, wenn die Zeile wörtlich an den PO geht (dann mit
    Kennzeichnung).
  - `test_intake_auto_starts_without_question`: nur `AUTONOMY=auto` und `workflow.py start`.
  - `test_intake_auto_keeps_bug_stop`: Zeichenfenster weg; nur Marker `STOP` in 00-intake.
  - `test_context_analyse_chain_self_invokes`: nur `workflow.py chain 20-analyse` und
    `/20-analyse #<N>`.
  - `test_analyse_open_questions_still_stop`: Anker `workflow.py chain 30-write-spec`,
    Prosa-Fenster weg.
  - `test_tdd_red_chain_exists`: nur `chain 50-implement`.
  - `test_validate_auto_commit_and_push_feature_branch`,
    `test_validate_auto_push_skips_remote_default_branch`: Anker Marker `AUTONOMY=auto`, nur
    `git push` bzw. der `git symbolic-ref`-Befehl (sowie `main`/`master` im Codeblock), Prosa weg.
  - `test_validate_auto_never_deploys`: nur Schlüssel `deploy.autonomous`.
  - `test_validate_lists_auto_approvals`: nur Befehl `approvals --auto`.
- **test_auto_chain_flat_662** `test_phase_commands_without_herdr_paragraph`: kein
  `workflow.py autoclear`, kein `AUTO_CLEAR`, genau ein `workflow.py chain NN-`-Aufruf,
  `CHAIN=stop`; Herdr-Prosa-Verbote gestrichen.
- **test_handoff_667** `test_command_texts_mention_handoff`: Schnittstellen-Token
  (`workflow.py handoff`, `create_session`, `--mark cloud`, `--start`) im ganzen Befehlstext,
  ohne Prosa-Abschnittsschnitt und ohne „inline“.
- **test_handoff_668** `test_command_texts_handoff_done`: nur Marker `HANDOFF_DONE=`
  (plus vorhandene Marker und Sync-Check), Prosa im 400-Zeichen-Fenster weg.
- **test_handoff_workspace_743** `test_command_texts_say_workspace_and_skills_in_sync`:
  reduziert auf `handoff --start`/`--same` und Sync-Check; Arbeitsbereich-Verhalten belegen die
  herdr-Fake-Tests.
- **test_fix_774_handoff_doppelstart** `test_docs_skills_and_version_consistent` (beide
  Einträge): `#774` irgendwo im CHANGELOG; Versionsteil gestrichen; Prosa „erste Zeile“
  ersetzt durch Token `CHAIN=` (Verhalten prüft test_chain_decision_is_first_line);
  Sync-Check bleibt.
- **test_context_stop_658** `test_phase_commands_read_context_stop`: Absatzzählung und
  „Skill `x`“-Phrase weg; `workflow.py chain <follow>`, `` `stop` ``, ❗Du-Zeile bleiben;
  Verbot `CONTEXT_CUT=on` bleibt (Marker).
- **test_rueckbau_autoclear_663** `test_docs_and_version_consistent`: `#663` irgendwo im
  CHANGELOG; Versionsteil weg; Verbotsliste nur Code-/Konfig-Tokens; Prosa-Verbot
  „stillgelegt“ weg.
- **test_kontext_haushalt**
  - `test_phase_commands_stop_chain_at_context_cut`: Herdr-Verbot weg, Rest bleibt.
  - `test_lookup_rule_in_context_and_implement`: nur `workflow.py batch` (bzw. `Explore` als
    Agententyp, falls im Text als Aufruf vorhanden).
  - `test_orchestration_template_has_lookup_agent`: nur `Explore` als Agententyp in
    `templates/agent_orchestration.md`.
- **test_clear_checkpoint_blocks** `test_summary_stays_single_and_last`: Überschrift
  „### Ausgabe: Zusammenfassung“/„### Freigabe-Ausgabe“ ist ein Ausgabeblock an den PO →
  behalten mit `# Wortlaut bewusst festgeschrieben (#817): <Grund>`, sofern sie vom Parser
  aus #597 gelesen wird; sonst auf Ausgabeblock-Zählung umstellen. Kein Vorlagentext ändert
  sich (kein neuer Marker-Kommentar).
- **test_wakeup_blocks** `test_replacement_paragraph_mentions_automatic_recall`: gestrichen;
  `TaskList`/`TaskStop`-Tests derselben Datei belegen den Ersatz-Absatz.
- **test_session_model_759** `test_docs_and_config_example_present`: nur Tokens
  `session_model`, `/20-analyse`, `/30-write-spec`.
- **test_session_register_docs_120_121**
  - `test_feat_106_ac11_marked_superseded`: gestrichen (historische Spec, einmalig gesetzt).
  - `test_intake_claims_issue_before_track_assessment`: Reihenfolge
    `session_singleton_guard.py claim --issue` vor `workflow.py process-mode` statt vor der
    Prosa-Überschrift.
- **test_naechster_vorschlag_589** `test_befehlstext_skill_sync_und_changelog` (beide
  Einträge): `#589` irgendwo im CHANGELOG; Doku-Teil nur Marker `SUGGEST_ISSUE`,
  `SUGGEST_SOURCE`, `SUGGEST_REASON`, `FOOTER=` in der ganzen Datei; Überschriftsanker und
  Prosa weg; Sync-Check bleibt.
- Weicht die Umsetzung bei einem Test von der Bestandsliste ab (Token existiert nicht wie
  angenommen), steht die Begründung im PR.

## Was darf sich nicht ändern

- Kein Test, der eine Schnittstelle sichert, wird ohne Ersatz gelöscht.
- Kein Befehls-, Agenten-, Hook- oder Vorlagentext ändert sich (nur `tests/`, CHANGELOG,
  Version, diese Spec).
- Volle Suite bleibt grün (`pytest -n 4`).

## Manuelle Test-Schritte

1. Eine Prosa-Überschrift in `core/commands/60-validate.md` testweise umbenennen → die
   umgestellten Tests bleiben grün.
2. `workflow.py chain 50-implement` aus 40-tdd-red.md testweise entfernen →
   test_tdd_red_chain_exists wird rot.

## Test Plan

- [ ] Umformulierungsprobe: Kopie der betroffenen Texte mit umformulierten Prosa-Überschriften
      und Sätzen → umgestellte Tests grün.
- [ ] Schnittstellenprobe: je Datei ein tragendes Token entfernt → zugehöriger Test rot
      (Stichprobe: `workflow.py chain`, `HANDOFF_DONE=`, `SUGGEST_ISSUE`, `workflow.py batch`).

## Acceptance Criteria

- **AC-1:** Jede der 28 Testfunktionen ist umgestellt, gestrichen (Begründung im PR) oder
  trägt `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker, kein
  Zeichenfenster und keinen Satz-Regex mehr; Nachweis Umformulierungsprobe grün.
- **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt;
  Nachweis Schnittstellenprobe rot.
- **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`,
  Versionszeilen und dieser Spec.
- **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Definition of Done

- AC-1 bis AC-5 erfüllt, CHANGELOG-Eintrag und Patch-Version, ausgeliefert und Version
  veröffentlicht, Issue #825 geschlossen.
