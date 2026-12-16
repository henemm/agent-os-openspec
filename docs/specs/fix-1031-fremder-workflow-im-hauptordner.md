---
entity_id: fix-1031-fremder-workflow-im-hauptordner
type: bugfix
created: 2026-12-16
updated: 2026-12-16
status: draft
version: "1.0"
workflow: fix-1031-fremder-workflow-im-hauptordner
tags: [bugfix, hooks, workflow-resolution, main-folder, cross-session, handoff]
test_targets:
  - core/hooks/hook_utils.py
  - core/hooks/workflow.py
  - tests/test_main_folder_owner_1031.py
---

# Fix #1031: Fremder Workflow im Haupt-Ordner

## Approval

- [ ] Approved

## GitHub Issue

- **Issue:** #1031 (Neue Sitzung im Haupt-Ordner erbt Pflicht-Schritt, Übergabe-Datei und herdr-Nummer eines fremden laufenden Workflows)
- **Kontext und Analyse:** `docs/context/fix-1031-fremder-workflow-im-hauptordner.md`

## Purpose

Im Haupt-Ordner teilen sich alle Sitzungen einen Zeiger auf den aktiven Workflow. Eine neue Sitzung, der der laufende Workflow nicht gehört, bekommt dadurch dessen Pflicht-Schritt, dessen Übergabe-Datei und dessen Issue in herdr. Der Fix gibt jedem Workflow im Haupt-Ordner eine Besitzerin: die Auflösung liefert einer fremden Sitzung nichts mehr, die führende Sitzung und ihre Nachfolgerin nach `handoff` oder `/clear` bekommen weiterhin alles.

## Source

- **File:** `core/hooks/hook_utils.py`
- **Identifier:** `resolve_active_workflow()` (Haupt-Ordner-Zweig, Zeilen 2059-2075), dazu `auftrag_owner_key()` (3093) und die Besitzerlogik `_owner_process_alive()` (3170) / `_other_live_session()` (3233)

## Root Cause

- `resolve_active_workflow()` liest im Haupt-Ordner `.claude/active_workflow`, dann `settings.local.json`, dann die Env-Variable, ohne Besitzprüfung. #58 schützt nur Arbeitskopien (Worktrees, Zweig 2038-2057).
- `workflow.py` `_persist_env` (2489, Haupt-Ordner-Zweig 2515-2518) und `_set_active` (2474) schreiben in dieselben geteilten Dateien.
- Der Workflow-Zustand kennt keine Besitzerin.
- Gemessen am 2026-12-16: Hooks (SessionStart, UserPromptSubmit) bekommen `CLAUDE_CODE_SESSION_ID` und `CLAUDE_PID` auch ohne herdr. `settings.local.json` friert den fremden Namen zusätzlich als `OPENSPEC_ACTIVE_WORKFLOW` in jede neue Sitzung ein; auch die Env-Quelle ist also belastet, ein Datei-Schutz allein genügt nicht.
- `_handoff_same_start` (8191) schreibt den Vermerk `handed_over_panes` erst NACH `start_session` (8230, Vermerk 8252). Der SessionStart der Nachfolgerin kann davor laufen. Die Nachfolgerin hat einen anderen Arbeitsbereich, also eine andere Kennung, kennt aber `OPENSPEC_HANDOFF_PREV_PANE`; dieselbe Variable setzt auch das normale `handoff` für ein anderes Issue, sie allein belegt keine Weitergabe.

## Design-Entscheidung

**Gewählt: Variante A.** Zeiger je Sitzung in `.claude/active_workflows/<key>.json` (Felder: `name`, `owner`, `pane`). Der gemeinsame Zeiger bleibt als Rückfall bestehen, jetzt mit Besitzprüfung. Die Kennung `<key>` kommt aus `auftrag_owner_key()` (Muster #613).

Auflösung im Haupt-Ordner:

1. Eigener Zeiger (eigene Kennung; sonst gleicher `CLAUDE_PID`, das ist der `/clear`-Fall), sofern der Workflow existiert.
2. Zeiger der Vorgängerin (`OPENSPEC_HANDOFF_PREV_PANE` entspricht `pane` im Zeiger), nur mit Weitergabe-Vermerk. Den Vermerk setzt `handoff --same --start` VOR dem Start und nimmt ihn bei Fehlstart zurück.
3. Bisherige Kette Datei, settings, env; jeder Kandidat wird geprüft: ohne Besitzer gilt er (Altbestand, `export`); Besitzer lebt und ist fremd, dann übersprungen; Besitzer tot, dann gilt er nur ohne andere lebende Sitzung (wie #613).
4. Sitzung ohne Kennung: unverändert die Kette von heute.

Schreiben: `_persist_env` im Haupt-Ordner legt zusätzlich den eigenen Zeiger an. Abschluss und Abbruch entfernen alle Zeiger auf diesen Namen, den gemeinsamen Zeiger nur, wenn er diesen Namen trägt. `resume` und `switch` machen die Sitzung ausdrücklich zur Besitzerin.

**Verworfene Alternativen:**

- *B, nur Besitzervermerk am gemeinsamen Zeiger:* kleiner, aber ein zweiter `start` nähme der ersten Sitzung ihren Workflow (verletzt Akzeptanz 2).
- *C, `start` im Haupt-Ordner verbieten:* bricht Einzelsitzungs-Projekte (Zusage aus #58).
- *Gemeinsamen Zeiger bei vorhandener Kennung gar nicht mehr lesen:* spart Code, bricht aber den Neustart in Einzelsitzungs-Projekten und den `export`-Weg.
- *Existenzprüfung für jede Quelle:* ändert die heutige FATAL-Meldung und gehört nicht zum Fehler. Sie gilt nur für den neuen eigenen Zeiger.

**Zusage:** Startet eine Sitzung ohne herdr neu (neue Sitzungs- und Prozess-ID) und lebt eine andere Sitzung, bekommt sie keinen automatischen Workflow. Der Wiedereinstieg läuft über `resume` (wie #613).

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `core/hooks/hook_utils.py` `auftrag_owner_key` | function | Sitzungskennung, Schlüssel der Zeiger |
| `core/hooks/hook_utils.py` `_owner_process_alive`, `_other_live_session` | function | Lebt der Besitzer; gibt es eine andere lebende Sitzung |
| `.claude/session-locks/<sid>.json` | file | Registry lebender Sitzungen |
| `core/hooks/workflow.py` `_persist_env`, `_clear_shared_env`, `_finalize_archive`, `_release_and_archive` | function | Schreiben und Räumen der Zeiger |
| `core/hooks/workflow.py` `_handoff_same_start`, `cmd_resume`, `cmd_switch` | function | Weitergabe-Vermerk, ausdrückliche Besitzübernahme |
| `core/hooks/session_banner.py`, `phase_listener.py`, `herdr_bridge.py`, `session_singleton_guard.py` | module | Verbraucher der Auflösung, ohne eigene Änderung; Nachweis über echte Hook-Prozesse |
| `core/hooks/edit_gate.py` | module | Schutzliste für Dateien nur für den Orchestrator |
| `setup.py` | module | Ignorierliste der Projektdateien (`.gitignore`-Einträge) |
| fix-58-worktree-identity-hijack (`docs/specs/fix-58-worktree-identity-hijack.md`) | spec | Worktree-Auflösung bleibt unverändert |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| `core/hooks/hook_utils.py` | MODIFY | Haupt-Ordner-Zweig von `resolve_active_workflow()`: eigener Zeiger, Zeiger der Vorgängerin mit Weitergabe-Vermerk, Besitzprüfung je Kandidat der bisherigen Kette; Hilfsfunktionen zum Lesen der Zeiger |
| `core/hooks/workflow.py` | MODIFY | `_persist_env` schreibt eigenen Zeiger; Räumen in `_finalize_archive`, `_release_and_archive`, `_clear_shared_env` nur bei gleichem Namen; `_handoff_same_start` setzt Vermerk vor `start_session` und nimmt ihn bei Fehlstart zurück; `resume`/`switch` machen zur Besitzerin |
| `core/hooks/edit_gate.py` | MODIFY | `.claude/active_workflows/` in die Schutzliste (neben `.claude/active_workflow`, Zeile 60) |
| `setup.py` | MODIFY | `.claude/active_workflows/` in die Ignorierliste (neben `.claude/session-locks/`, Zeile 80) |
| `tests/test_main_folder_owner_1031.py` | CREATE | Tests der ACs, Zwei-Sitzungen-Test mit echten Hook-Prozessen |
| `CHANGELOG.md` | MODIFY | Eintrag Fix #1031 |
| `.claude-plugin/plugin.json` | MODIFY | Versionserhöhung auf die nächste freie Patch-Nummer (beim Ausliefern gegen `origin/main` bestimmen) |

### Estimated Changes

- Files: 7
- LoC App-Code: ca. +200, Grenze 250. Bei absehbarer Überschreitung anhalten und mit dem PO klären.

### Out of Scope

- Die Worktree-Auflösung aus #58 (unverändert).
- Einblendung, herdr-Anzeige und Gates: sie nutzen die Auflösung und brauchen keine eigene Änderung.
- Warum #1028 im Haupt-Ordner gestartet wurde; ob der Dirigent falsche herdr-Angaben auswertet (nicht untersucht).

## Implementation Details

- Zeiger je Sitzung: `.claude/active_workflows/<key>.json` mit `name`, `owner` (Vermerk wie `_auftrag_owner_record`: Schlüssel, `CLAUDE_PID`, Boot-Id), `pane` (`HERDR_PANE_ID`), atomar geschrieben.
- Besitzprüfung nutzt `_owner_process_alive` und `_other_live_session`; unbekannte PID zählt als lebend (kein vorschnelles Verwaisen).
- Weitergabe-Vermerk: `_handoff_same_start` trägt die eigene Pane vor `start_session` am Workflow ein, damit der SessionStart der Nachfolgerin ihn sieht. Schlägt der Start fehl, wird der Vermerk zurückgenommen. Normales `handoff` für ein anderes Issue setzt den Vermerk nicht.
- Räumen: `_finalize_archive` (5779) entfernt Zeiger auf den archivierten Namen auch bei `clear_active=False`; der gemeinsame Zeiger wird an allen drei Räumstellen (`_finalize_archive` 5797, `_release_and_archive` 5856, `_clear_shared_env` 2556) nur gelöscht, wenn er diesen Namen trägt.
- `cmd_resume` (6755) ruft `cmd_switch`; dieser schreibt den eigenen Zeiger und damit die Besitzübernahme.
- Offen für die RED-Phase: Testaufrufe, die `start` mit einer Kennung und Hooks mit einer anderen aufrufen; Wechselwirkung mit `tests/test_hook_budget_740.py`.

## Expected Behavior

- **Input:** Zwei Sitzungen im selben Haupt-Ordner, eine führt einen Workflow.
- **Output:** Die führende Sitzung und ihre Nachfolgerin lösen den Workflow auf, jede andere Sitzung löst ihn nicht auf (`("", "none")`).
- **Side effects:** Neue Dateien in `.claude/active_workflows/`, vom Git ausgeschlossen und vom Edit-Gate geschützt.

## Known Limitations

- Neustart ohne herdr bei anderer lebender Sitzung: kein automatischer Workflow, `resume` nötig.
- Zwei Sitzungen im selben herdr-Arbeitsbereich (zwei Tabs) teilen sich die Kennung und damit den Zeiger (wie #613).
- Altbestand ohne Besitzer gilt weiterhin für jede Sitzung (bewusst, Rückwärtsverträglichkeit).

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Eine neue Sitzung im Haupt-Ordner zeigt weder Pflicht-Schritt noch Übergabe-Datei noch die herdr-Nummer eines fremden laufenden Workflows
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)
- [ ] Nachweis nach Auslieferung (erst nach Veröffentlichung möglich, daher nicht als testbares AC): an einer echten Abnahmesitzung im Haupt-Ordner neben einem laufenden fremden Workflow bestätigt. Das Issue bleibt bis dahin offen.

## Acceptance Criteria

Alle Tests in `tests/test_main_folder_owner_1031.py`.

- **AC-1:** Given ein laufender Workflow der Sitzung A im Haupt-Ordner / When eine neue Sitzung B startet (Pflicht-Schritt-Einblendung per `session_banner.py`, `phase_listener.py`, herdr-Attrappe als echte Hook-Prozesse) / Then B bekommt weder den Pflicht-Schritt noch die Übergabe-Datei, und die herdr-Attrappe erhält nicht das Issue von A.
  - Test: `tests/test_main_folder_owner_1031.py::test_fremde_sitzung_bekommt_nichts_echte_hooks`
- **AC-2:** Given der Name von A steht nur in `settings.local.json` oder nur in der eingefrorenen Env-Variable `OPENSPEC_ACTIVE_WORKFLOW` / When B die Auflösung ruft / Then B bekommt `("", "none")`.
  - Test: `tests/test_main_folder_owner_1031.py::test_fremder_name_ueber_settings_und_env_wird_uebersprungen`
- **AC-3:** Given Sitzung A führt Workflow X und Sitzung B startet Workflow Y im selben Haupt-Ordner / When beide auflösen / Then A erhält X, B erhält Y, und keine nimmt der anderen den Workflow.
  - Test: `tests/test_main_folder_owner_1031.py::test_zwei_workflows_parallel_stoeren_sich_nicht`
- **AC-4:** Given Sitzung A führt einen Workflow / When `/clear` die Sitzungs-ID wechselt, mit herdr (gleiche Kennung) und ohne herdr (gleicher `CLAUDE_PID`) / Then die Nachfolgerin löst denselben Workflow auf.
  - Test: `tests/test_main_folder_owner_1031.py::test_clear_behaelt_workflow_mit_und_ohne_herdr`
- **AC-5:** Given `handoff --same --start` startet eine Nachfolgerin in einem anderen Arbeitsbereich, deren SessionStart vor dem Ende des Befehls läuft / When die Nachfolgerin auflöst / Then sie bekommt den Workflow der Vorgängerin (Vermerk steht vor dem Start).
  - Test: `tests/test_main_folder_owner_1031.py::test_handoff_same_start_gibt_weiter_auch_vor_befehlsende`
- **AC-6:** Given `handoff --same --start` scheitert beim Start / When der Befehl endet / Then der Weitergabe-Vermerk ist zurückgenommen und eine Sitzung mit `OPENSPEC_HANDOFF_PREV_PANE` bekommt den Workflow nicht.
  - Test: `tests/test_main_folder_owner_1031.py::test_fehlstart_nimmt_vermerk_zurueck`
- **AC-7:** Given ein normales `handoff` für ein anderes Issue (setzt `OPENSPEC_HANDOFF_PREV_PANE`, aber keinen Weitergabe-Vermerk) / When die neue Sitzung auflöst / Then sie bekommt den Workflow der Vorgängerin nicht.
  - Test: `tests/test_main_folder_owner_1031.py::test_normales_handoff_gibt_nicht_weiter`
- **AC-8:** Given zwei Sitzungen mit eigenen Zeigern / When Sitzung A ihren Workflow abschließt oder abbricht (auch mit `clear_active=False`) / Then der Zeiger von B bleibt stehen, und kein Zeiger auf den archivierten Namen bleibt zurück; der gemeinsame Zeiger wird nur gelöscht, wenn er diesen Namen trägt.
  - Test: `tests/test_main_folder_owner_1031.py::test_abschluss_laesst_fremden_zeiger_und_hinterlaesst_keine_waisen`
- **AC-9:** Given Sitzung B ist keine Besitzerin von Workflow X / When B `resume X` oder `switch X` ausführt / Then B löst X auf und ist Besitzerin.
  - Test: `tests/test_main_folder_owner_1031.py::test_resume_und_switch_machen_zur_besitzerin`
- **AC-10:** Given Neustart ohne herdr (neue Sitzungs- und Prozess-ID) bei einer anderen lebenden Sitzung / When die neue Sitzung auflöst / Then sie bekommt keinen automatischen Workflow; nach `resume` bekommt sie ihn.
  - Test: `tests/test_main_folder_owner_1031.py::test_neustart_ohne_herdr_mit_lebender_anderer_sitzung_braucht_resume`
- **AC-11:** Given Altbestand ohne Besitzer, eine Sitzung ohne Kennung, oder ein Einzelsitzungs-Projekt / When aufgelöst wird / Then das Ergebnis ist wie vor dem Fix (Kette Datei, settings, env; Besitzer tot ohne andere lebende Sitzung gilt).
  - Test: `tests/test_main_folder_owner_1031.py::test_altbestand_ohne_kennung_und_einzelsitzung_wie_bisher`
- **AC-12:** Given eine Sitzung in einer Arbeitskopie (#58) / When aufgelöst wird / Then das Ergebnis ist unverändert (nur worktree-lokale Quellen, Env nicht).
  - Test: `tests/test_main_folder_owner_1031.py::test_worktree_aufloesung_unveraendert`

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):

- `pytest tests/test_main_folder_owner_1031.py`: AC-1 mit echten Hook-Prozessen (`session_banner.py`, `phase_listener.py`, herdr-Attrappe) und zwei Sitzungskennungen im selben Ordner; AC-2 bis AC-12 in-process im Stil von `tests/test_workflow_resolution_consolidation.py`
- Regression: `pytest tests/test_workflow_resolution_consolidation.py`, die Tests zu session_singleton_guard, handoff_667, feat_739 und `tests/test_hook_budget_740.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine (es gibt kein Verzeichnis `docs/adr`; Architekturentscheidungen stehen in den Specs)
- **Rationale:** Die Entscheidung steht hier in der Spec. Sie kippt bewusst die YAGNI-Entscheidung aus der #58-Spec, ein Besitzerfeld zu verwerfen. Damals genügte es, im Worktree die Env-Quelle zu streichen, weil Worktrees ihre Zeiger lokal schreiben. Im Haupt-Ordner gibt es keine lokale Ebene: mehrere Sitzungen teilen sich Datei, settings und Env, und die Weitergabe nach `handoff`/`/clear` verlangt eine belegbare Besitzerin. Ohne Besitzerin ist kein Schutz möglich, ohne Zeiger je Sitzung stören sich parallele Workflows (Variante B). Die Worktree-Auflösung aus #58 bleibt unverändert.

## Changelog

- 2026-12-16: Initial spec created
