# Kontext: feat-578-adversary-limit (Issue #578)

## Request Summary

Die Regel „Adversary-Limit“ aus `CLAUDE.md` (nach VERIFIED Schluss; nach BROKEN genau eine
weitere Adversary-Runde; zweites BROKEN → Eskalation an den PO) steht nur im Text. In #563 liefen
4 Adversary-Runden und 11 Teilagenten (7,8 M gewichtete Token, 23 % des gemessenen Zwei-Tage-
Verbrauchs). Ziel laut Issue:

1. Adversary-Runden im Workflow-State zählen; nach VERIFIED oder nach dem zweiten BROKEN eine
   weitere Runde mechanisch verweigern und den Eskalationsweg nennen (PO-Entscheidung, kein neuer Agent).
2. Fix-Befunde einer Runde in **einen** Entwickler-Agenten bündeln; Rückfragen per `SendMessage`
   an denselben Agenten statt Neustart (spart ≈ 105 k Kaltstart je Agent).
3. Kennzahl in `/90-retro`: Agenten je Workflow, Adversary-Runden.

## Begriffe (Verwechslungsgefahr)

- **Adversary-Lauf / -Runde (Issue-Sinn):** ein Start des `implementation-validator`-Agenten.
- **Dialog-Runde (`### Runde N` im Protokoll):** Abschnitte INNERHALB eines Laufs; `MIN_ROUNDS`/
  `required_rounds()` in `core/hooks/adversary_dialog.py` (#342). Davon unberührt.
- **Fix-Loop:** `fix_loop_iterations`, gezählt beim Übergang `phase6b_adversary → phase6_implement`
  (`core/hooks/workflow.py:4058-4061`).
- **Circuit Breaker `MAX_ITERATIONS = 3`** (`adversary_dialog.py:40`): nur Anzeige im Protokoll-Rendering.

## Related Files

| Datei | Relevanz |
|-------|----------|
| `core/hooks/workflow.py` | State-Schema (`_new_state` ~2320: `adversary_verdict`, `fix_loop_iterations`), `cmd_phase` (4045ff, Fix-Loop-Zähler + Budget), `effort_budget_exceeded` (2450), `_retro_hints` (5575), `cmd_retro` (5604), `write-log` (4720: `adversary_fix_loop_iterations`), `_SET_FIELD_PROTECTED` (geschützte Felder) |
| `core/hooks/qa_gate.py` | setzt `adversary_verdict` aus dem Dialog-Artefakt (`set-field adversary_verdict`, :109) |
| `core/hooks/adversary_dialog.py` | Protokoll, Verdict-Parsing (`_last_verdict`), Stempel, Kennzahlen `_persist_adversary_metrics` |
| `core/hooks/override_token.py` | Einmal-Bypass „override“ (1 h) — möglicher Eskalationsweg nach PO-Entscheidung |
| `hooks/hooks.json` | Es gibt **keinen** PreToolUse-Hook auf das `Agent`/`Task`-Werkzeug — Agent-Starts sind heute ungezählt |
| `core/commands/50-implement.md` | Step 8 Adversary-Start (:201ff); Zeile :259 sagt „BROKEN → zurück zu Step 3 … nach **3 Loops** Eskalation“ — **widerspricht** `CLAUDE.md` (max. 1 weitere Runde) |
| `core/commands/90-retro.md`, `workflow.py retro` | Retro-Ausgabe, hier kommen die Kennzahlen hin |
| `config.yaml:489-490` | `effort_budget`: `max_fix_loops` 1 (fast) / 2 (feature) — löst nur eine Rückfrage aus, nie eine Sperre (#250) |
| `CLAUDE.md` „Adversary-Limit“ | normative Regel |

## Existing Patterns

- **Weiche Bremse (#250):** Budget-Überschreitung druckt „RÜCKFRAGE AN DEN PO“, blockiert nie. Hat
  #563 nicht gebremst, weil (a) Adversary-Neustarts in `phase6b_adversary` ohne Phasenwechsel möglich
  sind und (b) die Rückfrage im Auto-Modus überlesen werden kann.
- **Harte Gates** in Hooks: Exit 2 = blockiert, Meldung auf stderr; Override-Token als Notausgang
  (`_has_override_token`).
- **Geschützte State-Felder:** Gate-steuernde Felder in `_SET_FIELD_PROTECTED`, nur über eigene Befehle.
- **Agent-Start-Konvention:** `subagent_type="implementation-validator"` bzw.
  `agent-os-openspec:implementation-validator`; Ersatzweg `general-purpose` mit Prompt „Lies zuerst
  .claude/agents/implementation-validator.md …“ (50-implement.md:59).

## Dependencies / Dependents

- Claude Code liefert PreToolUse-Hooks auch für das Agent-Werkzeug (Tool-Name `Agent`, älter `Task`;
  `tool_input.subagent_type`, `tool_input.prompt`). Fortsetzen per `SendMessage` ist kein Neustart.
- Konsumenten-Projekte erhalten Hooks nur übers Plugin-Update (`hooks/hooks.json`).
- Aktiver Workflow nur über `resolve_active_workflow()`; ohne Workflow darf nichts gesperrt werden.

## Existing Specs

- `docs/specs/feat-250-teil-b-aufwandsbremse.md` (Budget, weich)
- #342 (Dialog-Runden je Risiko), #259 (Validate-Fix zählt wie BROKEN), #325 (gestempelter Nachweis)

## Risks

- **Fehlsperre**: Ein abgebrochener/hängender Adversary-Lauf ohne Verdict darf nicht als Runde
  zählen, sonst sperrt das Gate den legitimen Neustart.
- **Umgehung**: Adversary über `general-purpose` + Prompt-Verweis starten; Erkennung über Prompt-Text nötig.
- **Fremde Workflows**: Zähler nur für den eigenen aktiven Workflow (Workflow-Isolation).
- **#259**: Ein durch `/60-validate` erzwungener Fix zählt wie BROKEN — muss ins gleiche Kontingent.
- **Doku-Widerspruch** 50-implement „3 Loops“ vs. CLAUDE.md „1 weitere Runde“ muss aufgelöst werden.
- Hook-Fehler dürfen Agent-Starts außerhalb des Adversary-Falls nie blockieren.

## Analysis

**Type:** Feature (Gate-Verschärfung, hohes Risiko: neuer Hook auf kritischem Pfad)

### Affected Files

| Datei | Change | Zweck |
|-------|--------|-------|
| `core/hooks/agent_spawn_gate.py` | CREATE | PreToolUse auf `Agent\|Task`: zählt Agent-Starts, erkennt Adversary-Start, sperrt nach Limit (exit 2) |
| `hooks/hooks.json` (+ Cloud-Spiegel, falls `test_cloud_hooks_520` es verlangt) | MODIFY | Registrierung, matcher `Agent\|Task` |
| `core/hooks/workflow.py` | MODIFY | Felder `adversary_results` (Liste `{at, verdict, source}`) und `agent_spawns` (Zähler + Adversary-Starts); Befehle `set-verdict <v> [--source]` (setzt `adversary_verdict` und hängt Ergebnis an, ein Aufruf) und `record-spawn [--adversary]`; beide Felder in `_SET_FIELD_PROTECTED`; `write-log` + `retro` Kennzahlen |
| `core/hooks/qa_gate.py` | MODIFY | `_set_verdict` nutzt `set-verdict --source qa_gate` statt `set-field` |
| `core/commands/50-implement.md`, `60-validate.md` (+ `skills/` per `sync_skills.py`) | MODIFY | „3 Loops“ → max. 1 weitere Runde; Fix-Befunde in EINEN developer-agent bündeln, Rückfragen per `SendMessage`; Validate-Fix trägt BROKEN-Eintrag `--source validate` ein |
| `docs/architektur.md:202`, `adversary_dialog.py` `MAX_ITERATIONS`-Anzeige | MODIFY | Widerspruch „max 3“ angleichen |
| `core/commands/90-retro.md` | MODIFY | Kennzahlen Agenten je Workflow, Adversary-Läufe |
| Tests `tests/test_agent_spawn_gate_578.py` | CREATE | |

### Scope / Risk

~230 LoC Produktion, ~200 LoC Tests, 6–8 Dateien. Risiko hoch (Hook auf jedem Agent-Start). Mitigation: fail-open bei jedem Fehler; Sperre nur bei eindeutigem Adversary-Treffer UND eindeutigem Sperrzustand; ohne aktiven Workflow nie.

### Technical Approach (Variante V2, Empfehlung Plan-Agent übernommen)

- **Wahrheitsquelle = Ergebnisliste, nicht Spawn-Zählung.** `adversary_results` wird beim Setzen des Verdicts angehängt (qa_gate). Ein hängender/abgebrochener Lauf erzeugt keinen Eintrag → Neustart bleibt erlaubt (keine Fehlsperre).
- **Sperrregel:** weiterer Adversary-Start gesperrt, wenn letzter Eintrag `VERIFIED` ODER Anzahl `BROKEN`-Einträge ≥ 2. `AMBIGUOUS` sperrt nie (eigener Pfad `override-ambiguous`). Validate-Fix (#259/#561) hängt einen `BROKEN`-Eintrag (`source=validate`) an → nach VERIFIED + Validate-Fix ist genau eine neue Runde erlaubt, aus demselben Kontingent.
- **Erkennung Adversary-Start:** `subagent_type` endet auf `implementation-validator`, ODER Prompt-Anfang (erste ~400 Zeichen) passt auf `Lies zuerst\s+\S*implementation-validator\.md`. Heuristik, als Kostenbremse ausreichend; Fortsetzen per `SendMessage` ist kein Neustart und bleibt offen (dokumentiert).
- **Eskalationsweg:** Sperrmeldung nennt: PO entscheiden lassen (weiter, kleiner schneiden, abbrechen). Eine Zusatzrunde gibt nur der PO frei, über den bestehenden menschlichen Weg „override“ (Token 1 h). Tech-Lead-Entscheidung gegen einen eigenen, von Claude aufrufbaren Befehl: der wäre selbst-zertifizierbar und hebelte die Sperre aus (vgl. `override-ambiguous` ist von Claude aufrufbar).
- **Abgrenzung zu #250:** Budget bleibt Rückfrage; das Adversary-Limit ist eine harte Sperre, weil #563 zeigt, dass die Rückfrage nicht greift, und CLAUDE.md die Regel hart formuliert. Hook stützt sich nicht auf `effort_budget`.
- **Bestand:** fehlendes Feld = leere Liste → Alt-Workflows nie gesperrt.
- **Kennzahlen:** Hook ruft `record-spawn` best-effort (fail-open) für jeden Agent-Start im aktiven Workflow; retro/write-log zeigen `agent_spawns`, `adversary_spawns`, `adversary_results`.

### Open Questions

Keine für den PO: Sperrregel folgt CLAUDE.md und Issue-Text; Eskalation über bestehenden „override“.
