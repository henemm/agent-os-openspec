---
entity_id: fix-774-handoff-doppelstart
type: bugfix
created: 2026-12-07
updated: 2026-12-07
status: draft
version: "1.0"
workflow: fix-774-handoff-doppelstart
tags: [workflow, herdr, handoff, chain, gate, bugfix, epic-734]
---

# Übergabe an frische Sitzung: Vorgängerin hält an, kein Doppelstart (Issue #774)

## Approval

- [ ] Approved

## Purpose

Nach `handoff --same` arbeitet die Vorgängerin weiter, und derselbe Schritt wird doppelt an frische Sitzungen übergeben (Beleg henemm-infra#602, Plugin 4.42.1): `workflow.py chain` druckt die Entscheidung `CHAIN=` erst nach 6 bis 9 Messzeilen, `… | head -N` schneidet sie ab, die Übergabe ist als Nebenwirkung aber schon gestartet. Neu: (1) `CHAIN=` steht als erste Zeile, (2) eine Sitzung, deren Pane bereits übergeben hat, kann keinen Phasen-Skill, keine Kette, keine Übergabe und keinen Phasenwechsel mehr auslösen, (3) der Übergabe-Vermerk kennt die gestartete Nachfolgerin, sodass eine dritte Sitzung nicht noch einmal startet.

## Source

- **File:** `core/hooks/workflow.py`, `core/hooks/skill_gate.py`, `core/hooks/bash_gate.py`
- **Identifier:** `cmd_chain`, `_handoff_same_start`, `_cmd_handoff_same` (workflow.py); `main`/`skill_name` (skill_gate.py); `main`, `_starts_session` (bash_gate.py)

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `workflow.cmd_chain` (#740) | function | Phasenende in einem Aufruf; Ausgabereihenfolge wird geändert |
| `workflow._handoff_same_start` (#696, #706-2, #716) | function | Schreibt Vermerk `handoff_same` und `handed_over_panes`; bekommt Ziel-Pane `to` und neue `already`-Regel |
| `workflow._handoff_own_pane` / `herdr_bridge._pane` | function | Eigene Pane (`HERDR_PANE_ID`, nur bei `HERDR_ENV=1`), sonst None |
| `herdr_bridge.start_session(info=…)` | function | Liefert die neue Pane in `info["pane"]`; nur gelesen, nicht geändert |
| `workflow.read_active_workflow_fast` | function | State des aktiven Workflows für die Halt-Prüfung in beiden Gates |
| State-Felder `handoff_same`, `handed_over_panes` | state | Vermerk `{phase, next, at, pane}` (#696/#706-2) und dauerhafte Liste übergebener Panes (#716) |
| `bash_gate._starts_session`, `hook_utils._git_segments`, `hook_utils.block` | function | Erkennung von `chain`/`handoff --start`, Segmentierung, Exit 2 mit Klartext |
| `skill_gate.py` (#707) | hook | Matcher `Skill`; Sperre für `/70-deploy` bleibt unverändert |
| `scripts/sync_skills.py` | script | Generiert `skills/*/SKILL.md` aus `core/commands/*.md` |
| docs/specs/fix-700-handoff-same-reset.md, docs/specs/fix-756-kette-reisst.md | spec | Vorarbeit (Vermerk bei Phasenwechsel verwerfen, Übergabe nur aus der Hauptsitzung) |
| Issue #774, #734, #668, #696, #700, #706, #716, #740, #756, #766 | issue | Auftrag, Leitlinie, Vorarbeiten; #755 parallel (nur `cmd_reconcile`, keine Überschneidung) |

## Scope

### Affected Files

| File | Change Type | Description |
|------|-------------|-------------|
| core/hooks/workflow.py | MODIFY | `cmd_chain`: `CHAIN=` zuerst, Docstring angleichen; `_handoff_same_start`: `to` im Vermerk, neue `already`-Regel; Hilfsfunktion „eigene Pane übergeben?“ für beide Gates |
| core/hooks/skill_gate.py | MODIFY | Halt für Phasen-Skills, wenn die eigene Pane in `handed_over_panes` steht (fail-open) |
| core/hooks/bash_gate.py | MODIFY | Halt für `workflow.py chain`, `handoff … --start`, `phase …` aus übergebener Pane (fail-open) |
| core/commands/10-context.md, 20-analyse.md, 30-write-spec.md, 40-tdd-red.md, 50-implement.md | MODIFY | Phasenende-Text: Entscheidung steht in der ersten Zeile von `chain` |
| skills/{10-context,20-analyse,30-write-spec,40-tdd-red,50-implement}/SKILL.md | MODIFY | Neu generiert per `python3 scripts/sync_skills.py` |
| tests/test_chain_740.py | MODIFY | Erwartete Zeilenreihenfolge (`CHAIN=` zuerst) |
| tests/test_feat_696_handoff_same.py, tests/test_fix_700_handoff_same_reset.py, tests/test_handoff_668.py | MODIFY | Nur falls Erwartungen am Vermerk-Format oder an `already` angepasst werden müssen; bestehende Zusagen bleiben |
| tests/test_fix_774_handoff_doppelstart.py | CREATE | Tests zu allen ACs |
| CHANGELOG.md | MODIFY | Eintrag 4.44.1 mit Verweis auf #774 |
| .claude-plugin/plugin.json | MODIFY | Version 4.44.0 → 4.44.1 |
| CLAUDE.md | MODIFY | Versionszeile 4.44.1 |

Nicht geändert: `herdr_bridge.py`, `hooks/hooks.json` (beide Gates sind schon registriert), `record_transition`/`cmd_complete` (#700 bleibt), Befehlstexte 00/60/70.

### Estimated Changes

- Files: 3 Hooks, 5 Befehlstexte + 5 Generate, 1 neue und bis zu 4 angepasste Testdateien, 3 Versions-/Doku-Dateien
- LoC: ca. +330/-20 (Code ca. 80, Befehlstexte ca. 10, Tests ca. 240)
- Risk Level: MEDIUM (Gate-Verhalten in allen Konsumenten, eng an herdr-Pane gebunden, fail-open)

### Out of Scope

- Punkt 4 des Issues (Handmodus nach Intake)
- Variante D (`chain | head` per bash_gate verbieten): Abwehr eines einzelnen Musters, widerspricht Leitlinie #734
- Fernübergabe (#766): schreibt keine lokale Pane der Zielmaschine in die Liste der Quelle; Verhalten unverändert

## Implementation Details

1. **Entscheidung zuerst (`cmd_chain`).** Ausgabe wird `[f"CHAIN={chain}"] + lines + prompt`, also `CHAIN=` vor den Zeilen von `autonomy`, `context` und `handoff --same`, `PROMPT_BEGIN…PROMPT_END` weiter am Ende. Logik und Exit-Code unverändert. Docstring und Befehlstexte 10–50 sagen „Entscheidung steht in der ersten Zeile (`CHAIN=`)“; `skills/` danach mit `python3 scripts/sync_skills.py` neu erzeugen.
2. **Halt für die übergebene Sitzung.** Eine Hilfsfunktion in `workflow.py` (z. B. `own_pane_handed_over()`) liefert True genau dann, wenn `_handoff_own_pane()` eine Pane liefert und diese im `handed_over_panes` des aktiven Workflows steht; jede Ausnahme oder fehlender Workflow → False.
   - `skill_gate.py`: normalisierter Skill-Name (vorhandenes `skill_name`, also ohne `/` und ohne Präfix `agent-os-openspec:`) in der Menge `00-intake`, `01-feature`, `10-context`, `20-analyse`, `30-write-spec`, `40-tdd-red`, `50-implement`, `60-validate`, `70-deploy` und Hilfsfunktion True → `block()`. Dieser Halt wird vor der `/70-deploy`-Prüfung ausgewertet. Andere Skills (80-workflow, 81-…, 90-retro, 99-reset und fremde) bleiben frei.
   - `bash_gate.py`: ein Segment ruft `workflow.py` mit `chain`, mit `handoff` plus `--start` (wie `_starts_session`) oder mit `phase` auf und Hilfsfunktion True → `block()`. Lesende Unterbefehle (`status`, `endstate`, `waiting`, `context`, `resume` usw.) bleiben frei. Prüfung früh in `main()`, neben der #756-Prüfung; ein Fehler in der Prüfung lässt den Befehl durch.
   - Meldung in beiden Gates sinngemäß: „Übergabe ist erfolgt: diese Sitzung hat an eine frische Sitzung übergeben (#774). Nichts weiter starten, Turn mit ⏳ beenden.“ Kein Override-Weg nötig.
3. **Kein Doppelstart (`_handoff_same_start`).** Nach erfolgreichem `start_session(…, info=info)` wird `info.get("pane")` als `to` in den Vermerk geschrieben (nur wenn vorhanden). Neue Regel bei gleicher Phase und gleichem NEXT:
   - Vermerk ohne `to` (Altstand): Verhalten wie bisher (`already` bei Vermerk ohne `pane` oder gleicher Pane, sonst Start).
   - Vermerk mit `to`: Start nur, wenn die eigene Pane gleich `to` ist (die gestartete Nachfolgerin, #706-2 bleibt); in jedem anderen Fall (Absenderin, dritte Pane, keine Pane) `already`.
4. **Version.** 4.44.1 (Patch) in `.claude-plugin/plugin.json` und CLAUDE.md-Versionszeile, CHANGELOG-Eintrag mit Verweis auf #774.

## Expected Behavior

- **Input:** Phasenende mit `workflow.py chain <skill>`; Skill- und Bash-Aufrufe einer Sitzung, deren Pane schon übergeben hat; erneute Übergabe derselben Phase aus anderen Panes
- **Output:** Erste Zeile von `chain` ist `CHAIN=…`; die übergebene Sitzung wird bei Phasen-Skills, Kette, Übergabe mit Start und Phasenwechsel mit Klartext angehalten; eine dritte Pane bekommt `STARTED=already` statt eines zweiten Starts
- **Side effects:** Vermerk `handoff_same` trägt zusätzlich `to`; ohne herdr (`HERDR_PANE_ID` fehlt) keinerlei Änderung im Verhalten

## Known Limitations

- Pane-IDs gelten je Rechner; eine nach Schließen neu vergebene ID könnte theoretisch getroffen werden (herdr zählt fortlaufend, `handed_over_panes` endet mit dem Workflow).
- Die Sperre gilt nur im aktiven Workflow der Sitzung; ein Wechsel auf einen anderen Workflow ist bewusst nicht gesperrt (Leitplanke, keine Täuschungsabwehr, #734).
- Der Echtlauf mit herdr ist nur gegen das Fake-Binary belegt.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Nach einer Übergabe arbeitet nur noch die frische Sitzung am Schritt weiter, und derselbe Schritt wird nicht zweimal übergeben (Beleg: AC-2, AC-5, AC-6)
- [ ] Regressionslauf `pytest tests/` grün, kein `pytest.skip` zur Entschärfung, Version 4.44.1 veröffentlicht

## Acceptance Criteria

- **AC-1:** Given `CONTEXT_HANDOFF=on`, Fake-herdr und Fake-`claude` / When `workflow.py chain 50-implement` läuft / Then ist die erste Ausgabezeile `CHAIN=handoff`, die Messzeilen folgen danach und `PROMPT_BEGIN…PROMPT_END` steht am Ende; ohne Übergabe ist die erste Zeile `CHAIN=call|wait|stop`
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_chain_decision_is_first_line (dazu angepasst: tests/test_chain_740.py)

- **AC-2:** Given aktiver Workflow mit `handed_over_panes: ["w3Z"]` und `HERDR_ENV=1`, `HERDR_PANE_ID=w3Z` / When das Skill-Tool `50-implement`, `/40-tdd-red` oder `agent-os-openspec:60-validate` aufruft / Then blockiert skill_gate mit Exit 2 und der Meldung „Übergabe ist erfolgt … ⏳“; der Skill `80-workflow` geht durch
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_skill_gate_blocks_phase_skills_for_handed_over_pane

- **AC-3:** Given dieselbe übergebene Pane / When Bash `python3 core/hooks/workflow.py chain 50-implement`, `… handoff --same --start` oder `… phase phase6_implement` läuft / Then blockiert bash_gate mit Exit 2; `… status`, `… endstate`, `… waiting` und `… context` gehen durch
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_bash_gate_blocks_start_and_phase_for_handed_over_pane

- **AC-4:** Given `handed_over_panes: ["w3Z"]` und die Nachfolgerin mit `HERDR_PANE_ID=w41` / When sie `50-implement` als Skill und `workflow.py chain 60-validate` aufruft / Then lassen skill_gate und bash_gate beides durch (Exit 0)
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_successor_pane_is_never_blocked

- **AC-5:** Given Vermerk `handoff_same` mit `pane: w3Z`, `to: w41` für die aktuelle Phase und denselben NEXT / When eine dritte Pane `w43` `handoff --same --start` aufruft / Then lautet die Ausgabe `STARTED=already` ohne `tab create`/Workspace-Aufruf; ruft dagegen `w41` auf, wird genau eine Sitzung gestartet (#706-2)
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_third_pane_gets_already_successor_may_restart

- **AC-6:** Given Fake-herdr liefert für die neue Sitzung die Pane `w41` / When `handoff --same --start` aus `w3Z` erfolgreich startet / Then enthält der State `handoff_same.to == "w41"` und `handoff_same.pane == "w3Z"`; ein Altvermerk ohne `to` verhält sich wie bisher (bestehende Tests aus #696/#700/#668 grün)
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_note_records_target_pane_and_legacy_note_unchanged

- **AC-7:** Given kein herdr (`HERDR_ENV`/`HERDR_PANE_ID` fehlen) und ein State mit `handed_over_panes` / When Phasen-Skill und `workflow.py chain` aufgerufen werden / Then lassen beide Gates durch
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_no_herdr_no_effect

- **AC-8:** Given ein kaputter Workflow-State (ungültiges JSON bzw. `handed_over_panes` kein Array) und `HERDR_PANE_ID=w3Z` / When Phasen-Skill und `workflow.py chain` aufgerufen werden / Then lassen beide Gates durch (fail-open), ohne Traceback auf stderr
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_broken_state_fails_open

- **AC-9:** Given `core/commands/{10,20,30,40,50}-*.md`, die generierten `skills/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` / When gelesen / Then nennen die Befehlstexte die erste Zeile als Ort der Entscheidung, `skills/` ist synchron (`sync_skills.py --check` bzw. Vergleich), plugin.json und CLAUDE.md nennen 4.44.1, der CHANGELOG führt 4.44.1 mit #774
  - Test: tests/test_fix_774_handoff_doppelstart.py::test_docs_skills_and_version_consistent

## Test Plan

Automatische Tests ohne Netzwerk, mit tmp-Projekt, Subprozess-Aufrufen von `workflow.py`, `skill_gate.py` und `bash_gate.py`, Fake-herdr-Binary mit Aufrufprotokoll und konfigurierbarer neuer Pane (Helfer aus tests/test_feat_696_handoff_same.py und tests/test_chain_740.py wiederverwenden bzw. analog). Kein Override-Schritt nötig.

- GIVEN `CONTEXT_HANDOFF=on` WHEN `chain` THEN erste Zeile `CHAIN=handoff` (AC-1)
- GIVEN übergebene Pane WHEN Phasen-Skill THEN Exit 2; `80-workflow` frei (AC-2)
- GIVEN übergebene Pane WHEN `chain`/`handoff --start`/`phase` THEN Exit 2; lesende Befehle frei (AC-3)
- GIVEN Nachfolgerin mit anderer Pane WHEN Skill und `chain` THEN Exit 0 (AC-4)
- GIVEN Vermerk mit `to` WHEN dritte Pane übergibt THEN `already`; Nachfolgerin startet (AC-5)
- GIVEN erfolgreicher Start WHEN State gelesen THEN `to` gesetzt; Altvermerk unverändert (AC-6)
- GIVEN kein herdr WHEN Skill und `chain` THEN keine Wirkung (AC-7)
- GIVEN kaputter State WHEN Skill und `chain` THEN fail-open (AC-8)
- GIVEN Doku und Version WHEN gelesen THEN konsistent (AC-9)

Läufe:

- `pytest tests/test_fix_774_handoff_doppelstart.py tests/test_chain_740.py tests/test_feat_696_handoff_same.py tests/test_fix_700_handoff_same_reset.py tests/test_handoff_668.py` (RED zuerst, dann GREEN)
- Regressionslauf `pytest tests/`
- `python3 -m py_compile core/hooks/workflow.py core/hooks/skill_gate.py core/hooks/bash_gate.py`

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine
- **Rationale:** Fehlerbehebung in bestehenden Funktionen und den schon registrierten Gates (skill_gate #707, bash_gate #756), kein neuer Hook, keine neue Config. Gewählt Variante C (Entscheidung zuerst + Halt für übergebene Pane + Ziel-Pane im Vermerk); verworfen A (nur Reihenfolge, Weiterarbeit bliebe möglich), B (ohne Ziel-Pane starten Fremd-/Altsitzungen weiter doppelt) und D (Musterverbot, Abwehr-Härtung gegen Leitlinie #734). Der Halt ist eine Leitplanke gegen Versehen, fail-open und ohne herdr wirkungslos; reversibel durch Entfernen der Prüfungen.

## Changelog

- 2026-12-07: Initial spec created
