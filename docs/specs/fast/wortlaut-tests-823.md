# Mini-Spec: wortlaut-tests-823 (Issue #823)

27 Testfunktionen in 14 Dateien prüfen Prosa-Wortlaut in Befehls- und Agenten-Texten
(Abschnittsüberschriften als Anker, Satz-Regex, Verbotswörter je Zeile) und brechen bei
harmlosen Umformulierungen. Folge aus #817 (Kategorie C der Bestandsliste
`docs/tests/wortlaut-inventar-817.md`), Teil von Epic #734. Entscheidung je Test steht in
der Spalte „Vorschlag“ der Bestandsliste; diese Spec übernimmt sie.

## Scope

- In: die 27 Testfunktionen aus Issue #823 (Liste unten), CHANGELOG, Patch-Version.
- Out: übrige Kategorie-C-Tests (andere Folge-Issues), jeder Hook-, Befehls-, Agenten- oder
  Vorlagentext (#800 läuft parallel an Fast-Track-Vorlage und edit_gate).

## Was ändert sich

Regel (aus #817): Wortlaut bleibt nur, wenn er (a) wörtlich beim PO ankommt oder (b) von
Code gelesen wird. Schnittstellen sind: Marker `KEY=`, Befehls-/Skriptaufrufe
(`adversary_dialog.py scaffold`, `workflow.py nachweis`, `git diff --stat`, `SendMessage`,
`Agent(subagent_type="developer-agent"`), Dateinamen, Agent-Namen, Codeblock-Inhalt,
`sync_skills.py --check`.

- **test_adversary_coverage_gate_259** `test_ac16_docs_describe_coverage_gate`: keine
  Abschnittsanker, keine Prosa-Alternativen; je Datei nur Token `required-files` bzw.
  `#259`/`phase6_implement` irgendwo.
- **test_adversary_protokoll_format_278** `test_docs_reference_scaffold_…`: nur
  `adversary_dialog.py scaffold` und `required-files` im ganzen Dokument.
- **test_adversary_risk_342** `test_texts_describe_risk_staging_…`: Verweis
  `adversary_dialog.py risk` je Text + Sync-Check; Rundenzahl über das Verhalten von
  `adversary_dialog.py risk` (Ausgabe high/low) statt Prosa-Regex.
- **test_agent_dispatch_drift_279** `test_model_table_names_no_undispatched_agent`: Agent-Namen
  in beliebigen Tabellenzeilen von CLAUDE.md/architektur.md, ohne `| **Haiku**`-Layout-Anker
  und ohne `assert table`.
- **test_agent_spawn_gate_578** `test_texts_describe_limit_…`: nur Marker
  (`set-verdict BROKEN --source validate`, Feldnamen in 90-retro) + Sync-Check; Prosa-Regex und
  Verbote fallen weg (Limit sichern die Verhaltenstests derselben Datei).
- **test_nachpruefung_broken_561** (3): nur Tokens (`deploy-status failed`, `--note`,
  `/50-implement`, `phase6_implement`, `/70-deploy`), Sync-Check ohne Wortprüfung.
- **test_developer_agent_knapp_809**: `test_verstehen_does_not_demand_full_reading` und
  `test_has_section_ausgaben_knapp_halten` gestrichen (abgedeckt durch offset/limit- und
  grep-n-Tests); `test_cat_lines_carry_ban_word` → kein Codeblock zeigt `cat <datei>`;
  `test_workflow_py_lines_carry_ban_word` → kein Codeblock enthält `workflow.py`.
- **test_developer_agent_targeted_804**: `test_developer_agent_forbids_qa_gate_run` gestrichen
  (Codeblock-Test existiert); `test_developer_agent_forbids_full_pytest` → kein Codeblock
  enthält `pytest tests/`; `test_developer_agent_explains_cache_reason` gestrichen (Prosa).
- **test_dev_fortsetzen_808** (4): AC1/AC2 nur `SendMessage` (im Gesamttext bzw. ohne
  Prosa-Regex), AC3 nur `Agent(subagent_type="developer-agent"`, AC4 Gesamttext mit
  `agent_id`/`agentId`.
- **test_validate_slim_795** (4): Prosa-Verbot „SPEC UND SCOPE CHECK“ weg (Token `Agent(` bleibt),
  Regex `nur|ungleich` weg (Stempel-Token bleibt), Scope-Check nur `git diff --stat`,
  Voller Umfang nur `VALIDATE_AGENTS=full` + Verweis `docs/befehle/60-validate.md`.
- **test_testausgabe_erkennung_275**: Ergebniszeilen-Prosa weg, Feld `Skipped` in den
  Berichtsvorlagen (Ausgabeblock an den PO, falls so markiert) + Sync-Check.
- **test_pytest_knapp_793** `test_gesamtlauf_einmal_je_phase`: `qa_gate.py --run` steht in
  50-implement.md in genau einem Schritt (8d) statt „einmal je Phase“.
- **test_observable_surface_260** `test_ac14_…`: `workflow.py observable-surface`-Block und
  `OBSERVABLE_SURFACE=no` bleiben; Anker, „fehlt“, Tabellenform fallen weg; die Schlussfrage
  bleibt nur mit Kommentar `# Wortlaut bewusst festgeschrieben (#817): <Grund>`, wenn sie
  wörtlich an den PO geht.
- **test_ci_nachweis_444** `test_doku_changelog_und_version_444`: Doku-Teil nur Token
  `workflow.py nachweis`; Versions-Untergrenze weg; `#444` im CHANGELOG bleibt.
- Weicht die Umsetzung bei einem Test von der Bestandsliste ab (Token existiert nicht wie
  angenommen), steht die Begründung im PR.

## Was darf sich nicht ändern

- Kein Test, der eine Schnittstelle sichert, wird ohne Ersatz gelöscht.
- Kein Befehls-, Agenten-, Hook- oder Vorlagentext ändert sich (nur `tests/`, CHANGELOG,
  Version, diese Spec).
- Volle Suite bleibt grün (`pytest -n 4`).

## Manuelle Test-Schritte

1. Eine Abschnittsüberschrift in `core/commands/50-implement.md` testweise umbenennen →
   die umgestellten Tests bleiben grün.
2. `SendMessage` aus 50-implement.md testweise entfernen → test_dev_fortsetzen_808 wird rot.

## Test Plan

- [ ] Umformulierungsprobe: Kopie der betroffenen Texte mit umbenannten Prosa-Überschriften
      (`###`/`####`-Zeilen umformuliert) → umgestellte Tests grün.
- [ ] Schnittstellenprobe: je Datei ein tragendes Token aus dem Text entfernt → zugehöriger
      Test rot (Stichprobe: `SendMessage`, `adversary_dialog.py scaffold`, `git diff --stat`,
      `workflow.py nachweis`).

## Acceptance Criteria

- **AC-1:** Jede der 27 Testfunktionen ist umgestellt, gestrichen (Begründung im PR) oder
  trägt `# Wortlaut bewusst festgeschrieben (#817): <Grund>`.
- **AC-2:** Die umgestellten Tests nutzen keine Prosa-Überschrift als Abschnittsanker und
  keinen Satz-Regex mehr; Nachweis Umformulierungsprobe grün.
- **AC-3:** Die umgestellten Tests schlagen weiter an, wenn ihre Schnittstelle fehlt;
  Nachweis Schnittstellenprobe rot.
- **AC-4:** Keine Änderung außerhalb `tests/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`,
  Versionszeilen und dieser Spec.
- **AC-5:** Volle Suite grün mit `pytest -n 4`.

## Definition of Done

- AC-1 bis AC-5 erfüllt, CHANGELOG-Eintrag und Patch-Version, ausgeliefert und Version
  veröffentlicht, Issue #823 geschlossen.
