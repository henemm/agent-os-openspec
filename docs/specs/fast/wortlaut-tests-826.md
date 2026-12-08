# Mini-Spec: wortlaut-tests-826 (Issue #826)

27 Testfunktionen in 5 Dateien prüfen Prosa-Wortlaut in Befehls- und Doku-Texten
(Stop-Sätze, Chaining-Satz, Abschnittsüberschriften als Anker, Verbotswörter) und brechen
bei harmlosen Umformulierungen. Folge aus #817 (Kategorie C der Bestandsliste
`docs/tests/wortlaut-inventar-817.md`), Teil von Epic #734. Entscheidung je Test steht in
der Spalte „Vorschlag“ der Bestandsliste; diese Spec übernimmt sie (Vorbild #823).
#825 läuft parallel an anderen Testdateien (abgesprochen, keine Überschneidung).

## Scope

- In: die 27 Testfunktionen aus Issue #826, Begründungen der Streichungen in
  `docs/artifacts/wortlaut-tests-826/streichungen.md`, CHANGELOG, Patch-Version.
- Out: übrige Kategorie-C-Tests (#825 und andere Folge-Issues), jeder Hook-, Befehls-,
  Agenten-, Doku- oder Vorlagentext.

## Was ändert sich

Regel (aus #817): Wortlaut bleibt nur, wenn er (a) wörtlich beim PO ankommt oder (b) von
Code gelesen wird. Schnittstellen hier: Kettenaufruf `workflow.py chain <skill>`,
Phasenwechsel `workflow.py phase <phase>`, Aufruf-Tokens (`/name #`, `workflow.py resume 42`),
Archivpfad, Schalter-Namen, Fallback-Syntax, `sync_skills.check()`.

- **test_skill_stop_instruction.py** (16): neu als 4 Tests (40-tdd-red und 50-implement, je
  Skill und Befehl): Token `workflow.py chain 50-implement` bzw. `workflow.py chain 60-validate`
  vorhanden und steht nach dem Phasenwechsel-Token `workflow.py phase phase6_implement` bzw.
  `phase phase7_validate`. Gestrichen: 4 Verbote alter Stop-Sätze (AC #147 dauerhaft erfüllt),
  2 Gleichheits-Tests Skill/Befehl (sync-Check deckt ab), 2 Checkpoint-Block-Tests (Gerüst seit
  #740 entfernt; Position über Phasenwechsel-Test gesichert), 2 Vorbedingungs-Tests per
  Überschriften (VERIFIED-Vorbedingung sichern die bash_gate-Verhaltenstests).
- **test_skills_sync.py** (6):
  - `test_no_placeholder_left_in_generated_skills`: Platzhalter-Prüfung bleibt; im
    30-write-spec-Skill nur `agent-os-openspec {version}`.
  - `test_write_spec_is_the_only_exemption_and_keeps_its_briefing_marker`: behält die volle
    Zeile „⚙ PO-Briefing unabhängig erstellt · agent-os-openspec {version}“ mit Kommentar
    `# Wortlaut bewusst festgeschrieben (#817): Schlusszeile der Freigabe-Ausgabe, geht wörtlich an den PO`
    (Abweichung von der Bestandsliste, Regel (a)); die Zeile ist damit an genau einer Stelle gesichert.
  - `test_checkpoint_instruction_demands_single_emission`: gestrichen (Rückbau #740 erledigt;
    die Überschrift prüfen test_commands_slim_740 und test_clear_checkpoint_blocks als Parser-Anker).
  - `test_reentry_commands_resolve_the_workflow_from_disk`: „in 2 Sätzen“ und das Verbot des
    Alt-Platzhalters fallen weg; `/name #` und `workflow.py resume 42` bleiben.
  - `test_retro_searches_the_archive_instead_of_switching`: statt Prosa „kein `workflow.py switch`“
    prüft der Test, dass kein Aufruf `python3 …workflow.py switch` vorkommt; Archivpfad und
    `/90-retro #<N>` bleiben.
  - `test_tdd_red_summary_names_the_phase_it_sets`: nur „jetzt: `phase6_implement`“ im
    Ausgabeblock (geht wörtlich an den PO, Kommentar `# Wortlaut bewusst festgeschrieben (#817)`);
    Verbot des Altwortlauts fällt weg.
- **test_repo_own_aliases_147.py** (3): alle drei Verbots-Tests gestrichen (AC-9 aus #147
  erfüllt, dauerhaft trivial grün).
- **test_plugin_refresh_746.py** `test_docs_and_config_defaults`: „Restrisiko“/„Sekunde“ fallen
  weg; Abschnitt mit `/reload-plugins --force` muss `plugin_refresh` und
  `OPENSPEC_PLUGIN_REFRESH` nennen; config.yaml- und `PLUGIN_CONFIG_KEYS`-Teil bleiben.
- **test_cloud_agents_577.py** `test_skills_in_sync_and_template_documents_rule`: Prosa-Regex
  `ohne model` fällt weg; Werkzeug-Syntax-Prüfung (benannter Typ ohne `model=`) und Sync-Check bleiben.

## Was darf sich nicht ändern

- Kein Test, der eine Schnittstelle sichert, wird ohne Ersatz gelöscht.
- Kein Befehls-, Agenten-, Hook-, Doku- oder Vorlagentext ändert sich (nur `tests/`,
  CHANGELOG, Version, diese Spec, Streichungs-Begründung).
- Volle Suite bleibt grün (`pytest -n 4`).

## Test Plan

- [ ] Umformulierungsprobe: Kopie der betroffenen Texte mit umformulierten Prosa-Sätzen
      („Rufe den Skill … auf“, „in 2 Sätzen“, „Restrisiko“, „kein `workflow.py switch`“) →
      umgestellte Tests grün.
- [ ] Schnittstellenprobe: je Datei ein tragendes Token entfernt → zugehöriger Test rot
      (Stichprobe: `workflow.py chain 50-implement`, `workflow.py resume 42`,
      `OPENSPEC_PLUGIN_REFRESH`, `jetzt: \`phase6_implement\``).

## Acceptance Criteria

- **AC-1:** Jede der 27 Testfunktionen ist umgestellt, gestrichen (Begründung in
  `docs/artifacts/wortlaut-tests-826/streichungen.md` und im PR) oder trägt
  `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker und
  keinen Prosa-Satz mehr; Nachweis Umformulierungsprobe grün.
- **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt;
  Nachweis Schnittstellenprobe rot.
- **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`,
  Versionszeilen, dieser Spec und der Streichungs-Begründung.
- **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Definition of Done

- AC-1 bis AC-5 erfüllt, CHANGELOG-Eintrag und Patch-Version, ausgeliefert und Version
  veröffentlicht, Issue #826 geschlossen.
