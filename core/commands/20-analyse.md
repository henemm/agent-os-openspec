# Phase 2: Analyse

Hintergrund (Begründungen, Sonderfälle): `docs/befehle/20-analyse.md` im Plugin-Ordner — nur bei Bedarf lesen.

## Step 0: Workflow-State auflösen (ZUERST)

Mit Issue-Nummer (`/20-analyse #42`, typisch nach `/clear`): `python3 .claude/hooks/workflow.py resume 42` (`export` reicht NICHT), Stand in 2 Sätzen. Ohne Issue-Argument reicht `workflow.py status`.

## Your Tasks

### Step 1: Routing — Bug → Step 2b, Feature → Step 2a

Hängende Subagenten: die Sitzung wird automatisch erneut aufgerufen; sonst `TaskList`, `TaskStop`, neu starten.

### Step 2a: Feature-Analyse (3x Explore/Haiku parallel)

**Nur-Lese-Recherche (#834):** als `Explore`-Teilagent (mit `model`), nie `general-purpose` (startet mit rund 2,5-fachen Tokens); Ergebnisdatei schreibt der Hauptkontext; nur so viele parallel wie nötig.

```
Agent(subagent_type="Explore", model="haiku", description="Betroffene Dateien", run_in_background=true, prompt="Von [Feature-Bereich] betroffene Dateien: Pfad, MODIFY/CREATE/DELETE, Begruendung.")
Agent(subagent_type="Explore", model="haiku", description="Bestehende Specs", run_in_background=true, prompt="Specs in docs/specs/ zu [Feature-Bereich], mit Status.")
Agent(subagent_type="Explore", model="haiku", description="Dependencies", run_in_background=true, prompt="Wer haengt von [Feature-Bereich] ab, was wird importiert?")
```

### Step 2b: Bug-Analyse (bug-intake, ohne `model`, #577)

`Agent(subagent_type="bug-intake", description="Bug-Intake", run_in_background=true, prompt="symptom=[Fehler], context=[Wo/Wann]. Bug Report.")`
Fallback: bug-intake → `agent-os-openspec:bug-intake`, sonst `Agent(subagent_type="general-purpose", model="haiku", prompt="Lies zuerst .claude/agents/bug-intake.md und folge ihr. …")`.

### Step 3: Strategische Bewertung (Plan/Sonnet)

`Agent(subagent_type="Plan", model="sonnet", description="Strategische Bewertung", run_in_background=true, prompt="[Ergebnisse Step 2]. Bewerte Ansatz, Risiko, Scope, Reihenfolge, Befunde gegen den Plan; Varianten mit Zahlen als Tabelle VOR einer klaren Empfehlung.")`

### Step 4: Synthese

`docs/context/[workflow-name].md` um `## Analysis` ergänzen (Vorlage im Hintergrund), dann `python3 .claude/hooks/workflow.py phase phase3_spec`.

## Next Step

### Ausgabe: Zusammenfassung (genau einmal, zuletzt)

---
**Analyse abgeschlossen.**

**Art der Aufgabe:** [Feature / Bugfix] · **Was steht an?** [1–2 Sätze, ohne Dateinamen oder Code]

**Risiko:** [Niedrig / Mittel / Hoch] — [kurze Begründung ohne Technik]

---

Wenn noch offene Fragen bestehen: Zuerst den User fragen, kein Selbstaufruf (offene Frage = Halt).

**Phasenende:** `python3 .claude/hooks/workflow.py chain 30-write-spec` → erste Zeile von `workflow.py chain`: `CHAIN=call`: Rufe den Skill `30-write-spec` jetzt sofort selbst auf; `wait`: PO abwarten; `stop`: Turn mit Übergabe und ❗ Du: `/30-write-spec #<N>` beenden; `handoff`: Turn mit ⏳-Zeile beenden.

Immer menschlich bleiben — auch bei `AUTONOMY=auto`: AMBIGUOUS-Verdict, zweites BROKEN bzw. Circuit Breaker, Override, Deploy, Stop-Lock.

**IMPORTANT:** Do NOT start implementation. Analysis -> Spec -> Approve -> TDD RED -> Implement.
