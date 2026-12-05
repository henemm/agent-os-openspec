---
entity_id: feat-743-uebergabe-seitenleiste
type: feature
created: 2026-12-05
updated: 2026-12-05
status: draft
version: "1.0"
workflow: feat-743-uebergabe-seitenleiste
tags: [auftrag, workflow, herdr, handoff, arbeitsbereich, seitenleiste, aufraeumen, epic-734]
---

# Übergabe des nächsten Auftrags-Issues als eigener Eintrag in der herdr-Seitenleiste (Issue #743)

## Approval

- [ ] Approved

## Purpose

Die lokale Übergabe für das nächste Issue eines Auftrags (`workflow.py handoff --start`) startet die Folgesitzung bisher als Tab im Arbeitsbereich der Vorgängerin (#694). Vorgabe des PO vom 2026-12-05: neue Sitzungen gehören als eigener Eintrag in die Seitenleiste von herdr (eigener Arbeitsbereich), nicht in einen Tab. Neu startet `handoff --start` einen eigenen Arbeitsbereich „#N Kurztitel" und räumt den leeren Arbeitsbereich der Vorgängerin nach sauberer Übergabe wieder weg; `handoff --same` (gleiche Aufgabe, Phasengrenze) übernimmt den Platz der Vorgängerin im selben Arbeitsbereich: Der Seitenleisten-Eintrag der Aufgabe bleibt derselbe, es entsteht kein zweiter Eintrag. Technisch startet die Nachfolgerin in einem Übergangs-Tab desselben Arbeitsbereichs; das Aufräumen schließt den Tab der Vorgängerin, sodass am Ende wieder genau ein Tab steht. Damit dabei kein Tab stehen bleibt, prüft das Aufräumen wiederholt nach (#706 Fehler 1).

## Source

- **File:** `core/hooks/herdr_bridge.py`, `core/hooks/workflow.py`, `core/commands/60-validate.md`, `core/commands/80-workflow.md`
- **Identifier:** `herdr_bridge.start_session`, `herdr_bridge._ss_workspace` (neu), `herdr_bridge._hc_close`, `herdr_bridge._hc_settled`, `workflow.cmd_handoff`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `herdr_bridge.start_session`, `_ss_tab`, `_ss_split` (#667, #694) | function | bestehende Rückfallkette Tab, dann Split; bekommt davor den Arbeitsbereich-Weg |
| `herdr_bridge._pp_call`, `_pp_log`, `_pane`, `_binary` | function | fail-open-Aufruf mit Zeitlimit, Log in `.claude/herdr_plan_pane.log`, Pane-Erkennung |
| `herdr_bridge.start_predecessor_cleanup`, `run_handoff_cleanup`, `_hc_close`, `_hc_settled` (#694) | function | Aufräumen der Vorgängerin durch die Nachfolgerin; `_hc_close` wird um den fremden Arbeitsbereich erweitert, `_hc_settled` um wiederholtes Nachprüfen |
| `herdr_bridge.open_plan_pane` / Runner `plan-pane` (#476) | function | Plan-Fenster als Split des eigenen Panes; unverändert, nur per Test für den neuen Arbeitsbereich belegt |
| `workflow.cmd_handoff`, `_handoff_same_start`, `_handoff_label`, `handoff_prompt` | function | `--start` ruft mit `workspace=True`; `--same --start` bleibt unverändert |
| `hook_utils.auftrag_owner_key`, `auftrag_path` | function | Auftrag je Arbeitsbereich (`herdr-<HERDR_WORKSPACE_ID>`), Pfad der Auftragsdatei |
| `queue add` im Startauftrag | CLI | legt den Auftrag im neuen Arbeitsbereich neu an, kein neuer Mechanismus |
| herdr-CLI `workspace create`, `workspace close`, `pane get`, `pane list`, `pane run`, `tab create`, `pane split`, `pane close`, `agent wait` | tool | live geprüft mit herdr 0.9.5 am 2026-12-05 (siehe `docs/context/feat-743-uebergabe-seitenleiste.md`) |
| Env `HERDR_WORKSPACE_ID`, `HERDR_PANE_ID`, `HERDR_BIN_PATH`, `OPENSPEC_HANDOFF_PREV_PANE` | env | eigener Arbeitsbereich und Pane, Binary, Vorgängerin |
| `scripts/sync_skills.py` | tool | Skills nach Textänderung neu erzeugen |
| docs/specs/feat-694-handoff-tab.md, tests/test_handoff_tab_694.py, tests/test_handoff_667.py | spec/test | Vorarbeit; Fake-herdr-Muster; Erwartung `tab create` für `--start` ändert sich |
| Issue #743, Epic #734; #706 Fehler 1 (in Scope); #706 Fehler 2, #716, #692 (nicht Teil) | issue | Auftrag und Abgrenzung |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/herdr_bridge.py | MODIFY | `start_session(prompt, cwd, label=None, workspace=False)`, neue `_ss_workspace`; `_hc_close` mit fremdem Arbeitsbereich und Auftragsdatei-Löschung; `_hc_settled` prüft wiederholt nach (#706 Fehler 1) |
| core/hooks/workflow.py | MODIFY | `cmd_handoff --start` ruft `start_session(..., workspace=True)`; Docstrings |
| core/commands/60-validate.md, core/commands/80-workflow.md | MODIFY | „neuer Tab“ wird „eigener Eintrag in der Seitenleiste (Arbeitsbereich), Rückfall Tab, dann Split“ |
| docs/befehle/80-workflow.md | MODIFY | gleiche Textänderung |
| skills/*/SKILL.md | REGENERATE | `python3 scripts/sync_skills.py` |
| tests/test_handoff_workspace_743.py | CREATE | Tests zu den ACs mit Fake-herdr (Muster `test_handoff_tab_694.py`) |
| tests/test_handoff_tab_694.py, tests/test_handoff_667.py | MODIFY | Tests, die für `handoff --start` einen `tab create` als Erstweg erwarten, werden auf `workspace create` angepasst; Tab bleibt als Rückfall und für `--same` getestet |
| CHANGELOG.md, .claude-plugin/plugin.json, CLAUDE.md (Versionszeile) | MODIFY | Version 4.35.0 |

Nicht geändert: `config.yaml` und jede Gate-Config (autarker Auftrag, keine Schritte mit override), `hooks/hooks.json`, Plan-Pane-Runner, Cloud-Weg (`create_session`), `_handoff_same_start`.

### Estimated Changes

- Files: 2 Hooks, 2 Befehle, 1 Doku, 3 Testdateien, 3 Versionsdateien, Generat
- LoC: ca. +390/-30 (Code ca. 150, Tests ca. 240)
- Risk Level: HIGH (Hook-Code; Aufräumen schließt Arbeitsbereiche) — Adversary mit zwei Runden

### Out of Scope

- #716 (letzte Marke ✅ statt ⏳ verhindert Aufräumen), #706 Fehler 2 (`already`), #692 (Plan-Fenster bleiben stehen, außer dem Teilaspekt in AC-18): eigene Issues; die Vorbedingungen des Aufräumens (idle/done, letzte Marke ⏳) bleiben unverändert. In Scope ist nur #706 Fehler 1 (Einmal-Prüfung)
- `handoff --same --start`: Startweg bleibt unverändert (Übergangs-Tab im eigenen Arbeitsbereich)
- Neuer Mechanismus für den Auftrag im neuen Arbeitsbereich: der Startauftrag legt ihn per `queue add` neu an

## Implementation Details

Neue Konstanten sind nicht nötig; alle Aufrufe laufen über `_pp_call` (fail-open, Zeitlimit).

1. **Start im eigenen Arbeitsbereich.** `start_session(prompt, cwd, label=None, workspace=False)`. Bei `workspace=True` zuerst `_ss_workspace`: `workspace create --cwd <cwd> [--label <label>] --env OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane> --no-focus`. Neues Pane aus `result.root_pane.pane_id`, Arbeitsbereich aus `result.workspace.workspace_id`. Unbrauchbare Antwort (kein Pane, Pane gleich eigenem Pane, Arbeitsbereich gleich dem eigenen, Exit ungleich 0, Zeitlimit, kein JSON) führt zur Log-Zeile `handoff: workspace create …, Rueckfall Tab` und weiter mit dem bisherigen Tab-Weg, danach Split. War der Arbeitsbereich schon angelegt, aber unbrauchbar (Pane oder eigener Arbeitsbereich), wird er per `workspace close <neu>` geschlossen (nie der eigene) und der Rückfall läuft. Scheitert `pane run` im neuen Arbeitsbereich: `workspace close <neu>` und Abbruch `(False, Grund)` wie heute beim Tab, kein zweiter Startversuch. Erfolg: Log `handoff: OK: Sitzung in <pane> (Arbeitsbereich <ws>) gestartet`.
2. **Aufrufer.** `workflow.cmd_handoff` (`--start`) ruft `start_session(prompt, root, label, workspace=True)`. `_handoff_same_start` bleibt unverändert (Default `workspace=False`): Die Nachfolgerin startet in einem Übergangs-Tab desselben Arbeitsbereichs, das Aufräumen schließt den Tab der Vorgängerin; der Seitenleisten-Eintrag bleibt derselbe, am Ende steht wieder genau ein Tab.
3. **Aufräumen `_hc_close(binary, prev, me)`.** Arbeitsbereich der Vorgängerin per `pane get <prev>` (`result.pane.workspace_id`); nicht ermittelbar: eigener Arbeitsbereich wie bisher. Ist er ein anderer als der eigene (`HERDR_WORKSPACE_ID`): `pane list --workspace <der andere>`. Enthält er ausschließlich die Vorgängerin und ihre Plan-Panes (Token `owner=<prev>`, kein Agent) und nicht das eigene Pane, dann `workspace close <der andere>`; läuft dort noch anderes, nur Plan-Panes und Vorgängerin einzeln per `pane close`. Gleicher Arbeitsbereich: Verhalten exakt wie bisher (Tab schließen bzw. einzelne Panes). Nie den eigenen Arbeitsbereich schließen, nie das eigene Pane. Die Vorbedingungen (idle/done, Nachprüfung, letzte Marke ⏳) bleiben unverändert.
   **Wiederholte Nachprüfung (#706 Fehler 1):** `_hc_settled` gibt nicht mehr beim ersten „Nachprüfung working“ auf, sondern wiederholt `agent wait` plus Nachprüfung, bis die Vorgängerin idle/done bleibt oder die Gesamtfrist (`--timeout-ms`, Default 30 Minuten) abgelaufen ist; danach wie bisher nichts schließen, Log-Zeile. So bleibt beim `--same`-Übergangs-Tab kein Tab stehen, wenn das Footer-Gate den Turn kurz wieder aufnimmt.
4. **Auftragsdatei.** Nach erfolgreichem `workspace close` der Vorgängerin wird `<Haupt-Repo>/.claude/auftrag/herdr-<alter Arbeitsbereich>.json` gelöscht, aber nur, wenn die Datei einen gültigen Übergabe-Vermerk (`handoff`) trägt; sonst bleibt sie unangetastet. Fail-open, Log-Zeile.
5. **Auftrag im neuen Arbeitsbereich.** Der Startauftrag (`handoff_prompt`) enthält unverändert `queue add`; dadurch entsteht die Datei `herdr-<neuer Arbeitsbereich>.json` und die Nachfolgerin erkennt den Auftrag als ihren.
6. **Plan-Fenster.** Entsteht durch die neue Sitzung per Split ihres eigenen Panes im neuen Arbeitsbereich, kein Code nötig (AC-18 belegt es per Test); das der Vorgängerin verschwindet mit deren Arbeitsbereich.
7. **Texte und Version.** Befehlstexte, `docs/befehle/80-workflow.md` und Docstrings sprechen von eigenem Eintrag in der Seitenleiste (Arbeitsbereich), Rückfall Tab, dann Split; danach `python3 scripts/sync_skills.py`. Version 4.35.0 in `.claude-plugin/plugin.json`, `CLAUDE.md`-Versionszeile und `CHANGELOG.md`.
8. **Kein Breaking Change.** Ohne herdr (`_pane()` ist None), in der Cloud und beim Weg `inline` unverändert; Parameter-Default `False`; ältere herdr-Versionen ohne `workspace create --env` fallen auf den Tab zurück.

## Expected Behavior

- **Input:** herdr-Umgebung (`HERDR_ENV`, `HERDR_PANE_ID`, `HERDR_WORKSPACE_ID`, `HERDR_BIN_PATH`), Auftrag mit nächstem Issue M; bei der Nachfolgerin Env `OPENSPEC_HANDOFF_PREV_PANE`
- **Output:** `handoff --start` meldet wie bisher `STARTED=yes|no|already`; die Nachfolgerin läuft als eigener Eintrag „#M Titel“ in der Seitenleiste; bei `handoff --same` bleibt es derselbe Eintrag
- **Side effects:** bei `--same` Übergangs-Tab im selben Arbeitsbereich, danach wieder genau ein Tab; bei `--start` neuer herdr-Arbeitsbereich ohne Fokuswechsel; später Schließen des leeren Arbeitsbereichs der Vorgängerin samt Plan-Fenster und Löschen deren Auftragsdatei (nur mit Übergabe-Vermerk); Log-Zeilen in `.claude/herdr_plan_pane.log`

## Known Limitations

- Die Erkennung der Übergabe (Marke ⏳) bleibt wie in #694; bei ✅ oder Zeitüberschreitung bleibt der Arbeitsbereich stehen (#716 getrennt).
- Läuft im Arbeitsbereich der Vorgängerin noch eine fremde Sitzung (etwa die orchestrierende), bleibt der Arbeitsbereich stehen; nur die Vorgängerin und ihre Plan-Panes werden geschlossen.
- Der Echtlauf mit herdr ist aus der Cloud nicht ausführbar; belegt ist er gegen das Fake-Binary, das Antwortformat ist live mit herdr 0.9.5 geprüft.
- Bei Rückfall auf Tab oder Split stapeln sich wieder Elemente im Arbeitsbereich der Vorgängerin (wie vor diesem Issue), das Aufräumen greift dann wie in #694.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Das nächste Issue eines Auftrags startet als eigener, beschrifteter Eintrag in der herdr-Seitenleiste, nicht als Tab
- [ ] Nach sauberer Übergabe verschwindet der leere Arbeitsbereich der Vorgängerin samt Plan-Fenster; ein Arbeitsbereich mit weiteren Sitzungen bleibt stehen
- [ ] Ohne herdr und in der Cloud ändert sich nichts; bei `handoff --same` bleibt der Seitenleisten-Eintrag derselbe und es steht am Ende wieder genau ein Tab
- [ ] Das Aufräumen gibt bei kurzzeitig wieder arbeitender Vorgängerin nicht auf, sondern prüft bis zur Frist nach
- [ ] Das Plan-Fenster entsteht im neuen Arbeitsbereich und verschwindet bei der Vorgängerin mit deren Arbeitsbereich
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf `pytest tests/` grün, kein `pytest.skip` zur Entschärfung), Skills ohne Drift, Version 4.35.0 veröffentlicht

## Acceptance Criteria

- **AC-1:** Given Weg `herdr` und ein Fake-herdr, das `workspace create`-JSON mit `workspace.workspace_id` und `root_pane.pane_id` liefert / When `workflow.py handoff --start` läuft / Then ruft es `workspace create --cwd <Projekt-Root> --label <Label> --env OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane> --no-focus` und danach `pane run <neues Root-Pane>` mit `exec claude` und dem Startauftrag auf, ruft weder `tab create` noch `pane split` auf und meldet `STARTED=yes`
  - Test: tests/test_handoff_workspace_743.py::test_workspace_create_with_label_env_no_focus

- **AC-2:** Given ein Fake-herdr, dessen `workspace create` fehlschlägt (Exit ungleich 0), kein JSON, kein Pane, das eigene Pane oder den eigenen Arbeitsbereich liefert oder hängt (Zeitlimit) / When `handoff --start` läuft / Then steht in `.claude/herdr_plan_pane.log` die Zeile `handoff: workspace create …, Rueckfall Tab`, es wird `tab create` und danach `pane run` aufgerufen und `STARTED=yes` gemeldet
  - Test: tests/test_handoff_workspace_743.py::test_workspace_failure_falls_back_to_tab_with_log

- **AC-3:** Given `workspace create` und `tab create` scheitern / When `handoff --start` läuft / Then fällt es auf `pane split <eigenes Pane> --direction right … --env OPENSPEC_HANDOFF_PREV_PANE=<eigenes Pane>` zurück, ruft `pane run` auf und meldet `STARTED=yes` (Kette Arbeitsbereich, Tab, Split)
  - Test: tests/test_handoff_workspace_743.py::test_chain_workspace_tab_split

- **AC-4:** Given ein Fake-herdr, bei dem `workspace create` gelingt und `pane run` im neuen Arbeitsbereich fehlschlägt / When `handoff --start` läuft / Then wird `workspace close <neuer Arbeitsbereich>` aufgerufen, es folgt kein `tab create`, `pane split` oder zweiter `pane run`, die Ausgabe lautet `STARTED=no` mit `REASON=<kurz>`, Exit 0, und es wird kein `handoff`-Vermerk geschrieben
  - Test: tests/test_handoff_workspace_743.py::test_pane_run_failure_closes_new_workspace

- **AC-5:** Given ein Fake-herdr, das als neues Pane das eigene Pane oder als neuen Arbeitsbereich den eigenen zurückgibt / When `handoff --start` läuft / Then werden weder `pane run`, `pane close` noch `workspace close` mit dem eigenen Pane bzw. eigenen Arbeitsbereich als Ziel aufgerufen
  - Test: tests/test_handoff_workspace_743.py::test_never_targets_own_pane_or_workspace

- **AC-6:** Given `handoff --same --start` / When es läuft / Then wird kein `workspace create` aufgerufen, die Sitzung startet per `tab create` im eigenen Arbeitsbereich (kein zweiter Seitenleisten-Eintrag), und nach dem Aufräumen der Vorgängerin steht im Arbeitsbereich wieder genau ein Tab
  - Test: tests/test_handoff_workspace_743.py::test_same_start_uses_tab_not_workspace

- **AC-7:** Given Vorgängerin idle mit letzter Marke ⏳ in einem anderen Arbeitsbereich (per `pane get`), der nur sie und Plan-Panes mit Token `owner=<prev>` enthält, nicht das eigene Pane / When der Runner `handoff-cleanup` läuft / Then ruft er `workspace close <Arbeitsbereich der Vorgängerin>` genau einmal auf, schließt keine einzelnen Panes und nie den eigenen Arbeitsbereich
  - Test: tests/test_handoff_workspace_743.py::test_cleanup_closes_foreign_empty_workspace

- **AC-8:** Given dieselbe Lage, aber der fremde Arbeitsbereich enthält zusätzlich ein weiteres Pane (andere Sitzung oder Shell) / When der Runner läuft / Then wird kein `workspace close` aufgerufen, sondern nur die Vorgängerin und ihre Plan-Panes werden einzeln per `pane close` geschlossen, das weitere Pane bleibt
  - Test: tests/test_handoff_workspace_743.py::test_cleanup_keeps_workspace_with_other_sessions

- **AC-9:** Given Vorgängerin im selben Arbeitsbereich wie die Nachfolgerin, oder `pane get` liefert keinen Arbeitsbereich / When der Runner läuft / Then verhält er sich exakt wie in #694 (`tab close` bei reinem Tab, sonst einzelne `pane close`), ohne `workspace close`
  - Test: tests/test_handoff_workspace_743.py::test_cleanup_same_workspace_unchanged

- **AC-10:** Given ein erfolgreiches `workspace close` der Vorgängerin / When die Auftragsdatei `<Haupt-Repo>/.claude/auftrag/herdr-<alter Arbeitsbereich>.json` einen Übergabe-Vermerk `handoff` trägt / Then wird sie gelöscht; ohne Vermerk, mit ungültigem Vermerk oder ohne Datei bleibt sie unangetastet bzw. es gibt keinen Fehler, und in allen Fällen endet der Runner mit Exit 0
  - Test: tests/test_handoff_workspace_743.py::test_auftrag_file_removed_only_with_handoff_marker

- **AC-11:** Given die Vorbedingungen des Aufräumens nicht erfüllt (bis zur Frist nicht idle/done, letzte Marke nicht ⏳) / When der Runner läuft / Then wird auch im fremden Arbeitsbereich nichts geschlossen und keine Auftragsdatei gelöscht
  - Test: tests/test_handoff_workspace_743.py::test_cleanup_preconditions_unchanged

- **AC-12:** Given kein herdr (`HERDR_PANE_ID` fehlt), Cloud (`CLAUDE_CODE_REMOTE`) und Weg `inline` / When `handoff --start` läuft / Then wird kein herdr-Aufruf gemacht und die Ausgabe ist gegenüber 4.34.0 unverändert; `start_session` ohne `workspace`-Argument ruft kein `workspace create` auf (Default `False`)
  - Test: tests/test_handoff_workspace_743.py::test_without_herdr_cloud_inline_unchanged

- **AC-13:** Given der Startauftrag der Nachfolgerin / When er ausgegeben wird / Then enthält er unverändert `queue add` und alle Bausteine aus #667/#694
  - Test: tests/test_handoff_workspace_743.py::test_start_prompt_still_contains_queue_add

- **AC-14:** Given die Befehlstexte `core/commands/60-validate.md`, `core/commands/80-workflow.md`, `docs/befehle/80-workflow.md` und die erzeugten Skills / When der Absatz zur herdr-Übergabe gelesen wird / Then sprechen sie vom eigenen Eintrag in der Seitenleiste (Arbeitsbereich) mit Rückfall Tab, dann Split, nicht mehr nur von „neuem Tab“, und `python3 scripts/sync_skills.py --check` meldet keine Drift
  - Test: tests/test_handoff_workspace_743.py::test_command_texts_say_workspace_and_skills_in_sync

- **AC-15:** Given die Bestandstests zu `handoff --start` mit Fake-herdr (`test_handoff_tab_694.py`, `test_handoff_667.py`) / When sie nach der Änderung laufen / Then erwarten sie `workspace create` als Erstweg, prüfen Tab und Split als Rückfall und für `--same`, und bleiben grün; alle übrigen Tests der Dateien laufen unverändert grün
  - Test: tests/test_handoff_tab_694.py::test_tab_create_with_env_label_no_focus

- **AC-16:** Given die Versionsdateien / When gelesen / Then stehen `.claude-plugin/plugin.json`, die Versionszeile in `CLAUDE.md` und ein CHANGELOG-Eintrag auf 4.35.0, und keine Gate-Config (`config.yaml`) ist geändert
  - Test: tests/test_handoff_workspace_743.py::test_version_4_35_0_consistent

- **AC-17:** Given ein Fake-herdr, dessen `pane get` der Vorgängerin beim ersten Mal `working`, beim zweiten Mal `idle` liefert, letzte Marke ⏳ / When der Runner `handoff-cleanup` läuft / Then prüft er wiederholt nach und schließt den Tab (gleicher Arbeitsbereich) bzw. den Arbeitsbereich (fremd, AC-7) der Vorgängerin; bleibt der Status bis zur Gesamtfrist (`--timeout-ms`, im Test verkürzt) `working`, wird nichts geschlossen, es steht eine Log-Zeile im Log und der Runner endet mit Exit 0
  - Test: tests/test_handoff_workspace_743.py::test_cleanup_rechecks_until_settled_or_deadline

- **AC-18:** Given eine Sitzung in einem neuen Arbeitsbereich (eigenes Pane `<wsNeu>:p1`, `HERDR_WORKSPACE_ID=<wsNeu>`) / When das Plan-Fenster geöffnet wird (`plan-pane`-Runner mit Fake-herdr) / Then richtet sich der `pane split` an das eigene Pane dieser Sitzung (also im neuen Arbeitsbereich), nie an ein Pane des alten Arbeitsbereichs; beim Aufräumen nach AC-7 verschwindet das Plan-Fenster der Vorgängerin mit ihrem Arbeitsbereich
  - Test: tests/test_handoff_workspace_743.py::test_plan_pane_splits_own_pane_in_new_workspace

## Test Plan

Automatische Tests, jeweils an eine AC gebunden, ohne Netzwerk, mit tmp-Projekt, Subprozess-Aufruf von `workflow.py` bzw. `herdr_bridge.py` und einem Fake-herdr-Binary (Muster `tests/test_handoff_tab_694.py`), das Aufrufe protokolliert und je Testfall Antworten (JSON, Exit-Code, Hängen, `pane read`-Text, `pane get`, `pane list`) steuert.

- GIVEN Fake mit workspace-create-JSON WHEN `handoff --start` THEN `workspace create` mit Label, Env, `--no-focus`, dann `pane run`, kein Tab/Split (AC-1)
- GIVEN `workspace create` unbrauchbar WHEN `handoff --start` THEN Log-Zeile, Tab-Rückfall (AC-2)
- GIVEN Arbeitsbereich und Tab scheitern WHEN `handoff --start` THEN Split mit Env (AC-3)
- GIVEN `pane run` scheitert WHEN `handoff --start` THEN `workspace close <neu>`, `STARTED=no` (AC-4)
- GIVEN Fake liefert eigenes Pane bzw. eigenen Arbeitsbereich WHEN `handoff --start` THEN nie darauf zugegriffen (AC-5)
- GIVEN `handoff --same --start` WHEN er läuft THEN kein `workspace create`, am Ende ein Tab (AC-6)
- GIVEN fremder Arbeitsbereich nur mit Vorgängerin und Plan-Panes WHEN Aufräumen THEN ein `workspace close` (AC-7)
- GIVEN fremder Arbeitsbereich mit weiterer Sitzung WHEN Aufräumen THEN nur einzelne `pane close` (AC-8)
- GIVEN gleicher Arbeitsbereich oder `pane get` ohne Arbeitsbereich WHEN Aufräumen THEN Verhalten wie #694 (AC-9)
- GIVEN Auftragsdatei mit bzw. ohne `handoff`-Vermerk WHEN `workspace close` THEN Löschung nur mit Vermerk (AC-10)
- GIVEN Vorbedingungen verletzt (bis zur Frist nicht idle/done, Marke nicht ⏳) WHEN Aufräumen THEN nichts geschlossen (AC-11)
- GIVEN ohne herdr, Cloud, inline, Default-Parameter WHEN `handoff --start` THEN unverändert (AC-12)
- GIVEN Startauftrag WHEN ausgegeben THEN `queue add` enthalten (AC-13)
- GIVEN Befehlstexte und Skills WHEN gelesen und `--check` THEN Seitenleiste/Arbeitsbereich, keine Drift (AC-14)
- GIVEN angepasste Bestandstests WHEN `pytest tests/test_handoff_tab_694.py tests/test_handoff_667.py` THEN grün (AC-15)
- GIVEN Versionsdateien WHEN gelesen THEN 4.35.0 überall (AC-16)
- GIVEN `pane get` erst `working`, dann `idle` bzw. dauerhaft `working` WHEN Aufräumen THEN geschlossen bzw. bis zur Frist nichts (AC-17)
- GIVEN Sitzung im neuen Arbeitsbereich WHEN Plan-Fenster THEN Split am eigenen Pane, Plan-Fenster der Vorgängerin geht mit ihrem Arbeitsbereich (AC-18)

Läufe:

- `pytest tests/test_handoff_workspace_743.py tests/test_handoff_tab_694.py tests/test_handoff_667.py tests/test_handoff_668.py` (RED zuerst, dann GREEN)
- Regressionslauf: `pytest tests/`
- `python3 -m py_compile core/hooks/herdr_bridge.py core/hooks/workflow.py`
- `python3 scripts/sync_skills.py --check`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Die Änderung erweitert den bestehenden herdr-Start (#667, #694) um einen vorgeschalteten Schritt mit denselben fail-open-Mustern (Rückfall, Log, Zeitlimit); es entsteht keine neue Architekturebene, kein neuer Hook und keine Gate-Config. Entscheidung: eigener Arbeitsbereich statt Tab, weil der PO neue Sitzungen in der Seitenleiste sehen will (Vorgabe 2026-12-05). Geschlossen wird ein Arbeitsbereich nur, wenn dort ausschließlich die Vorgängerin und ihre Plan-Panes laufen; im Zweifel bleibt er stehen. Reversibel: Default `workspace=False` und der Tab-Rückfall sind der bisherige Weg.
- **Alternative A, `--same` ebenfalls als neuer Arbeitsbereich:** verworfen; gleiche Aufgabe soll den Platz und den Seitenleisten-Eintrag behalten.
- **Alternative B, neuer Auftragsmechanismus für den neuen Arbeitsbereich:** verworfen; `queue add` im Startauftrag genügt.
- **Alternative C, Arbeitsbereich der Vorgängerin immer schließen:** verworfen; dort kann die orchestrierende Sitzung oder eine Shell laufen.

## Changelog

- 2026-12-05: Initial spec created
- 2026-12-05: `--same` klargestellt (gleicher Seitenleisten-Eintrag), #706 Fehler 1 in Scope (AC-17), Plan-Fenster-Teilaspekt von #692 (AC-18)
