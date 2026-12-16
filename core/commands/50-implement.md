# Phase 6: Implementation (TDD GREEN)

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/50-implement.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Prerequisites

Spec approved, TDD RED complete, RED-Artefakte registriert (`workflow.py status`); sonst blockt `tdd_enforcement` jeden Edit.

## Your Tasks

### Step 0: Workflow-State auflösen (ZUERST)

Mit Issue-Nummer (`/50-implement #42`, typisch nach `/clear`): `python3 .claude/hooks/workflow.py resume 42` (`export` reicht NICHT), Stand in 2 Sätzen. Ohne Issue-Argument reicht `workflow.py status`.

Hängende Subagenten: die Sitzung wird automatisch erneut aufgerufen, wenn ein Agent fertig ist; fehlt der Bericht, `TaskList`, `TaskStop`, präziser neu starten.

### Agent-Typen und Fallback (#577)

`developer-agent` und `implementation-validator` mit `subagent_type="<name>"` **ohne `model`** starten; anonyme Starts (`Explore`, `general-purpose`) tragen immer ein `model`. Fehlt ein Typ:
- developer-agent → `agent-os-openspec:developer-agent`, sonst `Agent(subagent_type="general-purpose", model="opus", prompt="Lies zuerst .claude/agents/developer-agent.md und folge ihr. …")`
- implementation-validator → `agent-os-openspec:implementation-validator`, sonst `Agent(subagent_type="general-purpose", model="sonnet", prompt="Lies zuerst .claude/agents/implementation-validator.md und folge ihr. …")`

### Step 2: Kontext laden (Explore/Haiku)

```
Agent(subagent_type="Explore", model="haiku", description="Kontext laden", run_in_background=false, prompt="
  Lies folgende Dateien: Spec [spec_file_path], [affected_files], [test_files]. Fasse Interfaces, Methoden, Imports zusammen.")
```

**Kontext-Haushalt:** Nachschlagen an einen Explore-Teilagenten (Haiku); selbst nur mit Zeilenbereich oder gezielter Suche lesen; `workflow.py batch a -- b -- c` bündelt Aufrufe.

### Step 3: Developer Agent spawnen (ORCHESTRATOR-PRINZIP)

**Der Hauptkontext schreibt KEINEN Code. Nie.** Code-Edits gehoeren ausschliesslich dem **Developer Agent**.

**Fortsetzen (#808):** Gibt es einen developer-agent desselben Workflows in der Sitzung: `SendMessage` an seine Agent-ID (nur Phase GREEN, Testbefehl, Report). Rueckfall, wenn kein solcher Agent oder Fortsetzung scheitert:

```
Agent(subagent_type="developer-agent", description="Implementieren", run_in_background=true, prompt="
  Implementiere gemaess Spec [spec_file_path]; Dateien: [affected_files]; Tests: [test_files]; Test-Command:
  Runner aus [qa_gate.test_command] + gezielte Dateien (kein tests/, -q) -> green-targeted.txt; Suite einmal je Phase: 8d.
  Report: Dateien, Tests, ACs. NICHT: Features ausserhalb der Spec, Refactoring, mehr als 3 Loesungsversuche.")
```

GRUEN → Step 4; ROT → Fehlermeldung per `SendMessage` an denselben developer-agent (max. 3×, dann User).

### Step 4: GREEN Artifacts registrieren

Gezielter Lauf (#804; Suite nur 8d `qa_gate.py --run`); Orchestrator registriert:
`python3 .claude/hooks/workflow.py add-artifact test_output "docs/artifacts/[workflow]/green-targeted.txt" "PASSED" phase6_implement`

### Step 6: User-Freigabe der GREEN-Ergebnisse (PFLICHT)

Autonomie prüfen (`workflow.py autonomy`); bei `AUTONOMY=auto` (#471) `workflow.py auto-green`:
`AUTO_GREEN=done` → Zusammenfassung unten als reine Information (ohne `go`-Zeile, ohne Rückfrage), weiter mit Step 7;
`AUTO_GREEN=human` → `REASON=` nennen, wie `manual`.

**Bei `AUTONOMY=manual` oder `AUTO_GREEN=human`: STOP! Du darfst NICHT weitermachen ohne User-Freigabe!**

---
**Implementierung fertig — deine Freigabe bitte.**

**Was wurde umgesetzt?** [1–2 Sätze aus Nutzerperspektive — kein Code, keine Dateinamen]

**Was funktioniert jetzt?** [Konkretes Verhalten aus Nutzersicht]

**Qualitätsprüfungen:** [N] Tests ✅ bestanden · **Auffälligkeiten:** [alles Aufgefallene — oder: Keine]

Wenn das Ergebnis so stimmt, schreibe `go`.

---

Du darfst NICHT "go" simulieren oder die Freigabe umgehen; Auffälligkeiten nicht zurückhalten. Freigabe mit "go", "weiter", "tests ok", "green ok"; nie über den Auswahldialog (`AskUserQuestion`) einholen, nur als Textzeile.

### Step 7: `python3 .claude/hooks/workflow.py phase phase6b_adversary`

### Step 8: Run Adversary Dialog (MANDATORY)

**Du kannst NICHT direkt zu `/60-validate` springen.**

#### 8a. `python3 .claude/hooks/adversary_dialog.py parse <spec-pfad>` (Checkliste), dann
`python3 .claude/hooks/adversary_dialog.py scaffold <workflow-name> <spec-pfad> > docs/artifacts/<workflow-name>/adversary-dialog.md`.
Mit `precondition_origins.default_lang` zusätzlich `python3 .claude/hooks/precondition_origins.py --lang <default_lang> --root .` beilegen.

#### 8b. `Agent(subagent_type="implementation-validator", description="Adversary-Dialog", run_in_background=true, prompt="Pruefe gegen die Spec; Checkliste: [Punkte aus 8a]. Lies NUR die Spec, fordere je Punkt einen Beweis; mindestens 2 Runden bei hohem Risiko, 1 Runde bei niedrigem (python3 .claude/hooks/adversary_dialog.py risk); Schema: adversary_dialog.py schema.")`
Beweise per Developer Agent liefern und relayen. **Bei BROKEN:** zuerst `python3 .claude/hooks/workflow.py set-verdict BROKEN:<Kurzgrund> --source adversary`, dann Befundliste per `SendMessage` an denselben developer-agent (Rueckfall: Step 3) — nicht selbst fixen!

#### 8c. `python3 .claude/hooks/adversary_dialog.py required-files` (#259)
Jede gelistete Datei per `Code reference: <pfad>:<zeile>` zitieren; registrieren:
`python3 .claude/hooks/workflow.py add-artifact adversary_dialog "docs/artifacts/<workflow-name>/adversary-dialog.md" "Adversary Dialog Protokoll" phase6b_adversary`;
stempeln (PFLICHT): `python3 .claude/hooks/adversary_dialog.py stamp "docs/artifacts/<workflow-name>/adversary-dialog.md"`.

#### 8d. `python3 .claude/hooks/qa_gate.py --run --checklist docs/artifacts/<workflow-name>/adversary-dialog.md --screenshot docs/artifacts/<workflow-name>/adversary-screenshot.png`
Ohne UI `--infra --no-visual "<Grund>"`; Ausgabe `docs/artifacts/<workflow-name>/test-run-output.txt`. Ohne `--checklist` oeffnet `qa_gate.py` weder Commit noch Phase 8; Ausgaben unter `docs/artifacts/<workflow-name>/`, nie unter `/tmp`.

**Verdict:** VERIFIED → Phase 7; BROKEN → wie 8b, neuer Dialog; höchstens eine weitere Runde, dann PO; AMBIGUOUS → User-Review. Fix-Befunde einer Runde in einem `developer-agent` bündeln (fortsetzen per `SendMessage`), Rückfragen ebenso. `agent_spawn_gate` sperrt Adversary-Starts nach VERIFIED oder 2× BROKEN (#578).

Bei VERIFIED oder AMBIGUOUS (mit User-OK): `python3 .claude/hooks/workflow.py phase phase7_validate`

### Nachprüfung nach neuem Hauptstand

„Auto-Nachprüfung“ selbst: Konflikte lösen, 8a in `docs/artifacts/<workflow-name>/adversary-dialog-nachpruefung.md` (alter bleibt); 8b mit Pfad; VERIFIED: `mv` auf `adversary-dialog.md`, 8c, 8d, Phase 7/8 bleibt, 6/6b → `phase7_validate`; BROKEN: 8b.

## Implementation Constraints

Max 4-5 files, max +/-250 LoC, functions <= 50 LoC, no side effects outside spec scope.

## Next Step

Wenn Adversary VERIFIED (oder AMBIGUOUS mit User-OK): geänderte Dateien committed, Verdict im State. Dann genau einmal, als letzter inhaltlicher Teil:

### Ausgabe: Zusammenfassung (immer)

---
✅ Phase 6 (Implementierung) abgeschlossen — Adversary VERIFIED.

Workflow: `<name>` · Issue: **#<N>** · Verdict: VERIFIED

**Was wurde erreicht:** Code fertig, unabhängige Prüfung bestanden; als Nächstes die finale Validierung.

---

**Phasenende:** `python3 .claude/hooks/workflow.py chain 60-validate` → erste Zeile von `workflow.py chain`: `CHAIN=call` oder `wait`: Rufe `60-validate` jetzt sofort selbst auf (jeder Autonomie-Modus; Voraussetzung: VERIFIED und `go`); `stop`: Turn mit Übergabe und ❗ Du: `/60-validate #<N>` beenden; `handoff`: Turn mit ⏳-Zeile beenden (nie ✅).

## Common Mistakes

Unrequested features, skipped tests, large functions · Adversary oder User-Freigabe übersprungen -> BLOCKED · Orchestrator schreibt Code selbst
