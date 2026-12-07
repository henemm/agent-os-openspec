# Adversary Dialog — fix-774-handoff-doppelstart
Spec: docs/specs/fix-774-handoff-doppelstart.md
Datum: 2026-12-07 06:48

## Checkliste
- [x] **Input:** Phasenende mit `workflow.py chain <skill>`; Skill- und Bash-Aufrufe einer Sitzung, deren Pane schon übergeben hat; erneute Übergabe derselben Phase aus anderen Panes
- [x] **Output:** Erste Zeile von `chain` ist `CHAIN=…`; die übergebene Sitzung wird bei Phasen-Skills, Kette, Übergabe mit Start und Phasenwechsel mit Klartext angehalten; eine dritte Pane bekommt `STARTED=already` statt eines zweiten Starts
- [x] **Side effects:** Vermerk `handoff_same` trägt zusätzlich `to`; ohne herdr (`HERDR_PANE_ID` fehlt) keinerlei Änderung im Verhalten
- [x] **AC-1:** Given `CONTEXT_HANDOFF=on`, Fake-herdr und Fake-`claude` / When `workflow.py chain 50-implement` läuft / Then ist die erste Ausgabezeile `CHAIN=handoff`, die Messzeilen folgen danach und `PROMPT_BEGIN…PROMPT_END` steht am Ende; ohne Übergabe ist die erste Zeile `CHAIN=call|wait|stop`
- [x] **AC-2:** Given aktiver Workflow mit `handed_over_panes: ["w3Z"]` und `HERDR_ENV=1`, `HERDR_PANE_ID=w3Z` / When das Skill-Tool `50-implement`, `/40-tdd-red` oder `agent-os-openspec:60-validate` aufruft / Then blockiert skill_gate mit Exit 2 und der Meldung „Übergabe ist erfolgt … ⏳“; der Skill `80-workflow` geht durch
- [x] **AC-3:** Given dieselbe übergebene Pane / When Bash `python3 core/hooks/workflow.py chain 50-implement`, `… handoff --same --start` oder `… phase phase6_implement` läuft / Then blockiert bash_gate mit Exit 2; `… status`, `… endstate`, `… waiting` und `… context` gehen durch
- [x] **AC-4:** Given `handed_over_panes: ["w3Z"]` und die Nachfolgerin mit `HERDR_PANE_ID=w41` / When sie `50-implement` als Skill und `workflow.py chain 60-validate` aufruft / Then lassen skill_gate und bash_gate beides durch (Exit 0)
- [x] **AC-5:** Given Vermerk `handoff_same` mit `pane: w3Z`, `to: w41` für die aktuelle Phase und denselben NEXT / When eine dritte Pane `w43` `handoff --same --start` aufruft / Then lautet die Ausgabe `STARTED=already` ohne `tab create`/Workspace-Aufruf; ruft dagegen `w41` auf, wird genau eine Sitzung gestartet (#706-2)
- [x] **AC-6:** Given Fake-herdr liefert für die neue Sitzung die Pane `w41` / When `handoff --same --start` aus `w3Z` erfolgreich startet / Then enthält der State `handoff_same.to == "w41"` und `handoff_same.pane == "w3Z"`; ein Altvermerk ohne `to` verhält sich wie bisher (bestehende Tests aus #696/#700/#668 grün)
- [x] **AC-7:** Given kein herdr (`HERDR_ENV`/`HERDR_PANE_ID` fehlen) und ein State mit `handed_over_panes` / When Phasen-Skill und `workflow.py chain` aufgerufen werden / Then lassen beide Gates durch
- [x] **AC-8:** Given ein kaputter Workflow-State (ungültiges JSON bzw. `handed_over_panes` kein Array) und `HERDR_PANE_ID=w3Z` / When Phasen-Skill und `workflow.py chain` aufgerufen werden / Then lassen beide Gates durch (fail-open), ohne Traceback auf stderr
- [x] **AC-9:** Given `core/commands/{10,20,30,40,50}-*.md`, die generierten `skills/`, `CHANGELOG.md`, `.claude-plugin/plugin.json`, `CLAUDE.md` / When gelesen / Then nennen die Befehlstexte die erste Zeile als Ort der Entscheidung, `skills/` ist synchron (`sync_skills.py --check` bzw. Vergleich), plugin.json und CLAUDE.md nennen 4.44.1, der CHANGELOG führt 4.44.1 mit #774

## Dialog

### Runde 1
**Adversary:** Beweise die Kernzusagen: (1) `CHAIN=` als erste Zeile, (2) Halt der übergebenen Pane in skill_gate und bash_gate, (3) `to`-Regel ohne Doppelstart, (4) fail-open ohne Traceback, (5) Nachfolgerin nie geblockt. Volle Suite muss grün sein.

**Implementierer (Beleg aus Code und Tests, vom Adversary selbst nachgeprüft):**
- Zieltests: `pytest tests/test_fix_774_handoff_doppelstart.py tests/test_chain_740.py tests/test_feat_696_handoff_same.py tests/test_fix_700_handoff_same_reset.py tests/test_handoff_668.py tests/test_handoff_self_766.py -q` → 56 passed.
- Volle Suite (`python3 -m pytest tests/ -q`, ohne venv): 4694 passed, 1 skipped, 1 failed (`tests/test_arbeitszeit_628.py::test_fail_open_und_rueckfall`: der Test startet `python3 -m pytest` als Unterprozess, dort fehlt pytest, weil es nur in ~/.local liegt). Gegenprobe in einem Scratch-venv mit pytest+pyyaml (CLAUDE.md: „Tests lokal nur im venv“): `tests/test_arbeitszeit_628.py` 14 passed. Umgebungsfehler, berührt keine geänderte Datei. Ausgabe: docs/artifacts/fix-774-handoff-doppelstart/adversary-full-suite-output.txt.
- `sync_skills.py --check`: „Skills synchron (15 geprüft)“; `py_compile` der drei Hooks ok.

### Runde 2
**Adversary (eigene Probeläufe, Harness aus tests/test_fix_774_handoff_doppelstart.py, Pane w3Z übergeben):**
- Geblockt (Exit 2, Halt-Text mit ⏳): `chain … | head -3`, verkettet `cd /tmp && … status && … phase …`, Pfad mit Leerzeichen `"/home/x y/.claude/hooks/workflow.py" phase …`, `"${_H}/workflow.py" chain …`, `VAR=x python3 … chain`, `handoff --start` (ohne --same), `phase` ohne Argument.
- Frei (Exit 0): `status`, `resume`, `complete`, `handoff --same` ohne `--start`, `grep -n 'workflow.py phase' …` (ein Token), kaputte Quotes (`chain 'x`, nicht zerlegbar → fail-open, kein Traceback).
- NICHT erkannt: `workflow.py batch status -- phase phase6_implement`, `workflow.py batch chain 50-implement`, `bash -c '… chain …'`, `workflow.py phase-skip …` → F001.
- Fehlalarm: `echo python3 workflow.py phase x` wird geblockt → F002 (nur in übergebener Pane, harmlos).
- Skills (Pane w3Z): 00-intake, /01-feature, 70-deploy, /70-deploy, agent-os-openspec:10-context → Exit 2; 80-workflow, 99-reset, 82-test, 83-user-story, leerer Name → Exit 0.
- Nachfolgerin w41: Skill 50-implement, `chain | head`, verkettetes `phase`, `batch -- phase` → Exit 0 (AC-4, Punkt d).
- Ohne `HERDR_ENV` → Exit 0 (AC-7). State-Formen: `handed_over_panes` None, `[["w3Z"]]`, `"xw3Zx"` → frei ohne Traceback; `[1, None, "w3Z"]` → Halt (gemischte Liste mit gültigem Eintrag, vertretbar). Kaputtes JSON deckt `test_broken_state_fails_open` ab.
- `to`-Regel (Punkt c): mit `to` startet nur `pane == to`; Absenderin, dritte Pane, keine Pane, `to` kein String → `already`; ohne `to` alter Zweig (#706-2) unverändert. Belegt durch `test_third_pane_gets_already_successor_may_restart` und `test_note_records_target_pane_and_legacy_note_unchanged`. `info["pane"]` setzt `herdr_bridge._ss_verified` für Arbeitsbereich, Tab und Split, `to` also auf allen lokalen Startwegen.
- Abweichungen des Developers (Punkt e): Befehlstexte „erste Zeile von `workflow.py chain`: `CHAIN=…`“ sind sinngleich zur Spec; 20-analyse verlor das Klammerdetail „(`AUTONOMY=auto`)“ (Größenbudget der Befehlstexte), Bedeutung von `call` steht weiter im chain-Docstring – keine Abschwächung. Lockerung in tests/test_handoff_self_766.py auf `>= 4.44.0` folgt der etablierten Konvention (test_feat_696, test_fix_700, test_session_model_759 prüfen ebenfalls `>=`); die CLAUDE.md-Prüfung ist jetzt strenger (gleich plugin.json), der CHANGELOG-Eintrag 4.44.0 wird weiter verlangt – vertretbar.

**Implementierer:** F001/F002 sind LOW; nach Leitlinie #734 (keine Härtung gegen Umgehung) und Spec („ein Segment ruft `workflow.py` mit `chain` … oder `phase` auf“) sind `batch`/`bash -c`/`phase-skip` nicht gefordert; der Hauptweg (Phasen-Skill, `chain`, `phase`, `handoff --start`) ist zu.

## Findings

Finding:
  ID: F001
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/bash_gate.py:2244
  Description: `_drives_workflow` prüft nur das Token direkt nach `workflow.py` (`chain`/`phase`, bzw. `handoff … --start` via `_starts_session`). `workflow.py batch status -- phase phase6_implement`, `workflow.py batch chain 50-implement`, `bash -c '… chain …'` und `phase-skip` werden aus der übergebenen Pane nicht angehalten.
  Spec requirement: Expected Behavior Output / AC-3 — übergebene Sitzung wird bei Kette und Phasenwechsel angehalten
  Conflict: Phasenwechsel über `batch` bleibt möglich; AC-3 nennt nur die Direktform, die gesperrt ist.
  Remediation: optional `batch`-Gruppen (nach `--`) mitprüfen und `phase-skip` aufnehmen; kein Blocker (Leitlinie #734).

Finding:
  ID: F002
  Severity: LOW
  Category: edge_case
  Code reference: core/hooks/bash_gate.py:2232
  Description: `_starts_session`/`_drives_workflow` suchen das Token `…workflow.py` an beliebiger Stelle eines Segments; Erwähnungen wie `echo python3 workflow.py phase x` werden in der übergebenen Pane geblockt.
  Spec requirement: AC-3 — lesende Befehle gehen durch
  Conflict: Fehlalarm nur für reine Text-Erwähnung, ausschließlich in einer Pane, die ohnehin enden soll; folgenlos.
  Remediation: keine nötig.

## Confirmations

Confirmation:
  AC: AC-1
  Code reference: core/hooks/workflow.py:6554
  Evidence: `[f"CHAIN={chain}"] + lines + prompt`; test_chain_decision_is_first_line und test_chain_740 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-2
  Code reference: core/hooks/skill_gate.py:126
  Evidence: `name in PHASE_SKILLS` vor der Deploy-Prüfung, `handed_over()` fail-open; Probe: Phasen-Skills Exit 2, 80-workflow/99-reset Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-3
  Code reference: core/hooks/bash_gate.py:2303
  Evidence: Halt früh in main() neben #756; Probe: chain/handoff --start/phase geblockt (auch mit `| head`, `&&`, Leerzeichenpfad), status/endstate/waiting/context/resume frei.
  Status: CONFIRMED

Confirmation:
  AC: AC-4
  Code reference: core/hooks/workflow.py:7243
  Evidence: `own_pane_handed_over` prüft nur die eigene Pane; nur die Pane der Aufruferin wird in `handed_over_panes` angehängt; Probe Exit 0 für Skill, chain, phase der Nachfolgerin.
  Status: CONFIRMED

Confirmation:
  AC: AC-5
  Code reference: core/hooks/workflow.py:7193
  Evidence: mit `to` startet nur `pane == to`; dritte Pane `already` ohne tab create; Test grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-6
  Code reference: core/hooks/workflow.py:7214
  Evidence: `mark["to"] = info["pane"]` nach erfolgreichem `start_session(info=info)`; Altvermerk-Zweig unverändert, Tests #696/#700/#668 grün.
  Status: CONFIRMED

Confirmation:
  AC: AC-7
  Code reference: core/hooks/workflow.py:7243
  Evidence: ohne Pane (`herdr_bridge._pane` verlangt HERDR_ENV=1) → False; Probe ohne HERDR_ENV Exit 0.
  Status: CONFIRMED

Confirmation:
  AC: AC-8
  Code reference: core/hooks/bash_gate.py:2255
  Evidence: `except BaseException` in `_handed_over_halt`, ebenso in skill_gate.handed_over und own_pane_handed_over; Nicht-Listen werden ignoriert; test_broken_state_fails_open und eigene Formproben ohne Traceback.
  Status: CONFIRMED

Confirmation:
  AC: AC-9
  Code reference: core/hooks/skill_gate.py:95
  Evidence: Befehlstexte 10–50 nennen die erste Zeile; sync_skills --check synchron; plugin.json/CLAUDE.md 4.44.1; CHANGELOG [4.44.1] mit #774; test_docs_skills_and_version_consistent grün.
  Status: CONFIRMED

## Herkunft der Vorbedingungen

kein Sprachprofil konfiguriert (`precondition_origins.default_lang`)

## Verdict

═══════════════════════════════════════
VERDICT: VERIFIED
═══════════════════════════════════════
The implementation withstood adversary testing.
Tests: 4694 passed, 1 failed (Umgebung: pytest fehlt im Unterprozess; im venv 14/14 grün), 1 übersprungen; Zieltests 56 passed
Edge cases: geprüft; zwei LOW-Befunde (F001 batch/bash -c/phase-skip, F002 echo-Fehlalarm), kein Blocker
Regressions: keine gefunden
Checklist: 12/12 points proven

## Geprüfte Dateien

- sha256:79fb146cddb68d8e9e2dd29e4a248b143d806d9d9183ea8c9f0329cd097c8443  core/hooks/bash_gate.py
- sha256:57ead0bbef7ef24d16c3deb52c4c50df14579ee99197b87d424b267de2be05f4  core/hooks/skill_gate.py
- sha256:a9761fba7dcc3e4a188eb29861f5b617e088be634ab98278f84909c3c5d286ad  core/hooks/workflow.py

## Prüfbasis

- base: fce5a799c86080c7b991c8c6c9b319aebd13a9af
- blob:118cf64167eef71e9e991368d81524c4b38e293a  core/hooks/bash_gate.py
- blob:95a5110909c8fe80191d06bc96f75146ed4a0b87  core/hooks/skill_gate.py
- blob:3c69e5121662a28f4577969498dddbe1dea82141  core/hooks/workflow.py
- fp:b13d71bec68676c82a9a0b938741a59b9afa50b7d1397c7c60c0e6d0ac446af6  core/hooks/bash_gate.py
- fp:2b632c057dfa217abd0ccf03902d3909ab14038a065b9e58f74bebc3eb47b450  core/hooks/skill_gate.py
- fp:fceca4979683ce752cf9a201915dd606bb6f92b4696d8ddc3492249dbffff74a  core/hooks/workflow.py

## Geprüfte Dateien

- sha256:79fb146cddb68d8e9e2dd29e4a248b143d806d9d9183ea8c9f0329cd097c8443  core/hooks/bash_gate.py
- sha256:57ead0bbef7ef24d16c3deb52c4c50df14579ee99197b87d424b267de2be05f4  core/hooks/skill_gate.py
- sha256:a9761fba7dcc3e4a188eb29861f5b617e088be634ab98278f84909c3c5d286ad  core/hooks/workflow.py

## Prüfbasis

- base: fce5a799c86080c7b991c8c6c9b319aebd13a9af
- blob:118cf64167eef71e9e991368d81524c4b38e293a  core/hooks/bash_gate.py
- blob:95a5110909c8fe80191d06bc96f75146ed4a0b87  core/hooks/skill_gate.py
- blob:3c69e5121662a28f4577969498dddbe1dea82141  core/hooks/workflow.py
- fp:b13d71bec68676c82a9a0b938741a59b9afa50b7d1397c7c60c0e6d0ac446af6  core/hooks/bash_gate.py
- fp:2b632c057dfa217abd0ccf03902d3909ab14038a065b9e58f74bebc3eb47b450  core/hooks/skill_gate.py
- fp:fceca4979683ce752cf9a201915dd606bb6f92b4696d8ddc3492249dbffff74a  core/hooks/workflow.py
