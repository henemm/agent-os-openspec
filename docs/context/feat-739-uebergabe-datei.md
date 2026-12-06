# Kontext: feat-739-uebergabe-datei (Issue #739, Epic #734 Abschnitt B)

## Request Summary

1. `workflow.py` schreibt bei jedem Phasenwechsel automatisch eine kompakte Übergabe-Datei je Workflow (Ziel, Stand, Entscheidungen, offene Punkte, nächster Schritt, relevante Dateien; Längen-Obergrenze).
2. Wiedereinstieg (`/clear`, frische Sitzung) bekommt genau diese Datei als Erstes.
3. Auto-Modus in herdr: Übergabe an frische Sitzung an jeder Phasengrenze als Standard, abschaltbar; ohne herdr/Cloud Hinweis auf `/clear` mit Verweis auf die Datei.
4. Mit erledigen: #719, #716, #706 (Fehler 2; Fehler 1 ist seit 4.35.0 behoben), #701. #188 geht hierin auf.

## Related Files

| Datei | Stelle | Bedeutung |
|---|---|---|
| `core/hooks/workflow.py` (7158 Z.) | `record_transition` 2505-2538 | einzige Aufzeichnung eines Phasenwechsels; verwirft `waiting_on`, `handoff_same` |
| | `_save_active` 2307-2311 | Speichern des States; Andockpunkt für das Schreiben der Übergabe-Datei (State ist dann gespeichert) |
| | `cmd_phase` 4109-4137, `cmd_phase_skip` 4694, `_apply_spec_approval` 6054, `cmd_complete` 4937 | Aufrufer / Wechselpfade (`cmd_complete` ohne `record_transition`) |
| | `cmd_context` 6167-6226, `_same_handoff_possible` 6152-6164 | `CONTEXT_HANDOFF=on` heute nur bei CUT=on + eigene Messung + herdr möglich |
| | `cmd_handoff` 6722-6800, `_cmd_handoff_same` 6687-6719, `_handoff_same_start` 6655-6684 | Übergabe; `already` ohne Lebendprüfung (#719, #706-2) |
| | `handoff_prompt` 6514-6534, `handoff_same_prompt` 6594-6624 | Startaufträge; Schließ-Satz fehlt (#719) |
| | `_handoff_hooks_rel` 6476-6485 | Hook-Pfad relativ zum Haupt-Repo, bei `--same` falsch (#701) |
| | `autonomy_mode` 2369-2392, `auto_ship_enabled` 2395-2411, `trusted_config` 2342-2366 | Muster für Schalter (nur Literal `false` schaltet ab) |
| | `status_note` 1514-1576 | Statushinweis je Prompt (Budget 900 Bytes) |
| | `cmd_set_field` 4248-4285 | einziger Weg für freie Notizen; kein Entscheidungs-Kommando |
| `core/hooks/herdr_bridge.py` (1484 Z.) | `start_session` 855-901, `start_predecessor_cleanup` 1113-1131 | Start der Nachfolgerin, Aufräumen der Vorgängerin |
| | `_hc_handed_over` 1249-1259, `last_end_mark` 1242, `HC_MARKS` 1110 | schließt nur bei ⏳ (#716) |
| `core/hooks/session_banner.py` | `build_output` 544-574, `auftrag_context` 493-506 | SessionStart-Kontext, auch bei `clear`/`compact`; Andockpunkt „lies zuerst die Übergabe-Datei“ |
| `core/hooks/phase_listener.py` | `_emit_status_note` 427-445, Zeile 588 | UserPromptSubmit; Freigabe per Stichwort ruft `record_transition` |
| `core/hooks/hook_utils.py` | `context_budget_settings` 2735-2760, `context_stop_applies` 2928, `context_cut_note` 2945-2982 | Schwellen-Logik |
| `core/hooks/config_loader.py` | `PLUGIN_CONFIG_KEYS` 40-52, `DISPLAY_ONLY_CONFIG_KEYS` 114 | neue Top-Level-Abschnitte müssen eingetragen werden |
| `config.yaml` | `context_budget` 341-354, `herdr` 397-425, `autonomy` 437-444 | kommentierte Beispiel-Config |
| `core/commands/10..50-*.md` | Wiedereinstieg/Step 0; Auto-Modus-Absätze (`CONTEXT_HANDOFF` in 10:107, 20:134, 30:133, 40:122, 50:326); Positiv-Block | je Datei kopiert, kein Baustein |
| `core/commands/60-validate.md`, `70-deploy.md`, `80-workflow.md` | Wiedereinstieg, `handoff` zum nächsten Issue | |
| `docs/befehle/*.md`, `docs/architektur.md` 302-310 | Hintergrund-Doku | |

## Existing Patterns

- Schalter mit Default „an“ im Code, nur Literal `false` schaltet ab (`auto_ship_enabled`); Autonomie-Entscheidungen lesen `trusted_config()` (nur Projekt-YAML).
- Unterschlüssel unter `autonomy` braucht keinen Eintrag in `PLUGIN_CONFIG_KEYS`.
- Ausgaben der Kommandos als `SCHLÜSSEL=wert`-Zeilen.
- Tests: `workflow.py` als Subprozess im tmp-Projekt; herdr als Fake-Binary über `HERDR_BIN_PATH`, `HERDR_ENV=1`, `HERDR_PANE_ID`; Fake-`claude` im PATH; Helfer in `tests/test_handoff_667.py` und `tests/test_handoff_tab_694.py`.
- `.claude/workflows/` ist für Edit/Write/Bash gesperrt: eine Datei dort kann nur `workflow.py` schreiben.

## Dependencies / Dependents

- Befehlstexte: nach Änderung `python3 scripts/sync_skills.py`; Drift-Tests `tests/test_skills_sync.py`.
- Byte-Budgets der Befehlstexte fast ausgeschöpft: Summe 84241/84250 (`tests/test_commands_slim_678.py:31`, `test_commands_slim_674.py`, `677`). Neue Sätze brauchen Kürzung an anderer Stelle (die Übergabe-Datei ersetzt Text: Wiedereinstieg-Blöcke und Checkpoint-Blöcke können schrumpfen).
- `tests/test_clear_checkpoint_blocks.py` prüft die Checkpoint-Struktur; `tests/test_feat_696_handoff_same.py:544-573` verlangt genau einen `CONTEXT_HANDOFF=on`-Absatz je Befehl 10-50; `:410-450` legt heutiges `already` fest.
- `tests/test_marker_slim_679.py`: `status_note` max. 900 Bytes.
- Versionsgleichheit `plugin.json`/`CLAUDE.md`/`README.md` + CHANGELOG (`scripts/release_check.py`).

## Existing Specs

`docs/specs/feat-667-fresh-session.md`, `feat-694-handoff-tab.md`, `feat-696-handoff-phasenwechsel.md`, `fix-668-handoff-idempotent.md`, `fix-700-handoff-same-reset.md`, `feat-743-uebergabe-seitenleiste.md`, `fix-728-handoff-plugin.md`, `docs/specs/fast/feat-107-clear-checkpoint.md`.

## Risks

- Phasenwechsel ist kritischer Pfad: Schreiben der Übergabe-Datei darf einen Wechsel nie scheitern lassen (Fehler schlucken, Warnung).
- Übergabe an jeder Phasengrenze vervielfacht Sitzungsstarts: Doppelstart-Schutz (#706-2, #719) und Aufräumen (#716) müssen vorher stimmen, sonst sammeln sich offene Sitzungen.
- Kosten einer frischen Sitzung (Grundlast je Start) gegen eingesparten Verlauf: Nachweis über Token-Report (#738).
- Konsumenten ohne herdr: Verhalten unverändert bis auf zusätzliche Datei und Hinweis.

## Festlegungen für die Umsetzung (Tech Lead, 2026-12-06, nach TDD RED)

Schnittstellen-Annahmen stehen im Modul-Docstring von `tests/test_feat_739_uebergabe_datei.py`; sie gelten als Bauvorgabe.

- **Version 4.37.0** statt 4.36.0 (4.36.0 ist durch #746 vergeben); Testname von AC-25 bleibt wie in der Spec.
- **Startauftrag `--same`:** die Zeile „ersten Meldung … einem Satz … Stand“ bleibt (Bestandstest 696 AC-14 unverändert); `workflow.py resume <workflow>` kommt hinzu und ersetzt nur die eigene Stand-Abfrage per `find`/`switch`/`status`.
- **Cloud-Startauftrag:** Kerninhalt (Ziel, Phase, nächster Schritt) bezieht sich auf das Issue, das die Nachfolgerin bearbeitet.
- **Nachprüfung der neuen Pane (#719-1):** `pane get <neu>` mit Exit 0 gilt als vorhanden (keine Auswertung der Ausgabe); so bleiben die Fake-Binaries der Bestandstests 667/694/696/743 gültig.
- **Aufräumen bei ✅ (#716):** `record_transition` verwirft `handoff_same`. Damit der Beleg einen schnellen Phasenwechsel der Nachfolgerin überlebt, merkt sich der State die Pane der Vorgängerin zusätzlich dauerhaft (Feld `handed_over_panes`, Liste, wird bei Phasenwechsel nicht verworfen); `_hc_handed_over` akzeptiert `handoff_same.pane == prev` oder einen Eintrag dort. Beim `handoff` ohne `--same` bekommt der Vermerk im Auftrag ebenfalls die Pane.
- **`context`:** kein Phasenfilter; `CONTEXT_HANDOFF=on` hängt nur an Möglichkeit, Wachstum und Schalter.
- **`FOOTER=`-Zeile:** `tests/test_handoff_workspace_743.py::test_without_herdr_cloud_inline_unchanged` prüfen; `FOOTER=` nur bei `STARTED=yes`, damit die Ausgabe ohne herdr unverändert bleibt.
- Entscheidungen/offene Punkte stehen heute nirgends strukturiert: braucht ein kleines Kommando zum Notieren, sonst bleibt die Datei bei diesen Abschnitten leer.
- Ort der Datei: versioniert (`docs/handoff/`) erzeugt Rauschen in jedem PR und Konflikte; unversioniert unter `.claude/workflows/` ist geschützt und sitzungsübergreifend im selben Arbeitsordner lesbar (Übergabe `--same` bleibt im selben Worktree).

## Analysis

**Type:** Feature (mit vier Fehlerbehebungen im selben Bereich)

### Geprüfte Fakten (Plan-Agent, 2026-12-05)

- State liegt im Haupt-Repo (`workflow.py:1602`, `hook_utils.py:1632-1650`), `.claude/workflows/` ist ignoriert (`.gitignore:38`); nur der Zeiger auf den aktiven Workflow ist worktree-lokal. Eine `--same`-Nachfolgerin sieht State und `_handoff/<name>.md`. Unterordner `_log`, `_archive` existieren schon.
- Pfade in der Übergabe-Datei repo-relativ (Spec/Briefing liegen im Worktree).
- `start_session` liefert nur `(bool, str)` (`herdr_bridge.py:855-901`); Pane-ID nur im Text. Bausteine für Nachprüfung: `_hc_pane_info` (`:1232`), `_pp_list` (`:627`). Eigene Pane: `_pane()` (`:117`, `HERDR_PANE_ID`); Vorgängerin: `OPENSPEC_HANDOFF_PREV_PANE`.
- #706 Fehler 1 behoben (4.35.0, `_hc_settled`). Offen: #706-2 (`workflow.py:6670-6672`), #719-1 (keine Prüfung nach Start), #719-2 (kein Schließ-Satz), #716 (`herdr_bridge.py:1249-1259`), #701 (`workflow.py:6476-6485`, Aufruf `:6704`).
- `workflow.py context` wird nur am Ende der Befehle 10–50 aufgerufen (nach Freigabe bzw. nach VERIFIED/GREEN): Grenzen 10→20, 20→30, 30→40, 40→50, 50→60. PO-Freigabe, Adversary-Kontingent und Fix-Loop sind nicht berührt.
- `phase_listener.py` (~585-600) schreibt den State selbst, `cmd_complete` archiviert über `_finalize_archive`: `_save_active` allein reicht als Andockpunkt nicht.
- Grundkontext einer Sitzung 50–85k Token (`.claude/context_usage/*.json`, `baseline_tokens`).

### Technical Approach

**A. Übergabe-Datei** (neues Modul `core/hooks/handoff_file.py`)
- Ort `.claude/workflows/_handoff/<workflow>.md` (unversioniert, neben dem State, nur über `workflow.py` beschreibbar). Verworfen: `docs/handoff/` (eine Datei je Issue in jedem PR, Konflikte, kein Schreibschutz).
- Inhalt aus dem State: Ziel (`issue_brief`), Stand (Phase, Freigabe, Verdict), Entscheidungen, offene Punkte (inkl. `waiting_on`), nächster Schritt (`expected_footer_command`), Dateien (Spec, Kontext, Briefing, Test-Artefakte, `affected_files`, optionale Zeilenbereiche). Trägt den Wiedereinstieg auch ohne Notizen.
- Obergrenze 60 Zeilen / 4000 Bytes; älteste Notizen fallen zuerst weg.
- Zentrale Funktion `write_handoff(data)`: aufgerufen aus `_save_active` und aus `phase_listener` (Import, fail-open); bei `complete` wird die Datei entfernt. Nur schreiben, wenn sich der Inhalt ändert; atomar; Fehler nur als Warnung, nie Abbruch des Phasenwechsels.
- Neues Kommando `workflow.py note "<Text>" [--offen] [--datei pfad:von-bis]`.

**B. Wiedereinstieg**
- Neues Kommando `workflow.py resume <N|name>`: find + switch + Status + Inhalt der Übergabe-Datei; bei mehreren Treffern der erste (wie `find`), bei keinem „KEIN laufender Workflow“. Ersetzt den dreizeiligen Block in 12 Befehlstexten (spart ~105 Bytes je Datei, ~1250 gesamt).
- `session_banner.build_output` bettet den Inhalt bei aktivem Workflow in `additionalContext` ein (hart gekürzt, alle Quellen inkl. `clear`/`compact`), statt nur den Pfad zu nennen.
- `handoff_same_prompt` verweist auf `resume` statt „Nenne … Stand“; `workflow.py phase` gibt `HANDOFF_FILE=<pfad>` aus.
- Checkpoint-Blöcke der Befehle bleiben strukturell unverändert (`test_clear_checkpoint_blocks.py`).
- Cloud-Weg (`handoff` in die Cloud): Datei ist dort nicht vorhanden; Startauftrag nennt den Kerninhalt selbst.

**C. Frische Sitzung an jeder Phasengrenze**
- `cmd_context` meldet `CONTEXT_HANDOFF=on` an jeder Grenze, wenn `_same_handoff_possible()` gilt und der Verlauf seit Sitzungsstart um mindestens `autonomy.handoff_min_growth_tokens` (Default 20000) gewachsen ist; ohne eigene Messung gilt das alte Schwellen-Verhalten.
- `autonomy.handoff_each_phase: false` (nur Literal `false`, über `trusted_config`) stellt das alte Schwellen-Verhalten wieder her.
- Begründung Mindestwachstum: ein Sitzungsstart kostet den Grundkontext (50–85k Token); bei 10–20k Verlauf spart der Wechsel weniger, als er kostet. Der Wert wird nach der Messung mit dem Token-Report (#738) nachgestellt.
- Befehlstexte 10–50 bleiben dafür unverändert (reagieren schon auf `CONTEXT_HANDOFF=on`). Ohne herdr/Cloud unverändert; im Modus manual nennt der Kontext-Hinweis die Übergabe-Datei.

**D. Fehler**
- #701: Hook-Pfad bei `--same` relativ zur Worktree-Wurzel (bzw. absolut im Plugin-Betrieb).
- #706-2: Vermerk `handoff_same` speichert die Pane der Aufruferin; `already` nur bei Vermerk aus derselben Pane (Vermerk ohne Pane zählt wie bisher). Keine herdr-Lebendprüfung an dieser Stelle (frische Sitzung ist anfangs noch kein Agent → Doppelstarts).
- #719-1: `start_session` gibt die neue Pane zurück; nach dem Start kurze Nachprüfung (Pane existiert), erst dann `STARTED=yes`, sonst `STARTED=no` mit Grund.
- #719-2: beide Startaufträge enthalten den Satz, dass die Nachfolgerin die Vorgängerin schließt, mit Rückfallbefehl `handoff-cleanup <pane>` (nicht `herdr tab close`, wegen Tabs mit mehreren Panes).
- #716: `handoff-cleanup` schließt auch bei letzter Marke ✅, wenn der Übergabe-Vermerk die Vorgänger-Pane belegt; nie bei ❗/‼️. `handoff` gibt die Pflicht-Endzeile als `FOOTER=⏳ …` aus.

### Affected Files

| Datei | Change |
|---|---|
| `core/hooks/handoff_file.py` | CREATE |
| `core/hooks/workflow.py` | MODIFY |
| `core/hooks/herdr_bridge.py` | MODIFY |
| `core/hooks/session_banner.py` | MODIFY |
| `core/hooks/phase_listener.py` | MODIFY |
| `core/hooks/hook_utils.py` (Kontext-Hinweis), ggf. `bash_gate.py` (resume/note zulassen) | MODIFY |
| `core/commands/{10,20,30,40,50,60,70,80,81,82,83,99}-*.md` + `skills/*/SKILL.md` (Generat) | MODIFY |
| `config.yaml` (Abschnitt `autonomy`, nur kommentierte Beispielzeilen) | MODIFY |
| `docs/architektur.md`, `docs/befehle/80-workflow.md`, `docs/befehle/10-context.md` | MODIFY |
| `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md`, `README.md` (Version 4.36.0) | MODIFY |
| `tests/test_feat_739_*.py` | CREATE |
| `tests/test_context_stop_658.py` (215-236), `tests/test_skills_sync.py` (289-291), `tests/test_feat_696_handoff_same.py`, `tests/test_guard_quote_vs_write_276.py` | MODIFY |

### Scope / Risk

- ca. 450–650 LoC Code, 300–450 LoC Tests. Risiko hoch (Phasenwechsel, Hook-Code).
- Reihenfolge: D (Aufräumen verlässlich) → A → B → C → Doku/Version.
- Byte-Budgets: Gewinn aus `resume` reicht für höchstens einen kurzen Satz je Datei; keine neuen Absätze in Befehlstexten.
- Autark (#622): die wirksame Config dieses Repos wird nicht geändert. Verlangt das Gate für die Beispielzeilen in `config.yaml` einen Override, steht das Beispiel stattdessen nur in `docs/befehle/80-workflow.md`.

### Open Questions

Keine an den PO. Die Abweichung vom Issue-Wortlaut „jede Phasengrenze“ durch das Mindestwachstum wird im Briefing als Entscheidung offengelegt.
