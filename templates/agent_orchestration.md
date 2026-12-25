# Agent Orchestration & Model Strategy

> Referenz-Template fuer die Modell-Zuweisungsstrategie in allen Projekten.

## Kernphilosophie

| Model | Staerke | Einsatz | Kosten |
|-------|---------|---------|--------|
| **Haiku** | Schnell, guenstig | Mechanische Aufgaben: Validierung, Kontext laden, Scope-Reviews | Niedrig |
| **Sonnet** | Qualitaet + Balance | Kreative/analytische Arbeit: Specs schreiben, Tests, Planung | Mittel |
| **Opus** | Hoechste Qualitaet | Kern-Implementierung im Hauptkontext (nicht delegiert) | Hoch |

## Architektur

```
┌─────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATION FLOW                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  User Request                                                    │
│       │                                                          │
│       ▼                                                          │
│  ┌─────────────┐                                                 │
│  │  Command     │  (Slash-Command startet Workflow-Phase)         │
│  │  /analyse    │                                                 │
│  └──────┬──────┘                                                 │
│         │                                                        │
│         ▼                                                        │
│  ┌──────────────────────────────────────────────┐                │
│  │  Parallel Dispatching                         │                │
│  │                                               │                │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐      │                │
│  │  │ Explore  │ │ Explore  │ │ Explore  │      │                │
│  │  │ /haiku   │ │ /haiku   │ │ /haiku   │      │                │
│  │  │ Files    │ │ Specs    │ │ Deps     │      │                │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘      │                │
│  │       │             │             │            │                │
│  │       └─────────────┼─────────────┘            │                │
│  │                     │                          │                │
│  └─────────────────────┼──────────────────────────┘                │
│                        ▼                                          │
│  ┌──────────────────────────────────────────────┐                │
│  │  Strategic Assessment                         │                │
│  │  Plan / sonnet                                │                │
│  │  → Risiko, Scope, Empfehlung                  │                │
│  └──────────────────────┬───────────────────────┘                │
│                         │                                         │
│                         ▼                                         │
│  ┌──────────────────────────────────────────────┐                │
│  │  Synthese + Praesentieren                     │                │
│  │  Hauptkontext (Opus)                          │                │
│  └──────────────────────────────────────────────┘                │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Model Selection Strategy

### Haiku-Aufgaben (schnell, mechanisch)

| Agent/Task | Beschreibung |
|------------|--------------|
| `spec-validator` | Spec auf Vollstaendigkeit pruefen (VALID/INVALID) |
| `test-runner` | Tests ausfuehren und Ergebnis zusammenfassen |
| `bug-intake` | Bug-Symptome sammeln, parallele Investigation |
| Explore-Tasks | Dateien finden, Kontext laden, Dependencies auflisten |
| Scope-Check | Geaenderte Dateien gegen Spec vergleichen |
| Config-Check | Konfigurationsdateien auf noetige Updates pruefen |

### Sonnet-Aufgaben (kreativ, analytisch)

| Agent/Task | Beschreibung |
|------------|--------------|
| `spec-writer` | Spezifikationen erstellen und aktualisieren |
| `docs-updater` | Dokumentation nach Aenderungen aktualisieren |
| `bug-investigator` | Tiefe Bug-Analyse mit Root Cause Identifikation |
| `feature-planner` | Feature-Planung und Architektur-Entscheidungen |
| Plan-Tasks | Strategische Bewertung, Risiko-Analyse |
| Auto-Fix | Validierungsfehler beheben |
| Test-Writing | TDD RED Tests schreiben |

### Opus-Aufgaben (Hauptkontext, nicht delegiert)

| Task | Beschreibung |
|------|--------------|
| Kern-Implementierung | Eigentlicher Code in Phase 6 |
| User-Interaktion | Dialog mit dem User, Entscheidungen |
| Synthese | Ergebnisse aus Subagenten zusammenfuehren |
| `user-story-planner` | Kreative JTBD-Discovery (laeuft im Hauptkontext) |

## Dispatching-Muster

### Benannte Agenten-Typen und Fallback (#577)

Die Framework-Agenten (`core/agents/*.md`) sind eigene Agent-Typen: lokal als
Plugin-Agent `agent-os-openspec:<name>`, als Projekt-Agent in `.claude/agents/`
(im Framework-Repo per `python3 scripts/sync_cloud_agents.py`, bei Plugin-Konsumenten
per `setup.py --cloud-gates`) auch in Cloud-Sitzungen ohne Plugin.

Regel: **Benannter Typ ohne `model`** — das Modell steht im Frontmatter des Agenten,
ein `model`-Parameter wuerde es ueberstimmen; die Definition ist sein Systemprompt
und muss nicht nachgelesen werden:

```
Agent(subagent_type="implementation-validator", run_in_background=true, prompt="...")
```

Fallback, wenn der Typ fehlt: erst `agent-os-openspec:<name>` (hier
`agent-os-openspec:implementation-validator`), sonst `general-purpose`
**mit** `model` gleich dem Frontmatter-Modell, und der Agent liest seine Definition zuerst:

```
Agent(subagent_type="general-purpose", model="sonnet", prompt="Lies zuerst .claude/agents/implementation-validator.md und folge ihr. ...")
```

Anonyme Starts (`general-purpose`, `Explore`, `Plan`) tragen immer ein `model` —
ohne Parameter erben sie das Modell der Hauptsitzung (Opus).

### Nachschlage-Agent (1x Explore/Haiku) — Kontext-Haushalt

Fuer jede Frage, deren Antwort kurz ist, deren Suche aber viele Dateien beruehrt
("Wo wird X benutzt?", "Welche Tests decken Y ab?", "Wie heisst der Config-Key fuer Z?"):

```
Task(subagent_type="Explore", model="haiku", prompt="Antworte nur mit Datei:Zeile und einem Satz: ...")
```

Der Teilagent liest mit eigenem, kleinem Kontext; im Hauptkontext landet nur die
Antwort. Ohne Teilagent zahlt jeder spaetere Schritt das Wiederlesen aller dabei
geoeffneten Dateien erneut — ab 100k Token Kontext das Mehrfache eines kleinen Schritts.

### Parallel Explore (3x Haiku)

Fuer schnelle Kontextsammlung. Ideal fuer Analyse-Phasen.

```
Dispatche 3 parallele Task-Aufrufe:
  Task(subagent_type="Explore", model="haiku", prompt="...")
  Task(subagent_type="Explore", model="haiku", prompt="...")
  Task(subagent_type="Explore", model="haiku", prompt="...")
```

### Write + Validate (Sonnet + Haiku)

Fuer Spec-Erstellung mit Qualitaetssicherung.

```
Step 1: Agent(subagent_type="spec-writer", prompt="Erstelle Spec...")
Step 2: Agent(subagent_type="spec-validator", prompt="Validiere Spec...")
Step 3: Bei INVALID -> Fix + Re-Validate
```

### Validation (Testlauf + 1x Haiku)

Fuer die Validierung nach Implementation (seit 4.39.0, #742): Der Hauptkontext fuehrt den Testlauf
selbst aus, dazu genau ein Pruef-Agent.

```
python3 .claude/hooks/qa_gate.py --run   # Tests und Regression, im Hauptkontext
Task(model="haiku", prompt="Spec und Scope Check: jedes AC erfuellt? Dateien ausserhalb der Spec?")
```

Alter Umfang (4 parallele Haiku-Agenten: Test, Spec Compliance, Regression, Scope) nur mit
`validate: {agents: full}` in der Projekt-Config.

### Auto-Fix Pattern (Sonnet nach Haiku-Findings)

```
Step 1: Haiku findet Probleme
Step 2: Task(model="sonnet", prompt="Behebe: [Haiku-Findings]...")
Step 3: Haiku verifiziert den Fix
```

## Kostenoptimierung

- **Mechanische Arbeit an Haiku delegieren** -> Spart Tokens im Hauptkontext
- **Parallel dispatchen** -> Schnellere Ausfuehrung
- **Opus nur fuer Kern-Arbeit** -> Hoechste Qualitaet wo es zaehlt
- **Sonnet fuer kreative Aufgaben** -> Gute Balance aus Qualitaet und Kosten

## Integration in bestehende Projekte

1. Agents aus `core/agents/` uebernehmen (via setup.py)
2. Commands aus `core/commands/` verwenden
3. `config.yaml` Agent-Section konfigurieren
4. Optional: Eigene domain-spezifische Agents in `modules/` erstellen
