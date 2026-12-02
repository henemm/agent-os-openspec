---
entity_id: feat-578-adversary-limit
type: module
created: 2026-12-02
updated: 2026-12-02
status: draft
version: "1.0"
tags: [adversary, limit, hook, agent-spawn, retro, "#578", "#250", "#563"]
---

# Adversary-Limit mechanisch durchsetzen (#578)

## Approval

- [ ] Approved

## Purpose

Die Regel „Adversary-Limit“ aus `CLAUDE.md` (nach VERIFIED ist Schluss; nach BROKEN genau eine weitere
Gegenprüfung; zweites BROKEN eskaliert an den PO) steht heute nur im Text und wird nicht durchgesetzt. In #563
liefen 4 Gegenprüfungs-Runden und 11 Teilagenten, zusammen 7,8 Mio. gewichtete Token (23 % des gemessenen
Zwei-Tage-Verbrauchs). Diese Änderung zählt die Ergebnisse der Gegenprüfung im Workflow-Zustand, verweigert
einen weiteren Start des Prüf-Agenten mechanisch, sobald das Limit erreicht ist, und macht den Verbrauch an
Agenten im Retro sichtbar.

Hinweis für den PO: Die Sperre ist **hart** (der Start wird abgelehnt, nicht nur nachgefragt) und weicht damit
bewusst von der Aufwandsbremse #250 ab, die nur eine Rückfrage stellt. #563 hat gezeigt, dass die Rückfrage im
Auto-Modus überlesen wird. Eine Zusatzrunde gibt nur der PO frei, über sein „override“; Claude selbst hat dafür
keinen Befehl.

## Source

- **File:** `core/hooks/agent_spawn_gate.py` (neu), `core/hooks/workflow.py`, `core/hooks/qa_gate.py`, `hooks/hooks.json`
- **Identifier:** `agent_spawn_gate.main`, `workflow.cmd_set_verdict`, `workflow.cmd_record_spawn`,
  `qa_gate._set_verdict`, Zustandsfelder `adversary_results`, `agent_spawns`, `adversary_spawns`

## Dependencies

| Entity | Type | Purpose |
|--------|------|---------|
| `workflow.resolve_active_workflow` | Funktion | einziger Weg zum aktiven Workflow; ohne Workflow sperrt der Hook nie |
| `workflow._SET_FIELD_PROTECTED` | Konstante | nimmt die neuen Felder auf, damit sie nur über die eigenen Befehle änderbar sind |
| `workflow.cmd_phase` (Fix-Loop-Zähler) | Funktion | unverändert; `fix_loop_iterations` und `effort_budget` (#250) bleiben eigenständig |
| `qa_gate._set_verdict` | Funktion | setzt das Verdict nach dem Dialog-Artefakt; nutzt künftig `set-verdict --source qa_gate` |
| `override_token.has_valid_token` | Funktion | einziger Notausgang: gültiges PO-„override“ (1 h) erlaubt die Zusatzrunde |
| `adversary_dialog.MAX_ITERATIONS` | Konstante | nur Anzeige im Protokoll; Text wird dem neuen Limit angeglichen |
| `hooks/hooks.json` | Konfiguration | Registrierung des PreToolUse-Hooks (matcher `Agent|Task`) |
| `scripts/sync_skills.py` | Skript | erzeugt `skills/*/SKILL.md` aus `core/commands/*.md` |
| `core/commands/50-implement.md`, `60-validate.md`, `90-retro.md` | Anweisungstext | Quelle der Regeln für Orchestrator und Retro |
| #250 (Aufwandsbremse), #259 (Validate-Fix zählt wie BROKEN), #342 (Dialog-Runden), #325 (gestempelter Nachweis) | Specs/Issues | abgegrenzt bzw. wiederverwendet |

## Scope

- **Affected Files:**
  - `core/hooks/agent_spawn_gate.py` (CREATE)
  - `hooks/hooks.json` (MODIFY; Cloud-Spiegel nur, falls `tests/test_cloud_hooks_520.py` ihn verlangt)
  - `core/hooks/workflow.py` (MODIFY)
  - `core/hooks/qa_gate.py` (MODIFY)
  - `core/hooks/adversary_dialog.py` (MODIFY, nur Anzeige von `MAX_ITERATIONS`)
  - `core/commands/50-implement.md`, `core/commands/60-validate.md`, `core/commands/90-retro.md` (MODIFY)
  - `skills/50-implement/SKILL.md`, `skills/60-validate/SKILL.md`, `skills/90-retro/SKILL.md` (generiert)
  - `docs/architektur.md` (MODIFY, Zeile 202)
  - `tests/test_agent_spawn_gate_578.py` (CREATE)
  - `CHANGELOG.md`, `.claude-plugin/plugin.json` (Version 4.32.0), `CLAUDE.md` (Versionszeile)
- **Estimated Changes:** ca. +230 LoC Produktion, ca. +200 LoC Tests, ca. 30 Zeilen Text. 4 Logik-Dateien.
- **Nicht enthalten:** Änderung der Budget-Rückfrage (#250), Dialog-Runden je Risiko (#342), Fix-Loop-Zähler,
  Verdict-Regeln, Erkennung von Fortsetzen per `SendMessage` (bekannte Grenze, siehe unten).

## Implementation Details

1. **Zustand (`workflow.py`):** neue Felder in `_new_state`: `adversary_results` (Liste von
   `{at, verdict, source}`), `agent_spawns` (Zahl), `adversary_spawns` (Zahl). Alle drei stehen in
   `_SET_FIELD_PROTECTED`. Fehlt ein Feld (Bestandsworkflow), gilt eine leere Liste bzw. 0.
2. **Befehl `workflow.py set-verdict <VERDICT> [--source qa_gate|validate]`:** setzt `adversary_verdict` und
   hängt in **einem** Aufruf einen Eintrag an `adversary_results` an. `qa_gate._set_verdict` ruft ihn mit
   `--source qa_gate` statt `set-field adversary_verdict`. Ein hängender oder abgebrochener Lauf ohne
   Verdict erzeugt keinen Eintrag und zählt damit nicht.
3. **Befehl `workflow.py record-spawn [--adversary]`:** erhöht `agent_spawns`, mit `--adversary` zusätzlich
   `adversary_spawns`. Best-effort, nur Kennzahl.
4. **Hook `core/hooks/agent_spawn_gate.py`** (PreToolUse, matcher `Agent|Task`, in `hooks/hooks.json`
   registriert):
   - **Fail-open:** jeder Fehler (ungültiges JSON, fehlender Zustand, Ausnahme) endet mit Exit 0.
   - Ohne aktiven Workflow (`resolve_active_workflow`) wird nie gesperrt und nichts gezählt.
   - **Erkennung des Adversary-Starts:** `tool_input.subagent_type` endet auf `implementation-validator`
     (auch mit Plugin-Präfix), ODER die ersten 400 Zeichen von `tool_input.prompt` passen auf
     `Lies zuerst\s+\S*implementation-validator\.md`.
   - **Sperrregel (nur bei Adversary-Start):** Exit 2, wenn der **letzte** Eintrag von `adversary_results`
     mit `VERIFIED` beginnt (Präfix-Vergleich, weil `qa_gate` auch `BROKEN:<Meldung>` schreibt) oder die Zahl
     der Einträge mit Präfix `BROKEN` mindestens 2 beträgt. `AMBIGUOUS` sperrt nie (eigener Pfad
     `override-ambiguous`).
   - **Validate-Fix (#259):** `/60-validate` trägt bei erzwungenem Code-Fix per
     `set-verdict BROKEN --source validate` einen BROKEN-Eintrag ein; nach VERIFIED plus Validate-Fix ist damit
     genau eine neue Runde erlaubt, aus demselben Kontingent.
   - **Eskalation:** Die Sperrmeldung (stderr) nennt die Lage und verlangt eine PO-Entscheidung (weiter,
     kleiner schneiden, abbrechen). Mit gültigem PO-„override“-Token (`override_token.has_valid_token`) wird
     der Start durchgelassen. Es gibt keinen von Claude aufrufbaren Freigabebefehl, denn der wäre
     selbst-zertifizierbar und höbe die Sperre aus.
   - **Zählen:** Bei jedem nicht gesperrten Start im aktiven Workflow ruft der Hook best-effort
     `record-spawn` (mit `--adversary` bei Adversary-Start) auf; ein Fehler dabei ändert die Entscheidung nie.
5. **Anweisungstexte:** `50-implement.md` ersetzt „nach 3 Loops Eskalation“ durch „höchstens eine weitere
   Runde nach BROKEN“, verlangt, die Fix-Befunde einer Runde in **einem** `developer-agent` zu bündeln, und
   Rückfragen per `SendMessage` an denselben Agenten statt Neustart (spart etwa 105 k Kaltstart-Token je
   Agent). `60-validate.md` nennt `set-verdict BROKEN --source validate`. `docs/architektur.md:202` und die
   `MAX_ITERATIONS`-Anzeige in `adversary_dialog.py` nennen dasselbe Limit. `skills/` entstehen per
   `python3 scripts/sync_skills.py`.
6. **Kennzahlen:** `workflow.py retro` und `write-log` zeigen `agent_spawns`, `adversary_spawns` und
   `adversary_results`; `90-retro.md` führt sie als Kennzahl „Agenten je Workflow, Adversary-Läufe“.
7. **Version:** 4.32.0 (Minor, neues Verhalten) mit CHANGELOG-Eintrag im selben PR.

## Expected Behavior

- **Input:** Claude startet über das Agent-Werkzeug einen Teilagenten in einem Workflow.
- **Output:** Jeder andere Agent-Start läuft unverändert. Ein weiterer Start des Prüf-Agenten wird abgelehnt,
  wenn das letzte Ergebnis VERIFIED war oder bereits zwei BROKEN vorliegen; die Meldung nennt den
  Eskalationsweg an den PO.
- **Side effects:** Zähler `agent_spawns` und `adversary_spawns` im Workflow-Zustand; Kennzahlen im Retro.
  Außerhalb eines aktiven Workflows und bei jedem Hook-Fehler keinerlei Wirkung.

## Known Limitations

- Die Erkennung des Adversary-Starts ist eine Heuristik (Agent-Typ und Prompt-Anfang). Sie ist als
  Kostenbremse gedacht, nicht als Sicherheitsgrenze.
- Das Fortsetzen eines Agenten per `SendMessage` ist kein Neustart und wird nicht gezählt oder gesperrt.
- Die Zusatzrunde gibt nur das menschliche „override“ des PO frei (Token gilt 1 h und öffnet auch andere
  Phasen-/TDD-Gates); eine engere, eigene Freigabe gibt es bewusst nicht.
- Bestandsworkflows ohne die neuen Felder werden nie gesperrt.
- Ein abgebrochener Lauf ohne Verdict zählt nicht; wer Läufe wiederholt abbricht, umgeht das Limit. Das
  zeigt sich in `adversary_spawns` gegenüber `adversary_results` im Retro.

## Alternativen (und was sie kippen würden)

1. **Spawns zählen statt Ergebnisse:** verworfen. Ein hängender oder abgebrochener Lauf würde als Runde zählen
   und den legitimen Neustart sperren (Fehlsperre).
2. **Weiche Rückfrage wie #250:** verworfen. In #563 hat sie nicht gebremst, und `CLAUDE.md` formuliert die
   Regel hart.
3. **Von Claude aufrufbarer Freigabebefehl für die Zusatzrunde:** verworfen. Er wäre selbst-zertifizierbar
   (wie `override-ambiguous`) und höbe die Sperre aus; die Freigabe gehört dem PO.
4. **Limit am Phasenwechsel statt am Agent-Start:** verworfen. Adversary-Neustarts in `phase6b_adversary`
   geschehen ohne Phasenwechsel.

## Definition of Done

Fertig ist diese Änderung, wenn:

- [ ] Jede Acceptance Criterion unten ist durch einen automatischen Test belegt
- [ ] Ein dritter Start des Prüf-Agenten nach VERIFIED oder nach zwei BROKEN wird abgelehnt und nennt den
      Weg zum PO; alle anderen Agent-Starts laufen unverändert
- [ ] Das Retro nennt je Workflow Agenten, Adversary-Läufe und deren Ergebnisse
- [ ] Keine bestehende Funktion ist dabei kaputtgegangen (Regressionslauf grün)

## Acceptance Criteria

- **AC-1:** Given ein aktiver Workflow, dessen letzter `adversary_results`-Eintrag mit `VERIFIED` beginnt /
  When ein Agent mit `subagent_type` `implementation-validator` (auch mit Plugin-Präfix) gestartet wird /
  Then beendet der Hook mit Exit 2 und die Meldung nennt die PO-Entscheidung (weiter, kleiner schneiden,
  abbrechen)
  - Test: `tests/test_agent_spawn_gate_578.py::test_blocks_adversary_after_verified`
- **AC-2:** Given zwei Einträge mit Präfix `BROKEN` (auch `BROKEN:<Meldung>`) / When ein weiterer
  Adversary-Start erfolgt / Then Exit 2; bei genau einem BROKEN als letztem Eintrag Exit 0
  - Test: `tests/test_agent_spawn_gate_578.py::test_blocks_after_second_broken_allows_after_first`
- **AC-3:** Given der letzte Eintrag ist `AMBIGUOUS`, die Liste ist leer oder ein früherer Lauf hat keinen
  Eintrag erzeugt (hängend) / When ein Adversary-Start erfolgt / Then Exit 0
  - Test: `tests/test_agent_spawn_gate_578.py::test_ambiguous_empty_and_hanging_never_block`
- **AC-4:** Given ein Start über `general-purpose` mit Prompt-Anfang `Lies zuerst .claude/agents/implementation-validator.md`
  im Sperrzustand / When der Hook läuft / Then Exit 2; steht derselbe Satz erst hinter den ersten 400
  Zeichen oder fehlt er, Exit 0
  - Test: `tests/test_agent_spawn_gate_578.py::test_prompt_detection_within_first_400_chars`
- **AC-5:** Given der Sperrzustand und ein beliebiger anderer Agent (z. B. `developer-agent`) / When er
  startet / Then Exit 0
  - Test: `tests/test_agent_spawn_gate_578.py::test_other_agents_never_blocked`
- **AC-6:** Given kein aktiver Workflow, fehlendes Zustandsfeld (Bestandsworkflow), ungültiges Hook-JSON oder
  eine Ausnahme im Hook / When der Hook läuft / Then Exit 0 (fail-open) und es wird nichts gesperrt
  - Test: `tests/test_agent_spawn_gate_578.py::test_fail_open_in_every_doubt`
- **AC-7:** Given der Sperrzustand und ein gültiger PO-„override“-Token / When ein Adversary-Start erfolgt /
  Then Exit 0; ohne Token Exit 2
  - Test: `tests/test_agent_spawn_gate_578.py::test_valid_override_token_allows_extra_round`
- **AC-8:** Given `workflow.py set-verdict BROKEN --source validate` bzw. `qa_gate._set_verdict` / When sie
  laufen / Then stehen `adversary_verdict` und ein neuer Eintrag `{at, verdict, source}` in
  `adversary_results` nach einem Aufruf; nach VERIFIED plus Validate-Fix ist genau ein weiterer Start erlaubt
  - Test: `tests/test_agent_spawn_gate_578.py::test_set_verdict_appends_result_and_validate_fix_reopens`
- **AC-9:** Given `adversary_results`, `agent_spawns`, `adversary_spawns` / When `workflow.py set-field`
  versucht, sie zu ändern / Then lehnt der Befehl ab (geschützte Felder)
  - Test: `tests/test_agent_spawn_gate_578.py::test_new_fields_are_protected`
- **AC-10:** Given ein nicht gesperrter Agent-Start im aktiven Workflow / When der Hook läuft / Then erhöht
  `record-spawn` `agent_spawns` um 1 und bei Adversary-Start zusätzlich `adversary_spawns`; schlägt das Zählen
  fehl, bleibt die Entscheidung Exit 0
  - Test: `tests/test_agent_spawn_gate_578.py::test_spawns_are_counted_best_effort`
- **AC-11:** Given `hooks/hooks.json` / When geladen / Then enthält sie einen PreToolUse-Eintrag mit matcher
  `Agent|Task`, Pfad über `${CLAUDE_PLUGIN_ROOT}`, der `agent_spawn_gate.py` aufruft
  - Test: `tests/test_agent_spawn_gate_578.py::test_hook_registered_in_hooks_json`
- **AC-12:** Given `50-implement.md`, `60-validate.md`, `90-retro.md` und `docs/architektur.md` / When der Text
  gelesen wird / Then steht dort kein „nach 3 Loops“ mehr, sondern höchstens eine weitere Runde, das Bündeln
  der Befunde in einen Entwickler-Agenten mit `SendMessage`-Rückfragen, `set-verdict BROKEN --source validate`
  und die Kennzahlen; `sync_skills.py --check` meldet keinen Drift
  - Test: `tests/test_agent_spawn_gate_578.py::test_texts_describe_limit_and_skills_in_sync`
- **AC-13:** Given ein Workflow mit gesetzten Zählern und Ergebnissen / When `workflow.py retro` und
  `write-log` laufen / Then nennen beide `agent_spawns`, `adversary_spawns` und `adversary_results`
  - Test: `tests/test_agent_spawn_gate_578.py::test_retro_and_write_log_report_metrics`

> Die Test-Zuordnung wird **bei der Spec-Erstellung** eingetragen, nicht nachträglich: Nach der
> Freigabe ist diese Datei eingefroren (#230). Stimmt ein Testname später nicht mehr, gehört die
> Korrektur in die TDD-RED-Artefakte (`workflow.py add-artifact`), nicht in diese Datei.

## Test Plan

Automatische Tests (jeweils an eine AC oben gebunden):
- `pytest tests/test_agent_spawn_gate_578.py` (AC-1 bis AC-13), Hook jeweils als Subprozess mit
  Hook-JSON auf stdin und einem Workflow-Zustand in `tmp_path` (cwd dort, nie `.claude/active_workflow`
  des echten Checkouts anfassen)
- Regression: `pytest tests/test_cloud_hooks_520.py tests/test_adversary_dialog_*.py
  tests/test_adversary_evidence_gate_253.py tests/test_adversary_coverage_gate_259.py` und die gesamte Suite

Nicht automatisch prüfbar: ob Claude Code den PreToolUse-Hook für das Agent-Werkzeug im Live-Betrieb
unter dem Namen `Agent` oder `Task` auslöst; abgedeckt durch den matcher `Agent|Task`. Das echte Verhalten
zeigt die Kennzahl `agent_spawns` im Retro der folgenden Workflows.

## Architektur-Entscheidung (ADR)

- **ADR-Nr.:** keine eigene Nummer — die Entscheidung steht in diesem Dokument
- **Rationale:** Wahrheitsquelle ist die Liste der Ergebnisse, nicht die Zahl der Starts; so löst ein
  hängender Lauf keine Fehlsperre aus. Die Sperre ist hart und fail-open (nur bei eindeutigem Treffer und
  eindeutigem Sperrzustand), die Zusatzrunde gibt nur der PO über sein „override“ frei, weil ein von Claude
  aufrufbarer Freigabebefehl selbst-zertifizierbar wäre. Das weicht bewusst von der Rückfrage-Bremse #250 ab.

## Changelog

- 2026-12-02: Initial spec created
