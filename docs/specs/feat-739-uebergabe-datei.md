---
entity_id: feat-739-uebergabe-datei
type: feature
created: 2026-12-05
updated: 2026-12-05
status: draft
version: "1.0"
workflow: feat-739-uebergabe-datei
tags: [workflow, handoff, uebergabe-datei, resume, herdr, phasengrenze, token, epic-734]
---

# Übergabe-Datei je Phase und frische Sitzung an jeder Phasengrenze (Issue #739)

## Approval

- [ ] Approved

## Purpose

`workflow.py` schreibt bei jedem Phasenwechsel eine kurze Übergabe-Datei je Workflow (Ziel, Stand, Entscheidungen, offene Punkte, nächster Schritt, Dateien). Wer neu einsteigt (frische Sitzung, `/clear`, `compact`), bekommt genau diese Datei als Erstes und muss den Verlauf nicht mehr mitschleppen. In herdr startet der Auto-Modus dadurch an den Phasengrenzen eine frische Sitzung, sobald genug Verlauf aufgelaufen ist; das senkt den Tokenverbrauch je Issue (Epic #734, Abschnitt B). Im selben Zug werden die Übergabe-Fehler #701, #706 (Fehler 2), #716 und #719 behoben, weil die Übergabe an jeder Grenze sonst Doppelstarts und liegen gebliebene Sitzungen vervielfacht. #188 geht hierin auf.

## Source

- **File:** `core/hooks/handoff_file.py` (neu), `core/hooks/workflow.py`, `core/hooks/herdr_bridge.py`, `core/hooks/session_banner.py`, `core/hooks/phase_listener.py`, `core/hooks/hook_utils.py`
- **Identifier:** `handoff_file.write_handoff`, `workflow.cmd_resume` (neu), `workflow.cmd_note` (neu), `workflow.cmd_context`, `workflow._handoff_hooks_rel`, `workflow._handoff_same_start`, `herdr_bridge.start_session`, `herdr_bridge._hc_handed_over`, `session_banner.build_output`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `workflow._save_active`, `record_transition`, `cmd_complete`, `_finalize_archive` | function | Andockpunkte: Schreiben bei Phasenwechsel, Entfernen bei `complete` |
| `phase_listener` (Zeilen ca. 585-600) | hook | schreibt den State bei Freigabe per Stichwort selbst; ruft `write_handoff` fail-open auf |
| `workflow.cmd_find`, `cmd_switch`, `cmd_status` | function | Bausteine für `resume` |
| `workflow.cmd_context`, `_same_handoff_possible`, `trusted_config`, `auto_ship_enabled` (Muster) | function | `CONTEXT_HANDOFF=on` an jeder Grenze, Schalter nur über Literal `false` |
| `workflow.cmd_handoff`, `_cmd_handoff_same`, `_handoff_same_start`, `handoff_prompt`, `handoff_same_prompt` | function | Übergabe, Startaufträge, `already`-Logik |
| `herdr_bridge.start_session`, `start_predecessor_cleanup`, `run_handoff_cleanup`, `_hc_pane_info`, `_pp_list`, `_pane` | function | Start und Nachprüfung der Nachfolgerin, Aufräumen der Vorgängerin |
| `session_banner.build_output`, `auftrag_context` | hook | Einbettung der Übergabe-Datei in den SessionStart-Kontext (auch `clear`, `compact`) |
| `hook_utils.context_cut_note`, `context_budget_settings` | function | Kontext-Hinweis im Modus manual nennt die Übergabe-Datei |
| `config_loader.PLUGIN_CONFIG_KEYS` | config | unverändert; Unterschlüssel von `autonomy` brauchen keinen Eintrag |
| `scripts/sync_skills.py`, `scripts/sync_cloud_agents.py` | tool | Generate nach Änderung der Befehlstexte |
| `scripts/release_check.py` | tool | Versionsgleichheit 4.36.0 |
| Token-Report (#738) | tool | Nachweis Tokens je Issue vorher/nachher, nach Auslieferung |
| docs/specs/feat-696-handoff-phasenwechsel.md, feat-743-uebergabe-seitenleiste.md, feat-694-handoff-tab.md, feat-667-fresh-session.md, fix-668-handoff-idempotent.md | spec | Vorarbeit; Fake-herdr-Muster |
| Issues #739, #719, #716, #706, #701, #188, Epic #734 | issue | Auftrag und Abgrenzung |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/handoff_file.py | CREATE | `write_handoff(data)`, Inhaltsaufbau, Kürzung auf 60 Zeilen/4000 Bytes, atomares Schreiben, Entfernen |
| core/hooks/workflow.py | MODIFY | Aufruf aus `_save_active`; `cmd_note`, `cmd_resume`; `HANDOFF_FILE=` in `phase`; `cmd_context` (Grenze, Mindestwachstum, Schalter); Fehler #701, #706-2, #719-1, #719-2, #716 (`FOOTER=`) |
| core/hooks/herdr_bridge.py | MODIFY | `start_session` liefert die neue Pane; `_hc_handed_over` für ✅ bei belegtem Vermerk |
| core/hooks/session_banner.py | MODIFY | Übergabe-Datei als Kontext bei aktivem Workflow |
| core/hooks/phase_listener.py | MODIFY | `write_handoff` nach eigenem State-Schreiben (fail-open) |
| core/hooks/hook_utils.py, core/hooks/bash_gate.py | MODIFY | Hinweistext im Modus manual; `resume` und `note` zulassen, falls das Gate sie sonst blockiert |
| core/commands/{10,20,30,40,50,60,70,80,81,82,83,99}-*.md | MODIFY | Wiedereinstieg-Block durch `resume` ersetzen (kürzer); keine neuen Absätze |
| skills/*/SKILL.md, .claude/agents/ | REGENERATE | `sync_skills.py`, `sync_cloud_agents.py` |
| config.yaml | MODIFY | nur auskommentierte Beispielzeilen unter `autonomy`; verlangt das Gate dafür einen Override, entfällt die Änderung und das Beispiel steht nur in `docs/befehle/80-workflow.md` |
| docs/architektur.md, docs/befehle/80-workflow.md, docs/befehle/10-context.md | MODIFY | Übergabe-Datei, `resume`, `note`, Schalter |
| CHANGELOG.md, .claude-plugin/plugin.json, CLAUDE.md, README.md | MODIFY | Version 4.36.0 |
| tests/test_feat_739_uebergabe_datei.py | CREATE | Tests zu den ACs (Subprozess, Fake-herdr) |
| tests/test_context_stop_658.py, tests/test_skills_sync.py, tests/test_feat_696_handoff_same.py, tests/test_guard_quote_vs_write_276.py | MODIFY | Bestandstests anpassen (siehe Abschnitt Bestandstests) |

### Estimated Changes

- Files: 6 Hooks (1 neu), 12 Befehle, 3 Doku, 4 Versionsdateien, 5 Testdateien, Generate
- LoC: ca. +900/-120 (Code 450-650, Tests 300-450)
- Risk Level: HIGH (Phasenwechsel ist kritischer Pfad, Hook-Code, Sitzungsstarts) — Adversary mit zwei Runden

### Out of Scope

- #706 Fehler 1 (seit 4.35.0 behoben, `_hc_settled`), #692, #738 (Messung selbst)
- Cloud-Weg: die Übergabe-Datei liegt dort nicht vor; der Startauftrag nennt den Kerninhalt selbst, sonst unverändert
- Änderung der wirksamen Gate-Config dieses Repos (autarker Auftrag #622); keine Schritte mit Override
- PO-Freigabe, Adversary-Kontingent und Fix-Loop

## Implementation Details

Reihenfolge der Umsetzung: D (Aufräumen verlässlich), A, B, C, Doku und Version.

**A. Übergabe-Datei.** Ort `<Haupt-Repo>/.claude/workflows/_handoff/<workflow>.md`: unversioniert (`.gitignore` deckt `.claude/workflows/` ab), neben dem State, für Edit/Write/Bash gesperrt, also nur über `workflow.py` beschreibbar; eine `--same`-Nachfolgerin im selben Worktree sieht sie. Inhalt aus dem State: Ziel (`issue_brief`), Stand (Phase, Freigabe, Verdict), Entscheidungen, offene Punkte (inkl. `waiting_on`), nächster Schritt (`expected_footer_command`), Dateien (Spec, Kontext, Briefing, Test-Artefakte, `affected_files`, optional Zeilenbereiche), alle Pfade repo-relativ. Obergrenze 60 Zeilen und 4000 Bytes; die ältesten Notizen fallen zuerst weg. `write_handoff(data)` wird aus `_save_active` und aus `phase_listener` aufgerufen, schreibt nur bei geändertem Inhalt, atomar (temporäre Datei, dann Umbenennen), schluckt jeden Fehler mit einer Warnung auf stderr. Bei `complete` wird die Datei entfernt. Neues Kommando `workflow.py note "<Text>" [--offen] [--datei pfad:von-bis]` hängt eine Entscheidung, einen offenen Punkt oder eine Dateistelle an den State.

**B. Wiedereinstieg.** `workflow.py resume <N|name>`: `find` plus `switch` plus Status plus Inhalt der Übergabe-Datei; bei mehreren Treffern der erste (wie `find`), bei keinem die Zeile `KEIN laufender Workflow`. `session_banner.build_output` bettet den (hart gekürzten) Inhalt bei aktivem Workflow in `additionalContext` ein, für alle Quellen einschließlich `clear` und `compact`. `handoff_same_prompt` verweist auf `resume` statt eigener Stand-Abfrage; `workflow.py phase` gibt `HANDOFF_FILE=<pfad>` aus. Checkpoint-Blöcke der Befehle bleiben strukturell unverändert.

**C. Frische Sitzung an jeder Grenze.** `cmd_context` meldet `CONTEXT_HANDOFF=on` an jeder Grenze (10 nach 20, 20 nach 30, 30 nach 40, 40 nach 50, 50 nach 60), wenn `_same_handoff_possible()` gilt und der Verlauf seit Sitzungsstart um mindestens `autonomy.handoff_min_growth_tokens` (Default 20000) gewachsen ist. Ohne eigene Messung gilt das alte Schwellen-Verhalten. `autonomy.handoff_each_phase: false` (nur das Literal `false`, gelesen über `trusted_config`) stellt das alte Schwellen-Verhalten wieder her. Im Modus manual nennt der Kontext-Hinweis die Übergabe-Datei. Befehlstexte 10-50 bleiben dafür unverändert; sie reagieren bereits auf `CONTEXT_HANDOFF=on`.

**D. Fehler.**
- #701: `_handoff_hooks_rel` liefert bei `--same` einen Pfad relativ zur Worktree-Wurzel (im Plugin-Betrieb absolut).
- #706-2: der Vermerk `handoff_same` speichert die Pane der Aufruferin; `already` nur bei Vermerk aus derselben Pane; Vermerk ohne Pane (Altstand) zählt wie bisher. Keine herdr-Abfrage an dieser Stelle, denn eine frische Sitzung ist anfangs noch kein Agent (sonst Doppelstarts).
- #719-1: `start_session` gibt die neue Pane zurück; nach dem Start prüft eine kurze Nachprüfung, dass die Pane existiert; erst dann `STARTED=yes`, sonst `STARTED=no` mit `REASON=`.
- #719-2: beide Startaufträge enthalten den Satz, dass die Nachfolgerin die Vorgängerin schließt, mit Rückfallbefehl `handoff-cleanup <pane>`.
- #716: `handoff-cleanup` schließt auch bei letzter Marke ✅, wenn der Übergabe-Vermerk die Vorgänger-Pane belegt; nie bei ❗ oder ‼️. `handoff` gibt die Pflicht-Endzeile als `FOOTER=⏳ …` aus.

**Byte-Budgets.** Die Befehlstexte haben zusammen 84241 von 84250 erlaubten Bytes (`tests/test_commands_slim_678.py:31`, `677`, `674`). `resume` ersetzt je Datei einen dreizeiligen Block (ca. 105 Bytes gespart, ca. 1250 gesamt); daraus finanziert sich höchstens ein kurzer Satz je Datei. Keine neuen Absätze, die Grenzwerte werden nicht angehoben.

**Bestandstests.** Anzupassen, ohne Entschärfung durch `skip`: `tests/test_context_stop_658.py` (Zeilen ca. 215-236, Erwartung zu `CONTEXT_HANDOFF` an der Grenze), `tests/test_skills_sync.py` (ca. 289-291, Skill-Text mit `resume`), `tests/test_feat_696_handoff_same.py` (ca. 410-450: `already` mit Pane; ca. 544-573: genau ein `CONTEXT_HANDOFF=on`-Absatz je Befehl 10-50 bleibt), `tests/test_guard_quote_vs_write_276.py` (neue Kommandos `note`/`resume`). `tests/test_clear_checkpoint_blocks.py` und `tests/test_marker_slim_679.py` (`status_note` höchstens 900 Bytes) bleiben unverändert grün.

**Kein Breaking Change.** Ohne herdr und in der Cloud ändert sich nichts außer der zusätzlichen Datei und dem Hinweis; ältere Vermerke ohne Pane gelten wie bisher.

## Expected Behavior

- **Input:** Phasenwechsel eines Workflows (Kommando oder Freigabe-Stichwort), `workflow.py resume`/`note`, `workflow.py context` an einer Phasengrenze, `workflow.py handoff --same --start` in herdr
- **Output:** Übergabe-Datei `.claude/workflows/_handoff/<workflow>.md`; Ausgaben `HANDOFF_FILE=<pfad>`, `CONTEXT_HANDOFF=on|off`, `STARTED=yes|no|already`, `FOOTER=⏳ …`
- **Side effects:** je Grenze eine frische Sitzung im selben Arbeitsbereich, die Vorgängerin wird geschlossen; die Datei verschwindet bei `complete`

## Known Limitations

- Das Mindestwachstum (20000 Token) weicht bewusst vom Issue-Wortlaut „jede Grenze“ ab: ein Sitzungsstart kostet 50-85k Token Grundlast. Der Wert wird nach der Messung mit dem Token-Report (#738) nachgestellt.
- Entscheidungen und offene Punkte erscheinen nur, wenn sie per `note` festgehalten wurden; die Datei trägt den Wiedereinstieg auch ohne Notizen aus Ziel, Stand, nächstem Schritt und Dateien.
- Der Echtlauf mit herdr ist aus der Cloud nicht ausführbar; belegt ist er gegen Fake-herdr.
- Die Messung Tokens je Issue vorher/nachher erfolgt nach der Auslieferung als Kommentar am Issue (nachgelagert, kein Test).

## Wo ich für dich entschieden habe

- **Ort der Datei:** Die Übergabe-Datei liegt unversioniert neben dem Workflow-Stand statt in einem Ordner `docs/handoff/` im Projekt. Grund: Dort würde jedes Issue eine Datei in jeder Änderung hinterlassen, das erzeugt Rauschen und Konflikte, und niemand könnte sie vor versehentlichem Überschreiben schützen.
- **Mindestwachstum statt „jede Grenze“:** Eine frische Sitzung kostet beim Start bereits 50 bis 85 Tausend Token. Wechselt man nach nur wenig Verlauf, verbraucht der Wechsel mehr, als er spart. Deshalb wechselt der Auto-Modus an jeder Grenze erst, wenn seit dem Start mindestens 20 000 Token Verlauf aufgelaufen sind. Der Wert ist einstellbar und wird nach der Messung mit dem Token-Report nachgestellt; ein Schalter stellt das alte Verhalten wieder her.
- **Lebendprüfung über den Pane-Vermerk:** Ob eine Übergabe schon läuft, erkennt das System an einem Vermerk mit der Pane der Absenderin, nicht durch Nachfragen bei herdr. Eine frisch gestartete Sitzung gilt dort anfangs noch nicht als arbeitend, eine Abfrage würde Doppelstarts erzeugen.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Nach jedem Phasenwechsel liegt eine kurze Übergabe-Datei vor, und eine frische Sitzung startet mit genau ihrem Inhalt
- [ ] Im Auto-Modus in herdr startet an jeder Phasengrenze mit genug Verlauf eine frische Sitzung, die alte wird verlässlich geschlossen; ohne herdr/Cloud ändert sich nichts
- [ ] Die Fehler #701, #706 (Fehler 2), #716, #719 zeigen das beschriebene Verhalten
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf `pytest tests/` grün, kein `pytest.skip` zur Entschärfung), Skills und Cloud-Agenten ohne Drift, Version 4.36.0 veröffentlicht
- [ ] Nachgelagert: Tokens je Issue vorher/nachher mit dem Token-Report (#738) als Kommentar am Issue

## Acceptance Criteria

Teil A, Übergabe-Datei

- **AC-1:** Given ein aktiver Workflow mit `issue_brief`, Spec, Kontext-Datei und `affected_files` / When `workflow.py phase <nächste Phase>` läuft / Then liegt `.claude/workflows/_handoff/<workflow>.md` mit den Abschnitten Ziel, Stand (Phase, Freigabe), nächster Schritt und Dateien (repo-relativ)
  - Test: tests/test_feat_739_uebergabe_datei.py::test_phase_writes_handoff_file_with_sections

- **AC-2:** Given der Phasenwechsel läuft über das Freigabe-Stichwort (`phase_listener`) oder `phase-skip` bzw. Spec-Freigabe / When er abgeschlossen ist / Then liegt die Übergabe-Datei ebenfalls aktuell vor
  - Test: tests/test_feat_739_uebergabe_datei.py::test_all_transition_paths_write_handoff_file

- **AC-3:** Given sehr viele Notizen und lange Dateilisten / When die Datei geschrieben wird / Then hat sie höchstens 60 Zeilen und 4000 Bytes, und die ältesten Notizen sind zuerst weggefallen
  - Test: tests/test_feat_739_uebergabe_datei.py::test_handoff_file_limit_60_lines_4000_bytes_oldest_notes_dropped

- **AC-4:** Given das Zielverzeichnis ist nicht beschreibbar oder `write_handoff` wirft einen Fehler / When ein Phasenwechsel läuft / Then wechselt die Phase trotzdem, Exit 0, mit einer Warnung auf stderr
  - Test: tests/test_feat_739_uebergabe_datei.py::test_write_failure_is_fail_open_phase_still_changes

- **AC-5:** Given unveränderter Inhalt / When `write_handoff` erneut läuft / Then bleibt die Datei unverändert (Änderungszeit gleich), und beim Schreiben bleibt nie eine halbe Datei zurück (atomar über temporäre Datei)
  - Test: tests/test_feat_739_uebergabe_datei.py::test_write_only_on_change_and_atomic

- **AC-6:** Given eine vorhandene Übergabe-Datei / When `workflow.py complete` läuft / Then ist die Datei entfernt, und `.claude/workflows/` ist weiterhin von Git ignoriert
  - Test: tests/test_feat_739_uebergabe_datei.py::test_complete_removes_handoff_file

- **AC-7:** Given ein aktiver Workflow / When `workflow.py note "Entscheidung X"`, `note "Frage Y" --offen` und `note "Z" --datei core/hooks/workflow.py:10-20` laufen / Then stehen sie in der Datei unter Entscheidungen, offene Punkte bzw. Dateien (mit Zeilenbereich); ohne aktiven Workflow Fehlermeldung und Exit 1
  - Test: tests/test_feat_739_uebergabe_datei.py::test_note_command_sections_and_no_workflow_error

Teil B, Wiedereinstieg

- **AC-8:** Given zwei Workflows, einer davon mit Issue #739 / When `workflow.py resume 739` läuft / Then wird dieser Workflow aktiv gesetzt, der Status ausgegeben und der Inhalt der Übergabe-Datei; bei mehreren Treffern der erste, bei keinem die Zeile `KEIN laufender Workflow` mit Exit 0
  - Test: tests/test_feat_739_uebergabe_datei.py::test_resume_switches_and_prints_handoff

- **AC-9:** Given ein aktiver Workflow mit Übergabe-Datei / When `session_banner` mit Quelle `startup`, `clear` und `compact` läuft / Then enthält `additionalContext` den (gekürzten) Inhalt der Datei; ohne aktiven Workflow bleibt die Ausgabe wie bisher
  - Test: tests/test_feat_739_uebergabe_datei.py::test_session_banner_embeds_handoff_for_all_sources

- **AC-10:** Given `workflow.py handoff --same --start` mit Fake-herdr / When der Startauftrag der Nachfolgerin ausgegeben wird / Then verweist er auf `workflow.py resume <Workflow>` statt auf eine eigene Stand-Abfrage; der Cloud-Startauftrag nennt den Kerninhalt (Ziel, Phase, nächster Schritt) selbst
  - Test: tests/test_feat_739_uebergabe_datei.py::test_start_prompts_use_resume_and_cloud_prompt_inlines_core

- **AC-11:** Given ein Phasenwechsel / When `workflow.py phase` ausgibt / Then enthält die Ausgabe die Zeile `HANDOFF_FILE=<pfad>` auf die vorhandene Datei
  - Test: tests/test_feat_739_uebergabe_datei.py::test_phase_prints_handoff_file_line

Teil C, frische Sitzung an jeder Grenze

- **AC-12:** Given Auto-Modus, herdr (Fake), eigene Messung mit Verlaufswachstum von mindestens 20000 Token, Kontext unter der alten Schwelle / When `workflow.py context` an einer der Grenzen 10 nach 20 bis 50 nach 60 läuft / Then lautet die Ausgabe `CONTEXT_HANDOFF=on`
  - Test: tests/test_feat_739_uebergabe_datei.py::test_context_handoff_on_at_each_boundary_with_growth

- **AC-13:** Given dieselbe Lage, aber Wachstum unter `autonomy.handoff_min_growth_tokens` (Default 20000; mit gesetztem Wert prüfbar) / When `workflow.py context` läuft / Then bleibt `CONTEXT_HANDOFF` aus
  - Test: tests/test_feat_739_uebergabe_datei.py::test_context_handoff_off_below_min_growth_and_configurable

- **AC-14:** Given `autonomy.handoff_each_phase: false` im Projekt-YAML (nur das Literal `false`; `"false"`, `0`, leer schalten nicht ab) / When `workflow.py context` läuft / Then gilt das alte Schwellen-Verhalten (Ergebnis wie 4.35.0 für dieselben Eingaben)
  - Test: tests/test_feat_739_uebergabe_datei.py::test_handoff_each_phase_false_restores_threshold_behaviour

- **AC-15:** Given keine eigene Messung vorhanden / When `workflow.py context` läuft / Then gilt das alte Schwellen-Verhalten
  - Test: tests/test_feat_739_uebergabe_datei.py::test_no_own_measurement_keeps_old_behaviour

- **AC-16:** Given kein herdr (`HERDR_PANE_ID` fehlt) oder Cloud (`CLAUDE_CODE_REMOTE`) / When `workflow.py context` läuft / Then ist die Ausgabe gegenüber 4.35.0 unverändert, kein herdr-Aufruf; im Modus manual nennt der Kontext-Hinweis die Übergabe-Datei und `/clear`
  - Test: tests/test_feat_739_uebergabe_datei.py::test_without_herdr_or_cloud_unchanged_manual_note_names_file

Teil D, Fehler

- **AC-17:** (#701) Given `handoff --same` aus einem Worktree / When der Startauftrag ausgegeben wird / Then zeigt der Hook-Pfad auf die Hooks relativ zur Worktree-Wurzel (im Plugin-Betrieb absolut) und existiert dort; der Pfad zum Haupt-Repo kommt nicht mehr vor
  - Test: tests/test_feat_739_uebergabe_datei.py::test_same_handoff_hooks_path_relative_to_worktree

- **AC-18:** (#706 Fehler 2) Given ein Vermerk `handoff_same` mit Pane P1 / When `handoff --same --start` aus P1 erneut läuft Then `STARTED=already`; aus einer anderen Pane P2 läuft ein neuer Start; ein Vermerk ohne Pane zählt wie bisher als `already`; es erfolgt dabei kein herdr-Aufruf zur Lebendprüfung
  - Test: tests/test_feat_739_uebergabe_datei.py::test_already_only_for_same_pane_legacy_marker_counts

- **AC-19:** (#719 Fehler 1) Given Fake-herdr, dessen `pane run` Erfolg meldet, die neue Pane aber nicht (mehr) existiert / When `handoff --same --start` läuft / Then lautet die Ausgabe `STARTED=no` mit `REASON=<kurz>` und es wird kein Vermerk geschrieben; existiert die Pane, `STARTED=yes`
  - Test: tests/test_feat_739_uebergabe_datei.py::test_started_yes_only_after_pane_exists

- **AC-20:** (#719 Fehler 2) Given beide Startaufträge (`handoff_prompt`, `handoff_same_prompt`) / When sie ausgegeben werden / Then enthalten sie den Satz, dass die Nachfolgerin die Vorgängerin schließt, samt Rückfallbefehl `handoff-cleanup <pane>` und ohne `herdr tab close`
  - Test: tests/test_feat_739_uebergabe_datei.py::test_start_prompts_contain_close_sentence_with_cleanup_fallback

- **AC-21:** (#716) Given Vorgängerin idle, letzte Marke ✅ und Übergabe-Vermerk mit ihrer Pane / When der Runner `handoff-cleanup` läuft / Then schließt er sie; ohne belegenden Vermerk oder bei letzter Marke ❗ bzw. ‼️ schließt er nichts; `workflow.py handoff` gibt die Endzeile als `FOOTER=⏳ …` aus
  - Test: tests/test_feat_739_uebergabe_datei.py::test_cleanup_closes_on_done_mark_with_marker_never_on_alarm_marks

Übergreifend

- **AC-22:** Given die Bestandstests (siehe Abschnitt Bestandstests) / When sie laufen / Then sind sie auf das neue Verhalten angepasst und grün, ohne `skip`; `test_clear_checkpoint_blocks.py` und `test_marker_slim_679.py` unverändert grün
  - Test: tests/test_feat_696_handoff_same.py::test_phase_commands_describe_handoff_and_skills_in_sync

- **AC-23:** Given die Befehlstexte 10-99 / When ihre Größe gemessen wird / Then bleibt die Summe unter dem Grenzwert (84250 Bytes), die Checkpoint-Blöcke sind strukturell unverändert und der Wiedereinstieg nennt `workflow.py resume`
  - Test: tests/test_feat_739_uebergabe_datei.py::test_command_texts_within_budget_and_use_resume

- **AC-24:** Given nach der Änderung der Befehlstexte / When `python3 scripts/sync_skills.py --check` und `python3 scripts/sync_cloud_agents.py --check` laufen / Then melden sie keine Drift
  - Test: tests/test_skills_sync.py::test_repo_skills_are_in_sync_with_commands

- **AC-25:** Given die Versionsdateien und `config.yaml` / When gelesen / Then stehen `.claude-plugin/plugin.json`, `CLAUDE.md`, `README.md` und ein CHANGELOG-Eintrag auf 4.36.0, und die wirksame Gate-Config ist unverändert (in `config.yaml` höchstens auskommentierte Beispielzeilen)
  - Test: tests/test_feat_739_uebergabe_datei.py::test_version_4_36_0_consistent_and_effective_config_unchanged

## Test Plan

Automatische Tests, jeweils an eine AC gebunden, ohne Netzwerk, im tmp-Projekt, `workflow.py` und `herdr_bridge.py` als Subprozess, herdr als Fake-Binary über `HERDR_BIN_PATH` mit `HERDR_ENV=1` und `HERDR_PANE_ID` (Muster `tests/test_handoff_667.py`, `tests/test_handoff_tab_694.py`).

- GIVEN Workflow mit Brief und Dateien WHEN `phase` THEN Datei mit Abschnitten (AC-1), alle Wechselpfade (AC-2)
- GIVEN viele Notizen WHEN schreiben THEN höchstens 60 Zeilen und 4000 Bytes (AC-3)
- GIVEN Schreibfehler WHEN Phasenwechsel THEN Wechsel gelingt, Warnung (AC-4)
- GIVEN unveränderter Inhalt WHEN erneut THEN Datei unberührt (AC-5)
- GIVEN `complete` WHEN abgeschlossen THEN Datei entfernt (AC-6)
- GIVEN `note` mit und ohne Optionen WHEN gelesen THEN richtige Abschnitte (AC-7)
- GIVEN zwei Workflows WHEN `resume 739` THEN richtiger Workflow, Inhalt (AC-8)
- GIVEN Quellen startup, clear, compact WHEN Banner THEN Inhalt eingebettet (AC-9)
- GIVEN Startaufträge WHEN ausgegeben THEN `resume`, Cloud mit Kerninhalt (AC-10), `HANDOFF_FILE=` (AC-11)
- GIVEN Messung mit Wachstum, Schwelle, Schalter, ohne Messung, ohne herdr WHEN `context` THEN `CONTEXT_HANDOFF` je Fall (AC-12 bis AC-16)
- GIVEN Worktree, Vermerke mit/ohne Pane, Pane verschwunden, Startaufträge, Marken ✅/❗ WHEN Übergabe THEN Verhalten je Fehler (AC-17 bis AC-21)
- GIVEN angepasste Bestandstests WHEN `pytest` THEN grün (AC-22); Budgets (AC-23), Drift (AC-24), Version und Config (AC-25)

Läufe:

- `pytest tests/test_feat_739_uebergabe_datei.py` (RED zuerst, dann GREEN)
- Betroffene Bestandstests: `pytest tests/test_context_stop_658.py tests/test_skills_sync.py tests/test_feat_696_handoff_same.py tests/test_guard_quote_vs_write_276.py tests/test_clear_checkpoint_blocks.py tests/test_marker_slim_679.py tests/test_commands_slim_674.py tests/test_commands_slim_677.py tests/test_commands_slim_678.py tests/test_handoff_667.py tests/test_handoff_tab_694.py`
- Regressionslauf `pytest tests/` (im venv mit `pytest` und `pyyaml`)
- `python3 -m py_compile core/hooks/handoff_file.py core/hooks/workflow.py core/hooks/herdr_bridge.py core/hooks/session_banner.py core/hooks/phase_listener.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung erweitert bestehende Mechanismen (State, Übergabe `--same`, `cmd_context`) um eine abgeleitete Datei und einen Schalter nach dem Muster `auto_ship_enabled`; es entsteht keine neue Architekturebene, kein neuer Hook, keine Gate-Config. Entscheidungen: Datei unversioniert statt `docs/handoff/` (kein Rauschen in PRs, Schreibschutz über den Workflow-Ordner), Mindestwachstum statt bedingungslos jede Grenze (Grundlast je Sitzungsstart), Lebendprüfung per Pane-Vermerk statt herdr-Abfrage (frische Sitzung ist anfangs kein Agent). Reversibel über `autonomy.handoff_each_phase: false`.

## Changelog

- 2026-12-05: Initial spec created
